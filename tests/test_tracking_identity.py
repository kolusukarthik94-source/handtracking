from __future__ import annotations

from types import SimpleNamespace

from handtracking.gestures import Gesture, GestureEngine, GestureSmoother
from handtracking.pipeline import ProcessingPipeline
from handtracking.types import HandObservation, observations_from_result
from tests.hand_factory import make_hand


def _landmark(x: float, y: float, z: float) -> SimpleNamespace:
    return SimpleNamespace(x=x, y=y, z=z, visibility=0.99)


def _category(name: str | None, score: float) -> SimpleNamespace:
    return SimpleNamespace(category_name=name, score=score)


def test_observations_from_result_converts_landmarks_and_categories() -> None:
    result = SimpleNamespace(
        hand_landmarks=[
            [_landmark(0.1, 0.2, -0.3), _landmark(0.4, 0.5, 0.6)],
            [_landmark(0.7, 0.8, 0.9)],
        ],
        handedness=[[_category("Right", 0.91)], [_category("Left", 0.72)]],
    )

    observations = observations_from_result(result)

    assert len(observations) == 2
    first = observations[0]
    assert isinstance(first, HandObservation)
    assert first.handedness == "Right"
    assert first.score == 0.91
    assert len(first.landmarks) == 2
    assert (first.landmarks[0].x, first.landmarks[0].y, first.landmarks[0].z) == (
        0.1,
        0.2,
        -0.3,
    )
    assert (first.landmarks[1].x, first.landmarks[1].y, first.landmarks[1].z) == (
        0.4,
        0.5,
        0.6,
    )
    assert observations[1].handedness == "Left"
    assert observations[1].score == 0.72


def test_observations_from_result_handles_missing_handedness_entries() -> None:
    result = SimpleNamespace(
        hand_landmarks=[[_landmark(0.0, 0.0, 0.0)], [_landmark(0.1, 0.1, 0.1)]],
        handedness=[[], [_category(None, 0.4)]],
    )

    observations = observations_from_result(result)

    assert [observation.handedness for observation in observations] == [
        "Unknown",
        "Unknown",
    ]
    assert [observation.score for observation in observations] == [0.0, 0.4]


def test_observations_from_result_handles_missing_attributes() -> None:
    assert observations_from_result(SimpleNamespace()) == []
    assert observations_from_result(SimpleNamespace(hand_landmarks=None)) == []


def test_observations_from_result_without_handedness_attribute() -> None:
    result = SimpleNamespace(hand_landmarks=[[_landmark(0.2, 0.3, 0.4)]])
    observations = observations_from_result(result)
    assert len(observations) == 1
    assert observations[0].handedness == "Unknown"
    assert observations[0].score == 0.0


def test_smoothing_window_five_requires_three_votes_and_rejects_flicker() -> None:
    smoother = GestureSmoother(window=5)
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    assert smoother.update(Gesture.FIST) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.OPEN_PALM


def test_smoothing_tie_keeps_previously_stable_gesture() -> None:
    smoother = GestureSmoother(window=4)
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    assert smoother.update(Gesture.FIST) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.FIST
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.OPEN_PALM


def test_smoothing_reset_discards_partial_votes() -> None:
    smoother = GestureSmoother(window=3)
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    smoother.reset()
    assert smoother.update(Gesture.FIST) is Gesture.UNKNOWN
    assert smoother.update(Gesture.FIST) is Gesture.FIST


def test_identity_follows_handedness_when_detection_order_changes() -> None:
    right_fist = HandObservation(tuple(make_hand()), "Right", 0.9)
    left_open = HandObservation(
        tuple(make_hand({"index", "middle", "ring", "pinky"}, thumb=True)),
        "Left",
        0.8,
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    first_frame = pipeline.process([right_fist, left_open])
    assert first_frame.gestures == ("Unknown", "Unknown")

    second_frame = pipeline.process([left_open, right_fist])
    assert [hand.handedness for hand in second_frame.hands] == ["Left", "Right"]
    assert second_frame.gestures == (Gesture.OPEN_PALM.value, Gesture.FIST.value)


def test_identity_history_is_per_handedness_not_output_position() -> None:
    fist_right = HandObservation(tuple(make_hand()), "Right", 0.9)
    open_right = HandObservation(
        tuple(make_hand({"index", "middle", "ring", "pinky"}, thumb=True)),
        "Right",
        0.9,
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    pipeline.process([fist_right])
    result = pipeline.process([open_right])
    assert result.gestures == ("Unknown",)
    result = pipeline.process([open_right])
    assert result.gestures == (Gesture.OPEN_PALM.value,)


def test_unknown_hands_are_identified_by_detection_index() -> None:
    left_slot = HandObservation(tuple(make_hand()), "Unknown", 0.5)
    right_slot = HandObservation(
        tuple(make_hand({"index", "middle", "ring", "pinky"}, thumb=True)),
        "Unknown",
        0.5,
    )
    pipeline = ProcessingPipeline(GestureEngine(), smoothing_window=2)

    first = pipeline.process([left_slot, right_slot])
    second = pipeline.process([left_slot, right_slot])

    assert first.gestures == ("Unknown", "Unknown")
    assert second.gestures == (Gesture.FIST.value, Gesture.OPEN_PALM.value)
