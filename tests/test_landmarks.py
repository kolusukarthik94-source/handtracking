from __future__ import annotations

import math

import pytest

from handtracking.landmarks import (
    DEFAULT_PINCH_THRESHOLD,
    HandFeatures,
    Point,
    angle_deg,
    distance,
    distance_3d,
    extract_features,
    finger_states,
    hand_center,
    palm_size,
    pinch_ratio,
    thumb_points_up,
)
from tests.hand_factory import make_hand


def test_distance_and_angle() -> None:
    assert distance(Point(0.0, 0.0), Point(3.0, 4.0)) == pytest.approx(5.0)
    assert distance_3d(Point(0.0, 0.0, 0.0), Point(1.0, 2.0, 2.0)) == pytest.approx(3.0)
    assert angle_deg(Point(1.0, 0.0), Point(0.0, 0.0), Point(0.0, 1.0)) == pytest.approx(90.0)
    assert angle_deg(Point(0.0, 0.0), Point(1.0, 0.0), Point(2.0, 0.0)) == pytest.approx(180.0)
    assert angle_deg(Point(0.0, 0.0), Point(0.0, 0.0), Point(1.0, 0.0)) == 0.0


def test_open_hand_states() -> None:
    points = make_hand({"index", "middle", "ring", "pinky"}, thumb=True)
    states = finger_states(points)
    assert all(states.values())
    assert palm_size(points) == pytest.approx(0.30)
    assert pinch_ratio(points) > 0.8
    assert thumb_points_up(points)


def test_fist_states() -> None:
    points = make_hand()
    states = finger_states(points)
    assert not any(states.values())


def test_pinch_is_near_zero() -> None:
    points = make_hand(pinch=True)
    assert pinch_ratio(points) == pytest.approx(0.0)


def test_invalid_landmark_count() -> None:
    with pytest.raises(ValueError):
        palm_size([Point(0.0, 0.0)] * 5)
    with pytest.raises(ValueError):
        finger_states([Point(0.0, 0.0)] * 5)


def test_acute_angle() -> None:
    angle = angle_deg(Point(1.0, 0.0), Point(0.0, 0.0), Point(1.0, 1.0))
    assert angle == pytest.approx(45.0)
    assert math.isclose(angle, 45.0)


def test_extract_features_matches_individual_helpers() -> None:
    points = make_hand({"index", "middle", "ring", "pinky"}, thumb=True)
    features = extract_features(points)
    assert isinstance(features, HandFeatures)
    assert features.fingers == finger_states(points)
    assert features.palm_size == pytest.approx(palm_size(points))
    assert features.pinch_ratio == pytest.approx(pinch_ratio(points))
    assert features.pinch_threshold == pytest.approx(DEFAULT_PINCH_THRESHOLD)
    assert features.pinch is False
    assert features.thumb_up is thumb_points_up(points)
    assert features.center == hand_center(points)
    assert features.extended_fingers == ("thumb", "index", "middle", "ring", "pinky")
    assert features.extended_count == 5


def test_extract_features_pinch_uses_threshold() -> None:
    pose = make_hand({"middle", "ring", "pinky"})
    pose[4] = Point(0.50, 0.74)
    features = extract_features(pose)
    assert features.pinch_ratio == pytest.approx(0.05 / 0.30)
    assert features.pinch is True
    assert features.extended_fingers == ("middle", "ring", "pinky")
    assert features.extended_count == 3
    assert extract_features(pose, pinch_threshold=0.1).pinch is False


def test_extract_features_requires_21_landmarks() -> None:
    with pytest.raises(ValueError, match="21 hand landmarks"):
        extract_features([Point(0.0, 0.0)] * 20)
