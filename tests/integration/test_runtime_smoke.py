"""Runtime smoke tests that need MediaPipe, OpenCV, NumPy, and the model bundle."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("cv2")
pytest.importorskip("mediapipe")
pytest.importorskip("numpy")

import numpy as np

from handtracking.config import DEFAULT_MODEL_PATH
from handtracking.gestures import Gesture
from handtracking.landmarks import Point
from handtracking.model import ensure_model, model_is_usable
from handtracking.recording import VideoRecorder, save_screenshot
from handtracking.render import HandVisual, draw_hand, draw_help, draw_hud
from handtracking.session import SessionStats
from handtracking.tracker import HandTracker

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def model_path() -> Path:
    return ensure_model(DEFAULT_MODEL_PATH)


def _blank_frame(width: int = 320, height: int = 240) -> np.ndarray:
    return np.zeros((height, width, 3), dtype=np.uint8)


def test_model_bundle_is_verified(model_path: Path) -> None:
    assert model_path.is_file()
    assert model_is_usable(model_path)


def test_hand_tracker_processes_frames(model_path: Path) -> None:
    with HandTracker(model_path, max_hands=1) as tracker:
        first = tracker.process(_blank_frame(), timestamp_ms=0)
        second = tracker.process(_blank_frame(), timestamp_ms=33)

    assert isinstance(first, list)
    assert isinstance(second, list)
    for observation in first:
        assert len(observation.landmarks) == 21
        assert observation.handedness in {"Left", "Right", "Unknown"}
        assert 0.0 <= observation.score <= 1.0


def test_render_helpers_draw_on_frames() -> None:
    frame = _blank_frame(640, 360)
    landmarks = tuple(Point(0.5, 0.5) for _ in range(21))

    draw_hand(frame, HandVisual(landmarks, "Right", 0.95, Gesture.OPEN_PALM))
    draw_hand(frame, HandVisual(landmarks, "Left", 0.8, "Custom gesture"))
    draw_hud(
        frame,
        fps=30.0,
        hand_count=1,
        gestures=["Open palm"],
        stats=SessionStats(),
        recording=True,
        recording_name="capture.mp4",
    )
    draw_help(frame)

    assert frame.any()


def test_screenshot_and_recording_roundtrip(tmp_path: Path) -> None:
    frame = _blank_frame()

    screenshot = save_screenshot(frame, tmp_path)
    assert screenshot.is_file()
    assert screenshot.stat().st_size > 0

    with VideoRecorder(tmp_path, 15.0, (320, 240)) as recorder:
        for _ in range(3):
            recorder.write(frame)
        video_path = recorder.path

    assert video_path.is_file()
    assert video_path.stat().st_size > 0
