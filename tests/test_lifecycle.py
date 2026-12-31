"""Tests for gesture lifecycle events."""

from __future__ import annotations

import pytest

from handtracking.gestures import Gesture, GestureEngine
from handtracking.lifecycle import GestureLifecycleTracker, LifecycleEvent
from handtracking.pipeline import FrameResult, ProcessingPipeline, TrackedHand
from handtracking.types import HandObservation
from tests.hand_factory import make_hand


def _frame(*hands: tuple[str, str]) -> FrameResult:
    return FrameResult(
        tuple(TrackedHand((), handedness, 0.9, gesture) for handedness, gesture in hands)
    )


def test_started_event_on_first_recognized_gesture() -> None:
    tracker = GestureLifecycleTracker()
    events = tracker.process(_frame(("Right", Gesture.FIST.value)), timestamp=0.0)
    assert len(events) == 1
    event = events[0]
    assert event.kind == "started"
    assert event.is_started
    assert event.hand == "Right"
    assert event.gesture == Gesture.FIST.value
    assert event.previous is None
    assert event.duration == 0.0
    assert event.held_frames == 1
    assert tracker.active == {"Right": Gesture.FIST.value}


def test_unknown_gesture_does_not_start_episode() -> None:
    tracker = GestureLifecycleTracker()
    events = tracker.process(_frame(("Right", Gesture.UNKNOWN.value)), timestamp=0.0)
    assert events == []
    assert tracker.active == {}


def test_held_emitted_at_interval() -> None:
    tracker = GestureLifecycleTracker(hold_interval=0.5)
    assert tracker.process(_frame(("Right", "Fist")), timestamp=0.0)[0].kind == "started"
    assert tracker.process(_frame(("Right", "Fist")), timestamp=0.2) == []

    held = tracker.process(_frame(("Right", "Fist")), timestamp=0.5)
    assert len(held) == 1
    assert held[0].is_held
    assert held[0].gesture == "Fist"
    assert held[0].previous == "Fist"
    assert held[0].duration == pytest.approx(0.5)
    assert held[0].held_frames == 3

    assert tracker.process(_frame(("Right", "Fist")), timestamp=0.7) == []
    second = tracker.process(_frame(("Right", "Fist")), timestamp=1.0)
    assert len(second) == 1
    assert second[0].is_held
    assert second[0].duration == pytest.approx(1.0)
    assert second[0].held_frames == 5


def test_changed_event_on_direct_switch() -> None:
    tracker = GestureLifecycleTracker(hold_interval=0.5)
    tracker.process(_frame(("Right", "Fist")), timestamp=0.0)

    events = tracker.process(_frame(("Right", "Open palm")), timestamp=0.1)
    assert len(events) == 1
    assert events[0].is_changed
    assert events[0].gesture == "Open palm"
    assert events[0].previous == "Fist"
    assert events[0].duration == 0.0
    assert events[0].held_frames == 1
    assert tracker.active == {"Right": "Open palm"}

    held = tracker.process(_frame(("Right", "Open palm")), timestamp=0.6)
    assert held[0].is_held
    assert held[0].duration == pytest.approx(0.5)


def test_ended_when_gesture_becomes_unknown() -> None:
    tracker = GestureLifecycleTracker()
    tracker.process(_frame(("Right", "Fist")), timestamp=0.0)
    tracker.process(_frame(("Right", "Fist")), timestamp=0.1)

    events = tracker.process(_frame(("Right", "Unknown")), timestamp=0.2)
    assert len(events) == 1
    assert events[0].is_ended
    assert events[0].gesture is None
    assert events[0].previous == "Fist"
    assert events[0].duration == pytest.approx(0.2)
    assert events[0].held_frames == 2
    assert tracker.active == {}


def test_ended_when_hand_disappears() -> None:
    tracker = GestureLifecycleTracker()
    tracker.process(_frame(("Right", "Fist")), timestamp=0.0)
    events = tracker.process(_frame(), timestamp=0.3)
    assert len(events) == 1
    assert events[0].is_ended
    assert events[0].hand == "Right"
    assert events[0].previous == "Fist"
    assert events[0].duration == pytest.approx(0.3)


def test_episode_restarts_after_end() -> None:
    tracker = GestureLifecycleTracker()
    tracker.process(_frame(("Right", "Fist")), timestamp=0.0)
    tracker.process(_frame(), timestamp=0.1)
    events = tracker.process(_frame(("Right", "Fist")), timestamp=0.2)
    assert len(events) == 1
    assert events[0].is_started
    assert events[0].previous is None


def test_multiple_hands_tracked_independently() -> None:
    tracker = GestureLifecycleTracker()
    events = tracker.process(
        _frame(("Right", "Fist"), ("Left", "Open palm")),
        timestamp=0.0,
    )
    assert [(event.hand, event.gesture) for event in events] == [
        ("Right", "Fist"),
        ("Left", "Open palm"),
    ]

    events = tracker.process(_frame(("Left", "Open palm")), timestamp=0.1)
    assert len(events) == 1
    assert events[0].is_ended
    assert events[0].hand == "Right"
    assert tracker.active == {"Left": "Open palm"}


def test_custom_unknown_labels() -> None:
    tracker = GestureLifecycleTracker(unknown_labels=("Unknown", "Nothing"))
    assert tracker.process(_frame(("Right", "Nothing")), timestamp=0.0) == []
    events = tracker.process(_frame(("Right", "Fist")), timestamp=0.1)
    assert events[0].is_started


def test_reset_clears_without_ended_event() -> None:
    tracker = GestureLifecycleTracker()
    tracker.process(_frame(("Right", "Fist")), timestamp=0.0)
    tracker.reset()
    assert tracker.active == {}
    assert tracker.process(_frame(), timestamp=0.1) == []


def test_rejects_invalid_hold_interval() -> None:
    with pytest.raises(ValueError):
        GestureLifecycleTracker(hold_interval=0.0)
    with pytest.raises(ValueError):
        GestureLifecycleTracker(hold_interval=-1.0)


def test_event_flags_are_mutually_exclusive() -> None:
    event = LifecycleEvent("held", "Right", "Fist", "Fist", 1.0, duration=1.0)
    flags = [event.is_started, event.is_held, event.is_changed, event.is_ended]
    assert flags == [False, True, False, False]


def test_lifecycle_follows_pipeline_gesture_episodes() -> None:
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=1)
    tracker = GestureLifecycleTracker(hold_interval=0.5)
    fist = HandObservation(tuple(make_hand()), "Right", 0.9)
    palm = HandObservation(
        tuple(make_hand({"index", "middle", "ring", "pinky"}, thumb=True)),
        "Right",
        0.9,
    )

    started = tracker.process(pipeline.process([fist], timestamp=0.0), 0.0)
    assert [event.kind for event in started] == ["started"]
    assert started[0].gesture == Gesture.FIST.value
    assert started[0].hand == "Right"

    changed = tracker.process(pipeline.process([palm], timestamp=0.2), 0.2)
    assert [event.kind for event in changed] == ["changed"]
    assert changed[0].previous == Gesture.FIST.value
    assert changed[0].gesture == Gesture.OPEN_PALM.value

    held = tracker.process(pipeline.process([palm], timestamp=0.75), 0.75)
    assert [event.kind for event in held] == ["held"]
    assert held[0].duration == pytest.approx(0.55)

    ended = tracker.process(pipeline.process([], timestamp=0.85), 0.85)
    assert [event.kind for event in ended] == ["ended"]
    assert ended[0].previous == Gesture.OPEN_PALM.value
    assert ended[0].duration == pytest.approx(0.65)
