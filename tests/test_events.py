"""Tests for gesture event generation."""

from __future__ import annotations

import pytest

from handtracking.events import GestureEvent, GestureEventGenerator
from handtracking.gestures import GestureEngine
from handtracking.pipeline import FrameResult, ProcessingPipeline, TrackedHand
from handtracking.types import HandObservation, hand_key
from tests.hand_factory import make_hand


def _hand(gesture: str, handedness: str = "Right") -> TrackedHand:
    return TrackedHand(landmarks=(), handedness=handedness, score=0.9, gesture=gesture)


def _frame(*hands: TrackedHand) -> FrameResult:
    return FrameResult(tuple(hands))


def test_hand_key_uses_handedness_or_index() -> None:
    assert hand_key("Left", 0) == "Left"
    assert hand_key("Right", 1) == "Right"
    assert hand_key("Unknown", 2) == "hand-2"


def test_first_frame_emits_appear_events() -> None:
    generator = GestureEventGenerator()
    events = generator.process(_frame(_hand("Fist")), timestamp=1.5)

    assert len(events) == 1
    event = events[0]
    assert event.kind == "appear"
    assert event.hand == "Right"
    assert event.gesture == "Fist"
    assert event.previous is None
    assert event.timestamp == pytest.approx(1.5)
    assert event.is_appear and not event.is_change and not event.is_disappear
    assert generator.active_hands == {"Right": "Fist"}


def test_unchanged_frame_emits_no_events() -> None:
    generator = GestureEventGenerator()
    generator.process(_frame(_hand("Fist")), timestamp=1.0)

    assert generator.process(_frame(_hand("Fist")), timestamp=2.0) == []


def test_gesture_change_emits_change_event() -> None:
    generator = GestureEventGenerator()
    generator.process(_frame(_hand("Fist")), timestamp=1.0)

    events = generator.process(_frame(_hand("Open palm")), timestamp=2.0)

    assert len(events) == 1
    event = events[0]
    assert event.kind == "change"
    assert event.previous == "Fist"
    assert event.gesture == "Open palm"
    assert event.timestamp == pytest.approx(2.0)
    assert event.is_change
    assert generator.active_hands == {"Right": "Open palm"}


def test_hand_leaving_frame_emits_disappear_event() -> None:
    generator = GestureEventGenerator()
    generator.process(_frame(_hand("Peace", handedness="Left")), timestamp=1.0)

    events = generator.process(_frame(), timestamp=2.0)

    assert len(events) == 1
    event = events[0]
    assert event.kind == "disappear"
    assert event.hand == "Left"
    assert event.gesture is None
    assert event.previous == "Peace"
    assert event.is_disappear
    assert generator.active_hands == {}


def test_reappearing_hand_emits_appear_again() -> None:
    generator = GestureEventGenerator()
    generator.process(_frame(_hand("Fist")), timestamp=1.0)
    generator.process(_frame(), timestamp=2.0)

    events = generator.process(_frame(_hand("Fist")), timestamp=3.0)

    assert [event.kind for event in events] == ["appear"]
    assert events[0].previous is None


def test_hands_are_tracked_independently() -> None:
    generator = GestureEventGenerator()
    generator.process(
        _frame(_hand("Fist", handedness="Left"), _hand("Fist", handedness="Right")),
        timestamp=1.0,
    )

    events = generator.process(
        _frame(_hand("Fist", handedness="Left"), _hand("Peace", handedness="Right")),
        timestamp=2.0,
    )

    assert [(event.hand, event.kind) for event in events] == [("Right", "change")]
    assert generator.active_hands == {"Left": "Fist", "Right": "Peace"}


def test_unknown_handedness_uses_index_keys() -> None:
    generator = GestureEventGenerator()

    events = generator.process(
        _frame(_hand("Fist", handedness="Unknown"), _hand("Fist", handedness="Unknown")),
        timestamp=1.0,
    )

    assert [event.hand for event in events] == ["hand-0", "hand-1"]
    assert generator.active_hands == {"hand-0": "Fist", "hand-1": "Fist"}


def test_events_ordered_changes_first_then_disappears() -> None:
    generator = GestureEventGenerator()
    generator.process(
        _frame(_hand("Fist", handedness="Left"), _hand("Fist", handedness="Right")),
        timestamp=1.0,
    )

    events = generator.process(_frame(_hand("Open palm", handedness="Left")), timestamp=2.0)

    assert [(event.hand, event.kind) for event in events] == [
        ("Left", "change"),
        ("Right", "disappear"),
    ]


def test_reset_forgets_hands_without_disappear_events() -> None:
    generator = GestureEventGenerator()
    generator.process(_frame(_hand("Fist")), timestamp=1.0)

    generator.reset()

    assert generator.active_hands == {}
    events = generator.process(_frame(_hand("Fist")), timestamp=2.0)
    assert [event.kind for event in events] == ["appear"]


def test_active_hands_snapshot_is_a_copy() -> None:
    generator = GestureEventGenerator()
    generator.process(_frame(_hand("Fist")), timestamp=1.0)

    snapshot = generator.active_hands
    snapshot["Right"] = "Open palm"

    assert generator.active_hands == {"Right": "Fist"}


def test_events_follow_pipeline_smoothing() -> None:
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=1)
    generator = GestureEventGenerator()
    fist = HandObservation(tuple(make_hand()), "Right", 0.9)
    palm = HandObservation(
        tuple(make_hand({"index", "middle", "ring", "pinky"}, thumb=True)), "Right", 0.9
    )

    first = pipeline.process([fist])
    second = pipeline.process([fist])
    third = pipeline.process([palm])

    events = [
        *generator.process(first, timestamp=1.0),
        *generator.process(second, timestamp=2.0),
        *generator.process(third, timestamp=3.0),
    ]

    assert [(event.kind, event.previous, event.gesture) for event in events] == [
        ("appear", None, "Fist"),
        ("change", "Fist", "Open palm"),
    ]
    assert events[1].timestamp == pytest.approx(3.0)


def test_event_helpers_on_all_kinds() -> None:
    appear = GestureEvent("appear", "Right", "Fist", None, 1.0)
    change = GestureEvent("change", "Right", "Fist", "Open palm", 2.0)
    disappear = GestureEvent("disappear", "Right", None, "Fist", 3.0)

    assert (appear.is_appear, appear.is_change, appear.is_disappear) == (True, False, False)
    assert (change.is_appear, change.is_change, change.is_disappear) == (False, True, False)
    assert (
        disappear.is_appear,
        disappear.is_change,
        disappear.is_disappear,
    ) == (False, False, True)
