"""Gesture event generation from processed frames.

``GestureEventGenerator`` turns successive :class:`~handtracking.pipeline.FrameResult`
values into discrete events: a hand appearing, its stabilized gesture changing, or the
hand disappearing. Downstream integrations (mouse control, WebSocket streams, SDK
plugins) consume events instead of polling every frame.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .pipeline import FrameResult
from .types import GestureLabel, Timestamp, hand_key

EventKind = Literal["appear", "change", "disappear"]


@dataclass(frozen=True, slots=True)
class GestureEvent:
    """A discrete change in gesture state for one tracked hand."""

    kind: EventKind
    hand: str
    gesture: GestureLabel | None
    previous: GestureLabel | None
    timestamp: Timestamp

    @property
    def is_appear(self) -> bool:
        """True when the hand was seen for the first time."""
        return self.kind == "appear"

    @property
    def is_change(self) -> bool:
        """True when the hand's stabilized gesture changed."""
        return self.kind == "change"

    @property
    def is_disappear(self) -> bool:
        """True when the hand left the frame."""
        return self.kind == "disappear"


class GestureEventGenerator:
    """Emit :class:`GestureEvent` values from successive frames."""

    def __init__(self) -> None:
        self._active: dict[str, GestureLabel] = {}

    @property
    def active_hands(self) -> dict[str, GestureLabel]:
        """Snapshot of hands and their current gestures from the last processed frame."""
        return dict(self._active)

    def process(self, result: FrameResult, timestamp: Timestamp) -> list[GestureEvent]:
        """Generate events for one frame.

        Events appear in deterministic order: per-hand ``appear``/``change`` events in
        detection order, followed by ``disappear`` events for hands absent from this
        frame (in the order they were last seen).
        """
        events: list[GestureEvent] = []
        current: dict[str, GestureLabel] = {}
        for index, hand in enumerate(result.hands):
            key = hand_key(hand.handedness, index)
            current[key] = hand.gesture
            if key not in self._active:
                events.append(GestureEvent("appear", key, hand.gesture, None, timestamp))
            elif self._active[key] != hand.gesture:
                events.append(
                    GestureEvent("change", key, hand.gesture, self._active[key], timestamp)
                )
        for key, previous in self._active.items():
            if key not in current:
                events.append(GestureEvent("disappear", key, None, previous, timestamp))
        self._active = current
        return events

    def reset(self) -> None:
        """Forget all tracked hands without emitting disappear events."""
        self._active.clear()
