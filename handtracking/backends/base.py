"""Inference backend protocol for hand landmark tracking."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..types import HandObservation


@runtime_checkable
class TrackerBackend(Protocol):
    """Inference implementation that detects hands in frames."""

    def detect(self, frame_bgr: Any, timestamp_ms: int) -> list[HandObservation]:
        """Detect hands in one BGR frame using a monotonic millisecond timestamp."""

    def close(self) -> None:
        """Release backend resources."""
