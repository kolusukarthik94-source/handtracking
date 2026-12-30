"""Camera-independent hand tracking, gesture, and smoothing pipeline."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .gestures import GestureEngine, GestureSmoother
from .landmarks import Point
from .types import GestureLabel, HandObservation


@dataclass(frozen=True, slots=True)
class TrackedHand:
    """One detected hand after gesture recognition and temporal smoothing."""

    landmarks: tuple[Point, ...]
    handedness: str
    score: float
    gesture: GestureLabel


@dataclass(frozen=True, slots=True)
class FrameResult:
    """Processed hands for a single frame."""

    hands: tuple[TrackedHand, ...]

    @property
    def hand_count(self) -> int:
        """Number of hands present in the frame."""
        return len(self.hands)

    @property
    def gestures(self) -> tuple[GestureLabel, ...]:
        """Stabilized gesture label for each hand, in detection order."""
        return tuple(hand.gesture for hand in self.hands)


class ProcessingPipeline:
    """Turn raw hand observations into smoothed gesture results frame by frame."""

    def __init__(
        self,
        engine: GestureEngine,
        *,
        smoothing_window: int = 5,
    ) -> None:
        if smoothing_window < 1:
            raise ValueError("smoothing_window must be at least 1")
        self._engine = engine
        self._smoothing_window = smoothing_window
        self._smoothers: dict[str, GestureSmoother[GestureLabel]] = {}

    @property
    def engine(self) -> GestureEngine:
        """Gesture engine used to classify each hand."""
        return self._engine

    @property
    def smoothing_window(self) -> int:
        """Frames used by each hand's majority-vote smoother."""
        return self._smoothing_window

    def process(self, observations: Sequence[HandObservation]) -> FrameResult:
        """Classify and smooth one frame of hand observations."""
        hands: list[TrackedHand] = []
        active_hands: set[str] = set()
        for index, observation in enumerate(observations):
            hand_key = (
                observation.handedness if observation.handedness != "Unknown" else f"hand-{index}"
            )
            active_hands.add(hand_key)
            smoother = self._smoothers.setdefault(
                hand_key,
                GestureSmoother(
                    self._smoothing_window,
                    unknown=self._engine.unknown_label,
                ),
            )
            prediction = self._engine.predict(observation.landmarks)
            gesture = smoother.update(prediction.label)
            hands.append(
                TrackedHand(
                    landmarks=tuple(observation.landmarks),
                    handedness=observation.handedness,
                    score=observation.score,
                    gesture=gesture,
                )
            )
        for hand_key in tuple(self._smoothers):
            if hand_key not in active_hands:
                del self._smoothers[hand_key]
        return FrameResult(tuple(hands))

    def reset(self) -> None:
        """Forget all smoothing history, for example after toggling the mirror view."""
        self._smoothers.clear()
