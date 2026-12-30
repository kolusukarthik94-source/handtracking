from __future__ import annotations

import pytest

from handtracking.gestures import (
    PINCH_THRESHOLD,
    Gesture,
    GestureEngine,
    GestureRule,
    classify_gesture,
)
from handtracking.landmarks import Point, palm_size, pinch_ratio, thumb_extended, thumb_points_up
from tests.hand_factory import make_hand


def test_pinch_threshold_boundary_is_strict() -> None:
    pose = make_hand({"middle", "ring", "pinky"})
    target = palm_size(pose) * PINCH_THRESHOLD
    index_tip = pose[8]
    engine = GestureEngine()

    pose[4] = Point(index_tip.x + target - 1e-6, index_tip.y)
    assert pinch_ratio(pose) < PINCH_THRESHOLD
    assert engine.predict(pose).label == Gesture.OK.value
    assert classify_gesture(pose) is Gesture.OK

    pose[4] = Point(index_tip.x + target + 1e-6, index_tip.y)
    assert pinch_ratio(pose) > PINCH_THRESHOLD
    assert engine.predict(pose).label == Gesture.UNKNOWN.value
    assert classify_gesture(pose) is Gesture.UNKNOWN


def test_classify_gesture_respects_custom_pinch_threshold() -> None:
    pose = make_hand({"middle", "ring", "pinky"})
    ratio = pinch_ratio(pose)
    assert PINCH_THRESHOLD < ratio < 0.5
    assert classify_gesture(pose) is Gesture.UNKNOWN
    assert classify_gesture(pose, pinch_threshold=0.5) is Gesture.OK


def test_pinch_rules_take_priority_over_other_gestures() -> None:
    pinched_fist = make_hand(pinch=True)
    assert classify_gesture(pinched_fist) is Gesture.PINCH

    pinched_open = make_hand({"index", "middle", "ring", "pinky"}, pinch=True)
    assert classify_gesture(pinched_open) is Gesture.OK


def test_thumbs_up_requires_an_extended_thumb_pointing_up() -> None:
    raised = make_hand(thumb=True)
    assert thumb_extended(raised)
    assert thumb_points_up(raised)
    assert classify_gesture(raised) is Gesture.THUMBS_UP

    lowered = make_hand(thumb=True)
    lowered[4] = Point(lowered[4].x, lowered[0].y + 0.05)
    assert thumb_extended(lowered)
    assert not thumb_points_up(lowered)
    assert classify_gesture(lowered) is Gesture.FIST

    folded_but_raised = make_hand()
    assert not thumb_extended(folded_but_raised)
    assert thumb_points_up(folded_but_raised)
    assert classify_gesture(folded_but_raised) is Gesture.FIST


def test_pointing_and_peace_ignore_thumb_state() -> None:
    assert classify_gesture(make_hand({"index"})) is Gesture.POINTING
    assert classify_gesture(make_hand({"index"}, thumb=True)) is Gesture.POINTING
    assert classify_gesture(make_hand({"index", "middle"})) is Gesture.PEACE
    assert classify_gesture(make_hand({"index", "middle"}, thumb=True)) is Gesture.PEACE


def test_open_palm_ignores_thumb_state() -> None:
    fingers = {"index", "middle", "ring", "pinky"}
    assert classify_gesture(make_hand(fingers)) is Gesture.OPEN_PALM
    assert classify_gesture(make_hand(fingers, thumb=True)) is Gesture.OPEN_PALM


@pytest.mark.parametrize(
    "extended",
    [
        {"middle", "ring", "pinky"},
        {"index", "middle", "ring"},
        {"ring"},
    ],
)
def test_non_gesture_finger_combinations_are_unknown(extended: set[str]) -> None:
    assert classify_gesture(make_hand(extended)) is Gesture.UNKNOWN


def test_custom_rules_use_first_match_priority() -> None:
    engine = GestureEngine(
        [
            GestureRule(name="Index extended", index="extended"),
            GestureRule(name="Index extended too", index="extended"),
        ]
    )
    assert engine.predict(make_hand({"index"})).label == "Index extended"


def test_explicit_false_pinch_condition_excludes_pinch() -> None:
    engine = GestureEngine([GestureRule(name="Not pinching", pinch=False)])
    assert engine.predict(make_hand(pinch=True)).label == "Unknown"
    assert engine.predict(make_hand()).label == "Not pinching"


def test_default_rule_order_is_stable() -> None:
    assert GestureEngine.default().labels == (
        "OK",
        "Pinch",
        "Open palm",
        "Thumbs up",
        "Fist",
        "Peace",
        "Pointing",
    )
