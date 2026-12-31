"""Real-time camera loop, HUD, keyboard controls, and output capture."""

from __future__ import annotations

import logging
import time

import cv2
import numpy as np

from .camera import FrameReader, check_resolution, open_camera
from .config import AppConfig
from .exceptions import DiskSpaceError, RecordingError
from .gestures import GestureEngine
from .lifecycle import GestureLifecycleTracker, LifecycleEvent
from .model import ensure_model, model_is_usable
from .pipeline import ProcessingPipeline
from .recording import VideoRecorder, save_screenshot
from .render import HandVisual, draw_hand, draw_help, draw_hud
from .session import SessionStats
from .tracker import HandTracker

logger = logging.getLogger(__name__)

WINDOW_NAME = "HandTrack"
QUIT_KEYS = {27, ord("q"), ord("Q")}


def _display_handedness(label: str, mirror: bool) -> str:
    """MediaPipe labels assume a mirrored selfie view."""
    if mirror:
        return label
    if label == "Left":
        return "Right"
    if label == "Right":
        return "Left"
    return label


def _start_recording(config: AppConfig, frame: np.ndarray, fps: float) -> VideoRecorder | None:
    height, width = frame.shape[:2]
    try:
        recorder = VideoRecorder(config.output_dir, max(fps, 15.0), (width, height))
    except DiskSpaceError as exc:
        logger.error("%s", exc)
        return None
    except (RecordingError, OSError) as exc:
        logger.error("Recording failed to start: %s", exc)
        return None
    logger.info("Recording to %s", recorder.path)
    return recorder


def _load_gesture_engine(config: AppConfig) -> GestureEngine:
    if config.gesture_config is None:
        return GestureEngine.default()
    engine = GestureEngine.from_json(config.gesture_config)
    logger.info(
        "Loaded %d custom gesture rules from %s",
        len(engine.rules),
        config.gesture_config,
    )
    return engine


def _log_lifecycle(events: list[LifecycleEvent]) -> None:
    for event in events:
        if event.is_started:
            logger.info("Gesture started: %s (%s)", event.gesture, event.hand)
        elif event.is_changed:
            logger.info(
                "Gesture changed: %s -> %s (%s)",
                event.previous,
                event.gesture,
                event.hand,
            )
        elif event.is_ended:
            logger.info(
                "Gesture ended: %s (%s) after %.1fs",
                event.previous,
                event.hand,
                event.duration,
            )
        elif event.is_held:
            logger.debug(
                "Gesture held: %s (%s) for %.1fs",
                event.gesture,
                event.hand,
                event.duration,
            )


def _run_loop(
    config: AppConfig,
    capture: cv2.VideoCapture,
    tracker: HandTracker,
    engine: GestureEngine,
) -> None:
    stats = SessionStats()
    pipeline = ProcessingPipeline(engine, smoothing_window=config.smoothing_window)
    reader = FrameReader(capture, config.camera_index)
    lifecycle = GestureLifecycleTracker()
    mirror = config.mirror
    show_help = False
    auto_record = config.record
    recorder: VideoRecorder | None = None
    notice: str | None = None
    notice_until = 0.0
    fps = 0.0
    resolution_checked = False
    previous = time.perf_counter()
    started = previous

    try:
        while True:
            frame = reader.read()
            if not resolution_checked:
                check_resolution(config, frame)
                resolution_checked = True
            if mirror:
                frame = cv2.flip(frame, 1)

            now = time.perf_counter()
            delta = max(now - previous, 1e-6)
            previous = now
            instant_fps = 1.0 / delta
            fps = instant_fps if fps == 0.0 else fps * 0.9 + instant_fps * 0.1
            timestamp_ms = int((now - started) * 1000)

            observations = tracker.process(frame, timestamp_ms)
            elapsed = now - started
            result = pipeline.process(observations, timestamp=elapsed)
            _log_lifecycle(lifecycle.process(result, elapsed))
            visuals = [
                HandVisual(
                    hand.landmarks,
                    _display_handedness(hand.handedness, mirror),
                    hand.score,
                    hand.gesture,
                    hand.hand_id,
                )
                for hand in result.hands
            ]
            gestures = list(result.gestures)
            stats.observe(result.hand_count, gestures)

            if auto_record and recorder is None:
                auto_record = False
                recorder = _start_recording(config, frame, fps)
                if recorder is None:
                    notice = "Recording failed to start"
                    notice_until = time.monotonic() + 2.5

            for visual in visuals:
                draw_hand(frame, visual)

            if config.show_hud:
                if notice is not None and time.monotonic() >= notice_until:
                    notice = None
                draw_hud(
                    frame,
                    fps=fps,
                    hand_count=len(visuals),
                    gestures=gestures,
                    stats=stats,
                    recording=recorder is not None,
                    recording_name=recorder.path.name if recorder is not None else None,
                    notice=notice,
                )
            if show_help:
                draw_help(frame)
            if recorder is not None:
                recorder.write(frame)

            cv2.imshow(WINDOW_NAME, frame)
            key = cv2.waitKey(1) & 0xFF

            if key in QUIT_KEYS:
                break
            if key in (ord("s"), ord("S")):
                try:
                    screenshot = save_screenshot(frame, config.output_dir)
                except DiskSpaceError as exc:
                    logger.error("%s", exc)
                    notice = "Not enough disk space"
                except OSError as exc:
                    logger.error("%s", exc)
                    notice = "Screenshot failed"
                else:
                    logger.info("Screenshot saved to %s", screenshot)
                    notice = f"Saved {screenshot.name}"
                notice_until = time.monotonic() + 2.5
            elif key in (ord("r"), ord("R")):
                if recorder is None:
                    recorder = _start_recording(config, frame, fps)
                    notice = (
                        f"Recording {recorder.path.name}"
                        if recorder is not None
                        else "Recording failed to start"
                    )
                else:
                    path = recorder.path
                    recorder.close()
                    recorder = None
                    logger.info("Recording saved to %s", path)
                    notice = f"Saved {path.name}"
                notice_until = time.monotonic() + 2.5
            elif key in (ord("m"), ord("M")):
                mirror = not mirror
                pipeline.reset()
                lifecycle.reset()
                notice = "Mirror on" if mirror else "Mirror off"
                notice_until = time.monotonic() + 2.0
            elif key in (ord("h"), ord("H")):
                show_help = not show_help
    finally:
        if recorder is not None:
            path = recorder.path
            recorder.close()
            logger.info("Recording saved to %s", path)
        logger.info(
            "Session ended: %d frames in %.1fs, max %d hands, top gesture %s",
            stats.frames,
            stats.elapsed_seconds,
            stats.max_hands,
            stats.top_gesture() or "none",
        )


def run(config: AppConfig) -> None:
    """Download the model if needed, open the camera, and run the application."""
    engine = _load_gesture_engine(config)
    if not model_is_usable(config.model_path):
        logger.info("Downloading Hand Landmarker model to %s", config.model_path)
    model_path = ensure_model(config.model_path)

    with HandTracker(
        model_path,
        max_hands=config.max_hands,
        min_detection_confidence=config.min_detection_confidence,
        min_presence_confidence=config.min_presence_confidence,
        min_tracking_confidence=config.min_tracking_confidence,
    ) as tracker:
        capture = open_camera(config)
        try:
            _run_loop(config, capture, tracker, engine)
        finally:
            capture.release()
            cv2.destroyAllWindows()
