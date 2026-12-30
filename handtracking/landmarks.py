"""Geometry helpers for MediaPipe's 21-point hand landmark layout."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

WRIST = 0
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_PIP = 6
INDEX_TIP = 8
MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_TIP = 12
RING_MCP = 13
RING_PIP = 14
RING_TIP = 16
PINKY_MCP = 17
PINKY_PIP = 18
PINKY_TIP = 20

FINGER_JOINTS: dict[str, tuple[int, int, int]] = {
    "index": (INDEX_MCP, INDEX_PIP, INDEX_TIP),
    "middle": (MIDDLE_MCP, MIDDLE_PIP, MIDDLE_TIP),
    "ring": (RING_MCP, RING_PIP, RING_TIP),
    "pinky": (PINKY_MCP, PINKY_PIP, PINKY_TIP),
}

FINGERTIPS = (THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP)

HAND_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (17, 18),
    (18, 19),
    (19, 20),
    (0, 17),
)


DEFAULT_PINCH_THRESHOLD = 0.35
FINGER_ORDER: tuple[str, ...] = ("thumb", "index", "middle", "ring", "pinky")


@dataclass(frozen=True, slots=True)
class Point:
    """A landmark in normalized image coordinates."""

    x: float
    y: float
    z: float = 0.0


def distance(a: Point, b: Point) -> float:
    """Euclidean distance in the image plane."""
    return math.hypot(a.x - b.x, a.y - b.y)


def distance_3d(a: Point, b: Point) -> float:
    """Euclidean distance including MediaPipe's relative depth."""
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def angle_deg(a: Point, b: Point, c: Point) -> float:
    """Return the angle ABC in degrees."""
    ab = (a.x - b.x, a.y - b.y)
    cb = (c.x - b.x, c.y - b.y)
    denominator = math.hypot(*ab) * math.hypot(*cb)
    if denominator == 0.0:
        return 0.0
    cosine = max(-1.0, min(1.0, (ab[0] * cb[0] + ab[1] * cb[1]) / denominator))
    return math.degrees(math.acos(cosine))


def palm_size(points: Sequence[Point]) -> float:
    """Use wrist-to-middle-knuckle length as a scale reference."""
    if len(points) < 21:
        raise ValueError("expected 21 hand landmarks")
    return max(distance(points[WRIST], points[MIDDLE_MCP]), 1e-6)


def finger_extended(points: Sequence[Point], mcp: int, pip: int, tip: int) -> bool:
    """A straight finger puts its tip farther from the wrist than its PIP joint."""
    return distance(points[tip], points[WRIST]) > distance(points[pip], points[WRIST]) * 1.08


def thumb_extended(points: Sequence[Point]) -> bool:
    """Measure the thumb tip against the pinky base, which sits on the palm."""
    tip_distance = distance(points[THUMB_TIP], points[PINKY_MCP])
    joint_distance = distance(points[3], points[PINKY_MCP])
    return tip_distance > joint_distance * 1.05


def finger_states(points: Sequence[Point]) -> dict[str, bool]:
    """Return extension flags for the thumb and four fingers."""
    if len(points) < 21:
        raise ValueError("expected 21 hand landmarks")
    states = {
        name: finger_extended(points, mcp, pip, tip)
        for name, (mcp, pip, tip) in FINGER_JOINTS.items()
    }
    states["thumb"] = thumb_extended(points)
    return states


def pinch_ratio(points: Sequence[Point]) -> float:
    """Thumb-tip to index-tip distance, scaled by palm size."""
    return distance(points[THUMB_TIP], points[INDEX_TIP]) / palm_size(points)


def hand_center(points: Sequence[Point]) -> Point:
    """Average landmark position, useful for placing labels."""
    return Point(
        sum(point.x for point in points) / len(points),
        sum(point.y for point in points) / len(points),
    )


def thumb_points_up(points: Sequence[Point]) -> bool:
    """Image coordinates grow downward, so a raised thumb has a smaller y than the wrist."""
    return points[THUMB_TIP].y < points[WRIST].y - palm_size(points) * 0.15


@dataclass(frozen=True, slots=True)
class HandFeatures:
    """Derived geometry and gesture features for one detected hand."""

    fingers: dict[str, bool]
    palm_size: float
    pinch_ratio: float
    pinch_threshold: float = DEFAULT_PINCH_THRESHOLD
    thumb_up: bool = False
    center: Point = Point(0.0, 0.0)

    @property
    def pinch(self) -> bool:
        """Whether thumb and index tips are closer than the configured threshold."""
        return self.pinch_ratio < self.pinch_threshold

    @property
    def extended_fingers(self) -> tuple[str, ...]:
        """Names of extended fingers in canonical finger order."""
        return tuple(name for name in FINGER_ORDER if self.fingers.get(name, False))

    @property
    def extended_count(self) -> int:
        """Number of extended fingers (including the thumb)."""
        return len(self.extended_fingers)


def extract_features(
    points: Sequence[Point],
    *,
    pinch_threshold: float = DEFAULT_PINCH_THRESHOLD,
) -> HandFeatures:
    """Compute reusable hand features with a single palm-size measurement."""
    if len(points) < 21:
        raise ValueError("expected 21 hand landmarks")
    scale = palm_size(points)
    ratio = distance(points[THUMB_TIP], points[INDEX_TIP]) / scale
    raised = points[THUMB_TIP].y < points[WRIST].y - scale * 0.15
    return HandFeatures(
        fingers=finger_states(points),
        palm_size=scale,
        pinch_ratio=ratio,
        pinch_threshold=pinch_threshold,
        thumb_up=raised,
        center=hand_center(points),
    )
