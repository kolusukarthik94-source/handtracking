"""MediaPipe Hand Landmarker wrapper returning framework-neutral observations."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from .landmarks import Point


@dataclass(frozen=True, slots=True)
class HandObservation:
    """One hand detected in a frame."""

    landmarks: tuple[Point, ...]
    handedness: str
    score: float


class HandTracker:
    """Thin, testable wrapper around the MediaPipe video landmarker."""

    def __init__(
        self,
        model_path: Path,
        *,
        max_hands: int = 2,
        min_detection_confidence: float = 0.5,
        min_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_presence_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = -1

    def process(
        self,
        frame_bgr: np.ndarray,
        timestamp_ms: int | None = None,
    ) -> list[HandObservation]:
        """Run inference on one BGR frame."""
        if timestamp_ms is None:
            timestamp_ms = int(time.monotonic() * 1000)
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)

        observations: list[HandObservation] = []
        for index, landmarks in enumerate(result.hand_landmarks):
            category = None
            if index < len(result.handedness) and result.handedness[index]:
                category = result.handedness[index][0]
            label = category.category_name if category and category.category_name else "Unknown"
            score = float(category.score) if category else 0.0
            points = tuple(
                Point(float(landmark.x), float(landmark.y), float(landmark.z))
                for landmark in landmarks
            )
            observations.append(HandObservation(points, label, score))
        return observations

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> HandTracker:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
