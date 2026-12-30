"""Shared framework-neutral data structures."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .landmarks import Point

#: Normalized gesture label: a built-in ``Gesture`` value or a custom rule name.
GestureLabel = str
#: Monotonic timestamp in seconds, used for frame and event ordering.
Timestamp = float


@dataclass(frozen=True, slots=True)
class HandObservation:
    """One hand detected in a frame."""

    landmarks: tuple[Point, ...]
    handedness: str
    score: float


def hand_key(handedness: str, index: int) -> str:
    """Return the stable per-hand key used for smoothing and event tracking.

    The handedness label identifies a hand across frames; hands without a confident
    label fall back to their detection index.
    """
    return handedness if handedness != "Unknown" else f"hand-{index}"


def observations_from_result(result: object) -> list[HandObservation]:
    """Convert a MediaPipe-style detection result into neutral observations.

    Only the duck-typed ``hand_landmarks`` and ``handedness`` attributes are read, so
    result parsing can be tested without MediaPipe installed.
    """
    hand_landmarks = getattr(result, "hand_landmarks", ()) or ()
    handedness = getattr(result, "handedness", ()) or ()
    observations: list[HandObservation] = []
    for index, landmarks in enumerate(hand_landmarks):
        category: Any = None
        if index < len(handedness) and handedness[index]:
            category = handedness[index][0]
        label = category.category_name if category and category.category_name else "Unknown"
        score = float(category.score) if category else 0.0
        points = tuple(
            Point(float(landmark.x), float(landmark.y), float(landmark.z)) for landmark in landmarks
        )
        observations.append(HandObservation(points, label, score))
    return observations
