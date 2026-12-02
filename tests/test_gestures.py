from __future__ import annotations

import pytest

from handtracking.gestures import Gesture, GestureSmoother, classify_gesture
from tests.hand_factory import make_hand


@pytest.mark.parametrize(
    ("extended", "thumb", "expected"),
    [
        ({"index", "middle", "ring", "pinky"}, True, Gesture.OPEN_PALM),
        (set(), False, Gesture.FIST),
        ({"index", "middle"}, False, Gesture.PEACE),
        ({"index"}, False, Gesture.POINTING),
        (set(), True, Gesture.THUMBS_UP),
        ({"index", "middle", "ring"}, False, Gesture.UNKNOWN),
    ],
)
def test_classify_static_gestures(
    extended: set[str],
    thumb: bool,
    expected: Gesture,
) -> None:
    assert classify_gesture(make_hand(extended, thumb=thumb)) is expected


def test_pinch_and_ok() -> None:
    assert classify_gesture(make_hand(pinch=True)) is Gesture.PINCH
    ok_hand = make_hand({"middle", "ring", "pinky"}, pinch=True)
    assert classify_gesture(ok_hand) is Gesture.OK


def test_smoother_requires_a_majority() -> None:
    smoother = GestureSmoother(window=3)
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    assert smoother.update(Gesture.FIST) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.OPEN_PALM


def test_smoother_reset() -> None:
    smoother = GestureSmoother(window=3)
    smoother.update(Gesture.PEACE)
    smoother.update(Gesture.PEACE)
    assert smoother.update(Gesture.PEACE) is Gesture.PEACE
    smoother.reset()
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN


def test_smoother_rejects_empty_window() -> None:
    with pytest.raises(ValueError):
        GestureSmoother(window=0)


def test_classifier_rejects_short_input() -> None:
    with pytest.raises(ValueError):
        classify_gesture([])
