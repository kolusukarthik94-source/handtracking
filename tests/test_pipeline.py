from __future__ import annotations

import pytest

from handtracking.gestures import Gesture, GestureEngine, GestureRule
from handtracking.landmarks import Point
from handtracking.pipeline import FrameResult, ProcessingPipeline, TrackedHand
from handtracking.types import HandObservation
from tests.hand_factory import make_hand


def _observation(
    points: list[Point],
    handedness: str = "Right",
    score: float = 0.9,
) -> HandObservation:
    return HandObservation(tuple(points), handedness, score)


def test_empty_frame_result() -> None:
    pipeline = ProcessingPipeline(GestureEngine())
    result = pipeline.process([])
    assert isinstance(result, FrameResult)
    assert result.hands == ()
    assert result.hand_count == 0
    assert result.gestures == ()


def test_process_classifies_hands_and_preserves_observation_data() -> None:
    points = make_hand({"index", "middle", "ring", "pinky"}, thumb=True)
    observation = _observation(points, handedness="Left", score=0.73)
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=1)

    result = pipeline.process([observation])

    assert result.hand_count == 1
    assert result.gestures == (Gesture.OPEN_PALM.value,)
    hand = result.hands[0]
    assert isinstance(hand, TrackedHand)
    assert hand.landmarks == tuple(points)
    assert hand.handedness == "Left"
    assert hand.score == pytest.approx(0.73)
    assert hand.gesture == Gesture.OPEN_PALM.value


def test_pipeline_smooths_gestures_per_hand_with_window() -> None:
    fist = _observation(make_hand())
    open_palm = _observation(make_hand({"index", "middle", "ring", "pinky"}, thumb=True))
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=3)

    labels = [
        pipeline.process([fist]).gestures[0],
        pipeline.process([fist]).gestures[0],
        pipeline.process([open_palm]).gestures[0],
        pipeline.process([open_palm]).gestures[0],
    ]

    assert labels == ["Unknown", "Fist", "Fist", "Open palm"]


def test_unknown_handedness_uses_index_keys() -> None:
    first = _observation(make_hand(), handedness="Unknown")
    second = _observation(
        make_hand({"index", "middle", "ring", "pinky"}, thumb=True),
        handedness="Unknown",
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    for _ in range(2):
        result = pipeline.process([first, second])

    assert result.gestures == (Gesture.FIST.value, Gesture.OPEN_PALM.value)


def test_disappearing_hand_drops_smoothing_history() -> None:
    fist = _observation(make_hand())
    open_palm = _observation(make_hand({"index", "middle", "ring", "pinky"}, thumb=True))
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    assert pipeline.process([fist]).gestures == ("Unknown",)
    assert pipeline.process([fist]).gestures == ("Fist",)
    assert pipeline.process([]).gestures == ()
    assert pipeline.process([open_palm]).gestures == ("Unknown",)
    assert pipeline.process([open_palm]).gestures == ("Open palm",)


def test_hands_with_different_handedness_are_smoothed_independently() -> None:
    fist = _observation(make_hand(), handedness="Right")
    open_palm = _observation(
        make_hand({"index", "middle", "ring", "pinky"}, thumb=True),
        handedness="Left",
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    for _ in range(2):
        result = pipeline.process([fist, open_palm])

    assert result.hand_count == 2
    assert [hand.handedness for hand in result.hands] == ["Right", "Left"]
    assert result.gestures == (Gesture.FIST.value, Gesture.OPEN_PALM.value)


def test_reset_clears_smoothing_history() -> None:
    fist = _observation(make_hand())
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    pipeline.process([fist])
    assert pipeline.process([fist]).gestures == ("Fist",)

    pipeline.reset()
    assert pipeline.process([fist]).gestures == ("Unknown",)
    assert pipeline.process([fist]).gestures == ("Fist",)


def test_custom_engine_unknown_label_and_rules() -> None:
    engine = GestureEngine(
        [GestureRule(name="Rock", index="folded", middle="folded", ring="folded", pinky="folded")],
        unknown_label="Nothing",
    )
    pipeline = ProcessingPipeline(engine, smoothing_window=1)
    assert pipeline.engine is engine
    assert pipeline.smoothing_window == 1
    assert pipeline.process([_observation(make_hand())]).gestures == ("Rock",)
    open_hand = make_hand({"index", "middle", "ring", "pinky"})
    assert pipeline.process([_observation(open_hand)]).gestures == ("Nothing",)


def test_invalid_smoothing_window_raises() -> None:
    with pytest.raises(ValueError, match="smoothing_window must be at least 1"):
        ProcessingPipeline(GestureEngine(), smoothing_window=0)


def test_pipeline_assigns_stable_hand_ids_across_frames() -> None:
    fist = _observation(make_hand(), handedness="Right")
    palm = _observation(
        make_hand({"index", "middle", "ring", "pinky"}, thumb=True),
        handedness="Left",
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=1)

    first = pipeline.process([fist, palm], timestamp=0.0)
    ids = [hand.hand_id for hand in first.hands]
    assert all(ids)
    assert ids[0] != ids[1]

    second = pipeline.process([fist, palm], timestamp=0.1)
    assert [hand.hand_id for hand in second.hands] == ids


def test_pipeline_identity_survives_detection_order_change() -> None:
    fist = _observation(make_hand(), handedness="Right")
    palm = _observation(
        make_hand({"index", "middle", "ring", "pinky"}, thumb=True),
        handedness="Left",
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=1)

    first = pipeline.process([fist, palm], timestamp=0.0)
    fist_id = first.hands[0].hand_id
    palm_id = first.hands[1].hand_id

    second = pipeline.process([palm, fist], timestamp=0.1)
    assert second.hands[0].hand_id == palm_id
    assert second.hands[1].hand_id == fist_id


def test_pipeline_reset_forgets_identities() -> None:
    fist = _observation(make_hand())
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    first_id = pipeline.process([fist]).hands[0].hand_id
    pipeline.reset()
    second_id = pipeline.process([fist]).hands[0].hand_id
    assert second_id != first_id
    assert pipeline.process([fist]).hands[0].hand_id == second_id
