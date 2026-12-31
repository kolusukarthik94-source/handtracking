"""Tests for persistent hand identity tracking."""

from __future__ import annotations

import pytest

from handtracking.identity import HandIdentityTracker
from handtracking.landmarks import Point
from handtracking.types import HandObservation


def _make_observation(x: float, y: float, handedness: str = "Right") -> HandObservation:
    points = [Point(0.0, 0.0)] * 21
    points[0] = Point(x, y, 0.0)  # wrist
    points[8] = Point(x + 0.05, y + 0.05, 0.0)  # index tip
    return HandObservation(tuple(points), handedness, 0.9)


def test_assigns_new_ids_for_first_frame() -> None:
    tracker = HandIdentityTracker()
    obs = [_make_observation(0.1, 0.1), _make_observation(0.8, 0.1, handedness="Left")]
    results = tracker.associate(obs, timestamp=0.0)
    ids = [hand_id for _, hand_id in results]
    assert len(ids) == 2
    assert ids[0] != ids[1]


def test_reuses_ids_for_stable_hands() -> None:
    tracker = HandIdentityTracker()
    obs1 = [_make_observation(0.1, 0.1), _make_observation(0.8, 0.1, handedness="Left")]
    results1 = tracker.associate(obs1, timestamp=0.0)
    ids1 = [hand_id for _, hand_id in results1]

    # Same positions, small movement -- should reuse same IDs.
    obs2 = [
        _make_observation(0.105, 0.105),
        _make_observation(0.795, 0.105, handedness="Left"),
    ]
    results2 = tracker.associate(obs2, timestamp=0.1)
    ids2 = [hand_id for _, hand_id in results2]
    assert ids1 == ids2


def test_handles_temporary_disappearance() -> None:
    tracker = HandIdentityTracker(max_disappear_frames=5)
    obs1 = [_make_observation(0.1, 0.1)]
    results1 = tracker.associate(obs1, timestamp=0.0)
    hand_id = results1[0][1]

    # Hand disappears for 3 frames (empty observations).
    for i in range(3):
        tracker.associate([], timestamp=float(i + 1))

    # Hand reappears at same position -- should get same ID.
    obs2 = [_make_observation(0.1, 0.1)]
    results2 = tracker.associate(obs2, timestamp=4.0)
    assert results2[0][1] == hand_id


def test_drops_identity_after_max_disappear() -> None:
    tracker = HandIdentityTracker(max_disappear_frames=1)
    obs1 = [_make_observation(0.1, 0.1)]
    results1 = tracker.associate(obs1, timestamp=0.0)
    hand_id = results1[0][1]

    # Disappear for 2 frames (more than max_disappear_frames=1).
    tracker.associate([], timestamp=1.0)
    tracker.associate([], timestamp=2.0)

    # Reappear -- should get a new ID since old one was dropped.
    obs2 = [_make_observation(0.1, 0.1)]
    results2 = tracker.associate(obs2, timestamp=3.0)
    assert results2[0][1] != hand_id


def test_distinguishes_far_apart_hands_by_position() -> None:
    tracker = HandIdentityTracker(max_association_distance=0.05)
    obs1 = [
        _make_observation(0.1, 0.1, handedness="Right"),
        _make_observation(0.9, 0.1, handedness="Left"),
    ]
    results1 = tracker.associate(obs1, timestamp=0.0)
    ids1 = [hand_id for _, hand_id in results1]
    assert ids1[0] != ids1[1]

    # Same positions again -- each hand reuses its own ID.
    results2 = tracker.associate(obs1, timestamp=0.1)
    assert [hand_id for _, hand_id in results2] == ids1

    # Hands swapped positions -- each position keeps the identity of the
    # hand that was last seen there (position-based association).
    obs_swapped = [
        _make_observation(0.9, 0.1, handedness="Right"),
        _make_observation(0.1, 0.1, handedness="Left"),
    ]
    results3 = tracker.associate(obs_swapped, timestamp=0.2)
    ids3 = [hand_id for _, hand_id in results3]
    assert ids3 == [ids1[1], ids1[0]]


def test_rejects_invalid_config() -> None:
    with pytest.raises(ValueError):
        HandIdentityTracker(max_disappear_frames=0)
    with pytest.raises(ValueError):
        HandIdentityTracker(max_association_distance=0.0)


def test_active_ids() -> None:
    tracker = HandIdentityTracker()
    obs = [_make_observation(0.1, 0.1)]
    results = tracker.associate(obs, timestamp=0.0)
    assert tracker.active_ids() == [results[0][1]]

    tracker.associate([], timestamp=1.0)
    assert tracker.active_ids() == []


def test_reset_clears_all_identities() -> None:
    tracker = HandIdentityTracker()
    obs = [_make_observation(0.1, 0.1)]
    results = tracker.associate(obs, timestamp=0.0)
    hand_id = results[0][1]

    tracker.reset()
    results2 = tracker.associate(obs, timestamp=1.0)
    assert results2[0][1] != hand_id
