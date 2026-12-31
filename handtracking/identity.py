"""Persistent hand identity tracking across frames.

Assigns stable identifiers to detected hands so that gesture history and
event tracking remain consistent even when hands cross, are temporarily
occluded, or reappear. Identity is based on landmark proximity combined
with handedness as a soft hint -- handedness labels alone are not
sufficient to uniquely identify a physical hand.
"""

from __future__ import annotations

from dataclasses import dataclass

from .landmarks import Point, distance, hand_center
from .types import HandObservation, Timestamp


@dataclass(slots=True)
class _TrackedIdentity:
    """Internal state for one tracked hand identity."""

    hand_id: str
    last_center: Point
    last_handedness: str
    last_seen: Timestamp
    disappear_count: int = 0


class HandIdentityTracker:
    """Assigns stable hand IDs across frames.

    Uses Euclidean distance between hand centers as the primary association
    metric, with handedness as a tie-breaker hint. Hands that disappear for
    more than ``max_disappear_frames`` are dropped and may receive a new ID
    on reappearance.
    """

    def __init__(
        self,
        *,
        max_disappear_frames: int = 10,
        max_association_distance: float = 0.15,
        id_prefix: str = "hand",
    ) -> None:
        if max_disappear_frames < 1:
            raise ValueError("max_disappear_frames must be at least 1")
        if max_association_distance <= 0:
            raise ValueError("max_association_distance must be greater than 0")
        self._max_disappear_frames = max_disappear_frames
        self._max_association_distance = max_association_distance
        self._id_prefix = id_prefix
        self._identities: dict[str, _TrackedIdentity] = {}
        self._next_index = 0

    def _new_id(self) -> str:
        identity_id = f"{self._id_prefix}-{self._next_index}"
        self._next_index += 1
        return identity_id

    def _center(self, landmarks: tuple[Point, ...]) -> Point:
        return hand_center(landmarks)

    def associate(
        self,
        observations: list[HandObservation],
        timestamp: Timestamp,
    ) -> list[tuple[HandObservation, str]]:
        """Associate observations with stable hand IDs.

        Returns a list of ``(observation, hand_id)`` pairs. Existing IDs are
        reused when a hand is close enough to its last known position.
        Unmatched observations receive new IDs. Identities not seen in this
        frame have their disappear counter incremented; identities absent
        for too long are removed.
        """
        # Mark all existing identities as not seen this frame.
        for identity in self._identities.values():
            identity.disappear_count += 1

        # Remove identities that have been absent too long.
        gone = [
            key
            for key, identity in self._identities.items()
            if identity.disappear_count > self._max_disappear_frames
        ]
        for key in gone:
            del self._identities[key]

        results: list[tuple[HandObservation, str]] = []
        used_ids: set[str] = set()

        # Sort observations by detection order (already in list order).
        for observation in observations:
            center = self._center(observation.landmarks)
            best_key: str | None = None
            best_distance = float("inf")

            for key, identity in self._identities.items():
                if key in used_ids:
                    continue
                dist = distance(center, identity.last_center)
                if dist > self._max_association_distance:
                    continue
                # Handedness agreement is a soft tie-breaker only: it improves
                # ranking between nearby candidates without relaxing the
                # distance gate.
                handedness_penalty = (
                    0.0 if identity.last_handedness == observation.handedness else 0.05
                )
                score = dist + handedness_penalty
                if score < best_distance:
                    best_distance = score
                    best_key = key

            if best_key is not None:
                used_ids.add(best_key)
                identity = self._identities[best_key]
                identity.last_center = center
                identity.last_handedness = observation.handedness
                identity.last_seen = timestamp
                identity.disappear_count = 0
                results.append((observation, best_key))
            else:
                new_id = self._new_id()
                self._identities[new_id] = _TrackedIdentity(
                    hand_id=new_id,
                    last_center=center,
                    last_handedness=observation.handedness,
                    last_seen=timestamp,
                )
                used_ids.add(new_id)
                results.append((observation, new_id))

        return results

    def active_ids(self) -> list[str]:
        """Return IDs of hands seen in the most recent frame."""
        return [
            identity.hand_id
            for identity in self._identities.values()
            if identity.disappear_count == 0
        ]

    def reset(self) -> None:
        """Forget all tracked identities.

        The ID counter is intentionally not reset so that identities from
        before the reset are never reused in event history.
        """
        self._identities.clear()
