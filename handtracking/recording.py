"""Screenshot and video output helpers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from .exceptions import RecordingError
from .filesystem import ensure_free_space

MIN_SCREENSHOT_FREE_BYTES = 10 * 1024 * 1024
MIN_RECORDING_FREE_BYTES = 50 * 1024 * 1024


def timestamped_path(directory: Path, prefix: str, suffix: str) -> Path:
    """Create the output directory and return a collision-resistant filename."""
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    return directory / f"{prefix}_{stamp}{suffix}"


def save_screenshot(frame: np.ndarray, directory: Path) -> Path:
    """Write a PNG screenshot and return its path."""
    path = timestamped_path(directory, "handtracking", ".png")
    ensure_free_space(directory, MIN_SCREENSHOT_FREE_BYTES)
    if not cv2.imwrite(str(path), frame):
        raise RecordingError(f"could not write screenshot: {path}")
    return path


class VideoRecorder:
    """Small wrapper around ``cv2.VideoWriter`` with predictable cleanup."""

    def __init__(self, directory: Path, fps: float, frame_size: tuple[int, int]) -> None:
        self._path = timestamped_path(directory, "handtracking", ".mp4")
        ensure_free_space(directory, MIN_RECORDING_FREE_BYTES)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")  # type: ignore[attr-defined]
        self._writer = cv2.VideoWriter(
            str(self._path),
            fourcc,
            max(1.0, fps),
            frame_size,
        )
        if not self._writer.isOpened():
            self._path.unlink(missing_ok=True)
            raise RecordingError(f"could not open video writer: {self._path}")

    @property
    def path(self) -> Path:
        return self._path

    def write(self, frame: np.ndarray) -> None:
        self._writer.write(frame)

    def close(self) -> None:
        self._writer.release()

    def __enter__(self) -> VideoRecorder:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
