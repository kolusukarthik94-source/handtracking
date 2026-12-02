"""Transparent rule-based gesture recognition with temporal smoothing."""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Sequence
from enum import Enum

from .landmarks import Point, finger_states, pinch_ratio, thumb_points_up

PINCH_THRESHOLD = 0.35


class Gesture(str, Enum):
    """Gestures recognized by the rule engine."""

    FIST = "Fist"
    OPEN_PALM = "Open palm"
    PEACE = "Peace"
    POINTING = "Pointing"
    THUMBS_UP = "Thumbs up"
    PINCH = "Pinch"
    OK = "OK"
    UNKNOWN = "Unknown"


def classify_gesture(
    points: Sequence[Point],
    *,
    pinch_threshold: float = PINCH_THRESHOLD,
) -> Gesture:
    """Classify a single hand from its 21 normalized landmarks.

    Rules run in a fixed order so ambiguous shapes resolve predictably: a pinch
    wins over a fist because the thumb and index tip are close in both poses.
    """
    if len(points) < 21:
        raise ValueError("expected 21 hand landmarks")

    states = finger_states(points)
    extended_count = sum(
        (states["index"], states["middle"], states["ring"], states["pinky"])
    )
    pinching = pinch_ratio(points) < pinch_threshold

    if pinching:
        if states["middle"] and states["ring"] and states["pinky"]:
            return Gesture.OK
        return Gesture.PINCH
    if extended_count == 4:
        return Gesture.OPEN_PALM
    if extended_count == 0:
        if states["thumb"] and thumb_points_up(points):
            return Gesture.THUMBS_UP
        return Gesture.FIST
    if states["index"] and states["middle"] and not states["ring"] and not states["pinky"]:
        return Gesture.PEACE
    if states["index"] and not states["middle"] and not states["ring"] and not states["pinky"]:
        return Gesture.POINTING
    return Gesture.UNKNOWN


class GestureSmoother:
    """Majority vote over recent frames to remove one-frame flicker."""

    def __init__(self, window: int = 5) -> None:
        if window < 1:
            raise ValueError("window must be at least 1")
        self._window = window
        self._history: deque[Gesture] = deque(maxlen=window)
        self._minimum_votes = window // 2 + 1
        self._stable = Gesture.UNKNOWN

    def update(self, gesture: Gesture) -> Gesture:
        """Add a frame's classification and return the stable gesture."""
        self._history.append(gesture)
        candidate, votes = Counter(self._history).most_common(1)[0]
        if votes >= self._minimum_votes:
            self._stable = candidate
        return self._stable

    def reset(self) -> None:
        """Forget all history, for example after toggling the mirror view."""
        self._history.clear()
        self._stable = Gesture.UNKNOWN
