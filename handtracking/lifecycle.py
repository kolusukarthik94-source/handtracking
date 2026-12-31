"""Gesture lifecycle events: started, held, changed, and ended.

While :mod:`handtracking.events` reports raw per-frame transitions
(``appear`` / ``change`` / ``disappear``), this module models *gesture
episodes* with duration. A gesture episode starts when a hand first shows a
recognized gesture, emits periodic ``held`` events while it persists, emits
``changed`` when the hand switches directly to a different recognized
gesture, and ends when the gesture becomes unknown or the hand leaves the
frame.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

from .gestures import Gesture
from .pipeline import FrameResult
from .types import GestureLabel, Timestamp, hand_key

LifecycleKind = Literal["started", "held", "changed", "ended"]


@dataclass(frozen=True, slots=True)
class LifecycleEvent:
    """One gesture lifecycle transition for a tracked hand."""

    kind: LifecycleKind
    hand: str
    gesture: GestureLabel | None
    previous: GestureLabel | None
    timestamp: Timestamp
    duration: float = 0.0
    held_frames: int = 1

    @property
    def is_started(self) -> bool:
        """True when a new gesture episode began."""
        return self.kind == "started"

    @property
    def is_held(self) -> bool:
        """True for a periodic event while the same gesture persists."""
        return self.kind == "held"

    @property
    def is_changed(self) -> bool:
        """True when the active gesture switched to another recognized gesture."""
        return self.kind == "changed"

    @property
    def is_ended(self) -> bool:
        """True when the gesture episode ended."""
        return self.kind == "ended"


@dataclass(slots=True)
class _Episode:
    gesture: GestureLabel
    started_at: Timestamp
    last_event_at: Timestamp
    held_frames: int = 1


class GestureLifecycleTracker:
    """Turn a stream of frame results into gesture lifecycle events.

    ``hold_interval`` controls how often ``held`` events are emitted while a
    gesture remains active, in seconds. Labels listed in ``unknown_labels``
    are treated as "no active gesture": they end an episode instead of
    starting one.
    """

    def __init__(
        self,
        *,
        hold_interval: float = 0.5,
        unknown_labels: Collection[str] = (Gesture.UNKNOWN.value,),
    ) -> None:
        if hold_interval <= 0:
            raise ValueError("hold_interval must be greater than 0")
        self._hold_interval = hold_interval
        self._unknown_labels = frozenset(unknown_labels)
        self._episodes: dict[str, _Episode] = {}

    @property
    def hold_interval(self) -> float:
        """Seconds between consecutive ``held`` events for one gesture."""
        return self._hold_interval

    @property
    def active(self) -> dict[str, GestureLabel]:
        """Mapping of hands with an active gesture to their current gesture."""
        return {hand: episode.gesture for hand, episode in self._episodes.items()}

    def process(self, result: FrameResult, timestamp: Timestamp) -> list[LifecycleEvent]:
        """Update episodes with one frame and return the emitted events.

        Events are ordered deterministically: ``started`` / ``changed`` /
        ``held`` in detection order, followed by ``ended`` events for hands
        whose episode closed in this frame.
        """
        events: list[LifecycleEvent] = []
        present: set[str] = set()

        for index, hand in enumerate(result.hands):
            key = hand_key(hand.handedness, index)
            present.add(key)
            episode = self._episodes.get(key)

            if hand.gesture in self._unknown_labels:
                if episode is not None:
                    events.append(self._end(key, episode, timestamp))
                    del self._episodes[key]
                continue

            if episode is None:
                self._episodes[key] = _Episode(hand.gesture, timestamp, timestamp)
                events.append(LifecycleEvent("started", key, hand.gesture, None, timestamp))
            elif episode.gesture != hand.gesture:
                previous = episode.gesture
                self._episodes[key] = _Episode(hand.gesture, timestamp, timestamp)
                events.append(LifecycleEvent("changed", key, hand.gesture, previous, timestamp))
            else:
                episode.held_frames += 1
                elapsed = timestamp - episode.last_event_at
                if elapsed >= self._hold_interval:
                    events.append(
                        LifecycleEvent(
                            "held",
                            key,
                            hand.gesture,
                            hand.gesture,
                            timestamp,
                            duration=timestamp - episode.started_at,
                            held_frames=episode.held_frames,
                        )
                    )
                    episode.last_event_at = timestamp

        for key, episode in list(self._episodes.items()):
            if key not in present:
                events.append(self._end(key, episode, timestamp))
                del self._episodes[key]

        return events

    @staticmethod
    def _end(key: str, episode: _Episode, timestamp: Timestamp) -> LifecycleEvent:
        return LifecycleEvent(
            kind="ended",
            hand=key,
            gesture=None,
            previous=episode.gesture,
            timestamp=timestamp,
            duration=timestamp - episode.started_at,
            held_frames=episode.held_frames,
        )

    def reset(self) -> None:
        """Forget all active episodes without emitting ``ended`` events."""
        self._episodes.clear()
