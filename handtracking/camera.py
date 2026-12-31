"""Camera acquisition and resilient frame reading.

OpenCV is imported lazily inside functions so the camera-free unit test suite can
import this module and inject a fake ``cv2`` module.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from .config import AppConfig
from .exceptions import CameraError, ResolutionError

logger = logging.getLogger(__name__)

MAX_CONSECUTIVE_READ_FAILURES = 30
READ_RETRY_DELAY_SECONDS = 0.01
MIN_FRAME_WIDTH = 320
MIN_FRAME_HEIGHT = 240


def open_camera(config: AppConfig) -> Any:
    """Open the configured camera with a Windows-friendly backend fallback."""
    import cv2

    attempts: list[int] = []
    if os.name == "nt" and hasattr(cv2, "CAP_DSHOW"):
        attempts.append(cv2.CAP_DSHOW)
    attempts.append(0)

    for backend in attempts:
        capture = cv2.VideoCapture(config.camera_index, backend)
        if capture.isOpened():
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.width)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.height)
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return capture
        capture.release()

    raise CameraError(
        f"could not open camera {config.camera_index}. "
        "Close other camera apps, check camera permissions, or pass --camera <index>."
    )


class FrameReader:
    """Read frames while tolerating transient failures and failing loudly when the
    camera stops delivering frames entirely (for example after a disconnect)."""

    def __init__(self, capture: Any, camera_index: int = 0) -> None:
        self._capture = capture
        self._camera_index = camera_index
        self.consecutive_failures = 0

    def read(self) -> Any:
        """Return the next valid frame, retrying briefly before raising CameraError."""
        while True:
            ok, frame = self._capture.read()
            if ok and frame is not None and getattr(frame, "size", 1) > 0:
                self.consecutive_failures = 0
                return frame
            self.consecutive_failures += 1
            if self.consecutive_failures == 1:
                logger.warning("Could not read a frame from the camera; retrying...")
            if self.consecutive_failures >= MAX_CONSECUTIVE_READ_FAILURES:
                raise CameraError(
                    f"camera {self._camera_index} stopped delivering frames. "
                    "It may have been disconnected; reconnect it and try again."
                )
            time.sleep(READ_RETRY_DELAY_SECONDS)


def check_resolution(config: AppConfig, frame: Any) -> tuple[int, int]:
    """Validate the delivered frame size and return ``(width, height)``.

    A fallback size is logged as a warning; an unusable frame raises
    :class:`~handtracking.exceptions.ResolutionError`.
    """
    try:
        height, width = int(frame.shape[0]), int(frame.shape[1])
    except (AttributeError, IndexError, TypeError) as exc:
        raise ResolutionError("camera delivered a frame without a usable shape") from exc
    if width <= 0 or height <= 0:
        raise ResolutionError(f"camera delivered an empty frame ({width}x{height})")
    if (width, height) != (config.width, config.height):
        logger.warning(
            "Camera delivered %dx%d instead of the requested %dx%d; using the actual size.",
            width,
            height,
            config.width,
            config.height,
        )
    if width < MIN_FRAME_WIDTH or height < MIN_FRAME_HEIGHT:
        raise ResolutionError(
            f"camera delivered {width}x{height}; the minimum supported resolution is "
            f"{MIN_FRAME_WIDTH}x{MIN_FRAME_HEIGHT}. "
            "Pass --width/--height values your camera supports."
        )
    return width, height
