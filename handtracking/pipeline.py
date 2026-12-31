"""Camera-independent hand tracking, gesture, and smoothing pipeline.

The pipeline applies optional landmark stabilization (EMA or One Euro filter)
before gesture classification, then temporal gesture smoothing per hand.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .filters import ExponentialMovingAverage, OneEuroFilter, OneEuroFilterConfig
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
    """Turn raw hand observations into smoothed gesture results frame by frame.

    Landmark stabilization is applied per hand before gesture classification.
    Supported filters: none, EMA (exponential moving average), One Euro.
    """

    def __init__(
        self,
        engine: GestureEngine,
        *,
        smoothing_window: int = 5,
        landmark_filter: str | None = None,
        filter_config: OneEuroFilterConfig | None = None,
        ema_alpha: float = 0.3,
    ) -> None:
        if smoothing_window < 1:
            raise ValueError("smoothing_window must be at least 1")
        if landmark_filter is not None and landmark_filter not in ("ema", "one_euro"):
            raise ValueError("landmark_filter must be None, 'ema', or 'one_euro'")
        self._engine = engine
        self._smoothing_window = smoothing_window
        self._landmark_filter = landmark_filter
        self._filter_config = filter_config
        self._ema_alpha = ema_alpha
        self._smoothers: dict[str, GestureSmoother[GestureLabel]] = {}
        self._landmark_filters: dict[str, ExponentialMovingAverage | OneEuroFilter] = {}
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
    def landmark_filter(self) -> str | None:
        """Active landmark stabilization filter name, or None."""
        return self._landmark_filter

    def _get_landmark_filter(
        self, hand_key_value: str
    ) -> ExponentialMovingAverage | OneEuroFilter | None:
        """Return the per-hand landmark filter, creating it lazily."""
        if self._landmark_filter is None:
            return None
        if hand_key_value not in self._landmark_filters:
            if self._landmark_filter == "ema":
                self._landmark_filters[hand_key_value] = ExponentialMovingAverage(
                    alpha=self._ema_alpha
                )
            else:  # one_euro
                self._landmark_filters[hand_key_value] = OneEuroFilter(config=self._filter_config)
        return self._landmark_filters[hand_key_value]

    def _stabilize_landmarks(
        self,
        hand_key_value: str,
        landmarks: tuple[Point, ...],
        timestamp: float,
    ) -> tuple[Point, ...]:
        """Apply landmark stabilization if a filter is configured."""
        filt = self._get_landmark_filter(hand_key_value)
        if filt is None:
            return landmarks
        if isinstance(filt, ExponentialMovingAverage):
            return tuple(filt.filter(point) for point in landmarks)
        # One Euro Filter needs a timestamp per point
        return tuple(filt.filter(point, timestamp) for point in landmarks)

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

        ``timestamp`` is forwarded to the landmark stabilizer (required by
        the One Euro filter for derivative estimation) and to the identity
        tracker so hand IDs remain stable across frames and brief
        disappearances. When omitted it falls back to 0.0.
        """
        if timestamp is None:
            timestamp = 0.0
        hands: list[TrackedHand] = []
        active_hands: set[str] = set()
        associations = self._identity.associate(
            list(observations),
            timestamp if timestamp is not None else 0.0,
        )
        for index, (observation, hand_id) in enumerate(associations):
            hand_key_value = hand_key(observation.handedness, index)
            active_hands.add(hand_key_value)
            stabilized = self._stabilize_landmarks(hand_key_value, observation.landmarks, timestamp)
            smoother = self._smoothers.setdefault(
                hand_key_value,
                GestureSmoother(
                    self._smoothing_window,
                    unknown=self._engine.unknown_label,
                ),
            )
            prediction = self._engine.predict(stabilized)
            gesture = smoother.update(prediction.label)
            hands.append(
                TrackedHand(
                    landmarks=stabilized,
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
        """Forget all smoothing, filter, and identity history."""
        self._smoothers.clear()
        self._landmark_filters.clear()
        self._identity.reset()
