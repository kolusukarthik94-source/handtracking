"""Background worker thread for camera capture and MediaPipe inference.

Runs the full camera loop off the Qt GUI thread so the interface stays responsive.
Emits frames, gesture results, and status updates through Qt signals.
"""

from __future__ import annotations

import logging
import time

import cv2
import numpy as np
from PySide6.QtCore import QObject, QThread, Signal

from ...app import _load_gesture_engine
from ...camera import FrameReader, check_resolution, open_camera
from ...config import AppConfig
from ...exceptions import CameraError, ResolutionError
from ...filters import OneEuroFilterConfig
from ...model import ensure_model, model_is_usable
from ...pipeline import ProcessingPipeline
from ...recording import VideoRecorder, save_screenshot
from ...render import HandVisual, draw_hand, draw_help, draw_hud
from ...session import SessionStats
from ...tracker import HandTracker

logger = logging.getLogger(__name__)


class TrackingSignals(QObject):
    """Signals emitted by :class:`TrackingWorker`."""

    frame_ready = Signal(object)  # type: ignore[call-overload]
    result_ready = Signal(object)  # type: ignore[call-overload]
    status_changed = Signal(str)  # type: ignore[call-overload]
    camera_error = Signal(str)  # type: ignore[call-overload]
    recording_started = Signal(str)  # type: ignore[call-overload]
    recording_stopped = Signal(str)  # type: ignore[call-overload]
    screenshot_saved = Signal(str)  # type: ignore[call-overload]
    error = Signal(str)  # type: ignore[call-overload]
    engine_restart_required = Signal()  # type: ignore[call-overload]


class TrackingWorker(QThread):
    """Runs camera capture, inference, gesture classification, and rendering."""

    def __init__(self, config: AppConfig, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self.signals = TrackingSignals()
        self.signals.setParent(self)
        self._running = False
        self._recording = False
        self._mirror = config.mirror
        self._show_hud = config.show_hud
        self._show_help = False
        self._capture: cv2.VideoCapture | None = None
        self._tracker: HandTracker | None = None
        self._pipeline: ProcessingPipeline | None = None
        self._engine = _load_gesture_engine(config)
        self._stats = SessionStats()
        self._recorder: VideoRecorder | None = None
        self._notice: str | None = None
        self._notice_until = 0.0
        self._fps = 0.0
        self._previous = time.perf_counter()
        self._started = self._previous

    def run(self) -> None:
        """Entry point executed on the worker thread."""
        self._running = True
        try:
            self._setup()
            self._loop()
        except Exception as exc:  # pragma: no cover - runtime safety net
            logger.exception("Tracking worker crashed")
            self.signals.error.emit(str(exc))
        finally:
            self._teardown()
            self._running = False
            self.signals.status_changed.emit("stopped")

    def stop(self) -> None:
        """Request a graceful shutdown from any thread."""
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_recording(self) -> bool:
        return self._recording

    def toggle_mirror(self) -> None:
        self._mirror = not self._mirror
        if self._pipeline is not None:
            self._pipeline.reset()
        self.signals.status_changed.emit("mirror on" if self._mirror else "mirror off")

    def toggle_hud(self) -> None:
        self._show_hud = not self._show_hud

    def toggle_help(self) -> None:
        self._show_help = not self._show_help

    def start_recording(self) -> None:
        self._recording = True

    def stop_recording(self) -> None:
        self._recording = False

    def take_screenshot(self, frame: np.ndarray) -> None:
        """Save a screenshot from the latest rendered frame."""
        try:
            path = save_screenshot(frame, self.config.output_dir)
            self.signals.screenshot_saved.emit(str(path))
            logger.info("Screenshot saved to %s", path)
        except OSError as exc:
            self.signals.error.emit(f"Screenshot failed: {exc}")
            logger.error("Screenshot failed: %s", exc)

    def _setup(self) -> None:
        model_path = self.config.model_path
        if not model_is_usable(model_path):
            logger.info("Downloading Hand Landmarker model to %s", model_path)
        ensure_model(model_path)

        self._tracker = HandTracker(
            model_path,
            max_hands=self.config.max_hands,
            min_detection_confidence=self.config.min_detection_confidence,
            min_presence_confidence=self.config.min_presence_confidence,
            min_tracking_confidence=self.config.min_tracking_confidence,
        )
        self._capture = open_camera(self.config)
        filter_config: OneEuroFilterConfig | None = None
        if self.config.landmark_filter == "one_euro":
            filter_config = OneEuroFilterConfig()
        self._pipeline = ProcessingPipeline(
            self._engine,
            smoothing_window=self.config.smoothing_window,
            landmark_filter=self.config.landmark_filter,
            filter_config=filter_config,
            ema_alpha=self.config.ema_alpha,
        )
        self.signals.status_changed.emit("ready")

    def _teardown(self) -> None:
        if self._recorder is not None:
            try:
                self._recorder.close()
            except Exception:  # pragma: no cover - best-effort cleanup
                logger.exception("Error closing recorder")
            self._recorder = None
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        if self._tracker is not None:
            self._tracker.close()
            self._tracker = None
        cv2.destroyAllWindows()

    def _loop(self) -> None:
        capture = self._capture
        tracker = self._tracker
        pipeline = self._pipeline
        if capture is None or tracker is None or pipeline is None:
            logger.error("Tracking loop cannot start before setup completed.")
            self.signals.error.emit("Tracking loop started before the camera was ready.")
            return

        reader = FrameReader(capture, self.config.camera_index)
        resolution_checked = False
        while self._running:
            try:
                frame = reader.read()
            except CameraError as exc:
                logger.error("Camera error: %s", exc)
                self.signals.camera_error.emit(str(exc))
                break
            if not resolution_checked:
                try:
                    check_resolution(self.config, frame)
                except ResolutionError as exc:
                    logger.error("Resolution error: %s", exc)
                    self.signals.camera_error.emit(str(exc))
                    break
                resolution_checked = True

            if self._mirror:
                frame = cv2.flip(frame, 1)

            now = time.perf_counter()
            delta = max(now - self._previous, 1e-6)
            self._previous = now
            instant_fps = 1.0 / delta
            self._fps = instant_fps if self._fps == 0.0 else self._fps * 0.9 + instant_fps * 0.1
            timestamp_ms = int((now - self._started) * 1000)

            observations = tracker.process(frame, timestamp_ms)
            result = pipeline.process(observations, timestamp=now - self._started)
            visuals = [
                HandVisual(
                    hand.landmarks,
                    hand.handedness,
                    hand.score,
                    hand.gesture,
                )
                for hand in result.hands
            ]
            gestures = list(result.gestures)
            self._stats.observe(result.hand_count, gestures)

            for visual in visuals:
                draw_hand(frame, visual)

            if self._notice is not None and time.monotonic() >= self._notice_until:
                self._notice = None

            if self._show_hud:
                draw_hud(
                    frame,
                    fps=self._fps,
                    hand_count=len(visuals),
                    gestures=gestures,
                    stats=self._stats,
                    recording=self._recorder is not None,
                    recording_name=self._recorder.path.name if self._recorder is not None else None,
                    notice=self._notice,
                )
            if self._show_help:
                draw_help(frame)

            if self._recording and self._recorder is None:
                self._recording = False
                try:
                    self._recorder = VideoRecorder(
                        self.config.output_dir,
                        max(self._fps, 15.0),
                        (frame.shape[1], frame.shape[0]),
                    )
                except OSError as exc:
                    self.signals.error.emit(f"Recording failed to start: {exc}")
                    logger.error("Recording failed to start: %s", exc)
                    self._notice = "Recording failed to start"
                    self._notice_until = time.monotonic() + 2.5
                else:
                    self.signals.recording_started.emit(str(self._recorder.path))
                    logger.info("Recording to %s", self._recorder.path)

            if self._recorder is not None:
                self._recorder.write(frame)

            self.signals.frame_ready.emit(frame)
            self.signals.result_ready.emit(result)

            # Small sleep to yield to the Qt event loop and avoid spinning at 100% CPU
            self.msleep(1)

    def update_config(self, config: AppConfig) -> None:
        """Apply configuration changes safely.

        Camera, resolution, and confidence changes require restarting the
        inference engine. Purely presentational changes (mirror, HUD) are
        applied immediately.
        """
        needs_restart = (
            config.camera_index != self.config.camera_index
            or config.width != self.config.width
            or config.height != self.config.height
            or config.max_hands != self.config.max_hands
            or config.min_detection_confidence != self.config.min_detection_confidence
            or config.min_presence_confidence != self.config.min_presence_confidence
            or config.min_tracking_confidence != self.config.min_tracking_confidence
            or config.smoothing_window != self.config.smoothing_window
            or config.model_path != self.config.model_path
            or config.gesture_config != self.config.gesture_config
        )
        self.config = config
        self._mirror = config.mirror
        self._show_hud = config.show_hud
        if needs_restart and self.is_running:
            self.signals.status_changed.emit("engine restart required")
            self.signals.engine_restart_required.emit()
