"""Shared framework-neutral data structures."""

from __future__ import annotations

from dataclasses import dataclass

from .landmarks import Point


@dataclass(frozen=True, slots=True)
class HandObservation:
    """One hand detected in a frame."""

    landmarks: tuple[Point, ...]
    handedness: str
    score: float
