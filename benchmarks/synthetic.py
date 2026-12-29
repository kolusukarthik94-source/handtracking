"""Deterministic synthetic 21-point hands for benchmark corpora."""

from __future__ import annotations

import random
from collections.abc import Sequence

from handtracking.landmarks import Point

FOLDED: dict[int, tuple[float, float]] = {
    0: (0.50, 0.90),
    1: (0.42, 0.80),
    2: (0.44, 0.76),
    3: (0.49, 0.72),
    4: (0.55, 0.68),
    5: (0.40, 0.62),
    6: (0.42, 0.70),
    7: (0.45, 0.74),
    8: (0.47, 0.78),
    9: (0.50, 0.60),
    10: (0.52, 0.68),
    11: (0.55, 0.72),
    12: (0.57, 0.76),
    13: (0.60, 0.62),
    14: (0.62, 0.70),
    15: (0.65, 0.74),
    16: (0.67, 0.78),
    17: (0.69, 0.66),
    18: (0.71, 0.73),
    19: (0.74, 0.77),
    20: (0.76, 0.81),
}

EXTENDED: dict[str, dict[int, tuple[float, float]]] = {
    "index": {
        5: (0.40, 0.62),
        6: (0.39, 0.52),
        7: (0.38, 0.45),
        8: (0.37, 0.38),
    },
    "middle": {
        9: (0.50, 0.60),
        10: (0.50, 0.48),
        11: (0.50, 0.40),
        12: (0.50, 0.32),
    },
    "ring": {
        13: (0.60, 0.62),
        14: (0.61, 0.50),
        15: (0.62, 0.43),
        16: (0.63, 0.36),
    },
    "pinky": {
        17: (0.69, 0.66),
        18: (0.70, 0.56),
        19: (0.71, 0.50),
        20: (0.72, 0.44),
    },
}

THUMB_OPEN = {
    1: (0.42, 0.80),
    2: (0.35, 0.74),
    3: (0.30, 0.68),
    4: (0.24, 0.62),
}


def synthetic_hand(
    extended: set[str] | None = None,
    *,
    thumb: bool = False,
    pinch: bool = False,
) -> list[Point]:
    """Build one plausible hand with the requested extended fingers."""
    coordinates = dict(FOLDED)
    for finger in extended or set():
        coordinates.update(EXTENDED[finger])
    if thumb:
        coordinates.update(THUMB_OPEN)
    if pinch:
        contact = (0.47, 0.48)
        coordinates[4] = contact
        coordinates[8] = contact
        coordinates[3] = (0.40, 0.58)
        coordinates[2] = (0.36, 0.70)
    return [Point(*coordinates[index]) for index in range(21)]


def jitter_hand(
    points: Sequence[Point],
    *,
    amplitude: float,
    rng: random.Random,
) -> list[Point]:
    """Add uniform noise in ``[-amplitude, amplitude]`` to every x/y coordinate."""
    return [
        Point(
            point.x + rng.uniform(-amplitude, amplitude),
            point.y + rng.uniform(-amplitude, amplitude),
            point.z,
        )
        for point in points
    ]
