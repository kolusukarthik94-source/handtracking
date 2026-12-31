"""Camera-independent hand tracking, gesture, and smoothing pipeline."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .gestures import GestureEngine, GestureSmoother
from .identity import HandIdentityTracker
from .landmarks import Point
from .types import GestureLabel, HandObservation, Timestamp, hand_key


@dataclass(frozen=True, slots=True)
class TrackedHand:
    """One detected hand after gesture recognition and temporal smoothing."""

    landmarks: tuple[Point, ...]
    handedness: str
    score: float
    gesture: GestureLabel
    hand_id: str = ""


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
        self._identity = HandIdentityTracker()

    @property
    def engine(self) -> GestureEngine:
        """Gesture engine used to classify each hand."""
        return self._engine

    @property
    def smoothing_window(self) -> int:
        """Frames used by each hand's majority-vote smoother."""
        return self._smoothing_window

    @property
    def identity(self) -> HandIdentityTracker:
        """Tracker assigning persistent IDs to hands across frames."""
        return self._identity

    def process(
        self,
        observations: Sequence[HandObservation],
        timestamp: Timestamp | None = None,
    ) -> FrameResult:
        """Classify, smooth, and identify one frame of hand observations.

        When ``timestamp`` is supplied it is forwarded to the identity
        tracker so hand IDs remain stable across frames and brief
        disappearances.
        """
        hands: list[TrackedHand] = []
        active_hands: set[str] = set()
        associations = self._identity.associate(
            list(observations),
            timestamp if timestamp is not None else 0.0,
        )
        for index, (observation, hand_id) in enumerate(associations):
            hand_key_value = hand_key(observation.handedness, index)
            active_hands.add(hand_key_value)
            smoother = self._smoothers.setdefault(
                hand_key_value,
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
                    hand_id=hand_id,
                )
            )
        for key in tuple(self._smoothers):
            if key not in active_hands:
                del self._smoothers[key]
        return FrameResult(tuple(hands))

    def reset(self) -> None:
        """Forget all smoothing and identity history, for example after toggling the mirror view."""
        self._smoothers.clear()
        self._identity.reset()
