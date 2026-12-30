"""Backend-agnostic hand tracker returning framework-neutral observations."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .types import HandObservation

if TYPE_CHECKING:
    from .backends.base import TrackerBackend

BackendFactory = Callable[..., "TrackerBackend"]


def _create_mediapipe_backend(
    model_path: Path,
    *,
    max_hands: int,
    min_detection_confidence: float,
    min_presence_confidence: float,
    min_tracking_confidence: float,
) -> TrackerBackend:
    from .backends.mediapipe_backend import MediaPipeBackend

    return MediaPipeBackend(
        model_path,
        max_hands=max_hands,
        min_detection_confidence=min_detection_confidence,
        min_presence_confidence=min_presence_confidence,
        min_tracking_confidence=min_tracking_confidence,
    )


class HandTracker:
    """Coordinate a pluggable inference backend with monotonic timestamps."""

    def __init__(
        self,
        model_path: Path | str | None = None,
        *,
        backend: TrackerBackend | None = None,
        backend_factory: BackendFactory | None = None,
        max_hands: int = 2,
        min_detection_confidence: float = 0.5,
        min_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        if backend is not None and backend_factory is not None:
            raise ValueError("provide either backend or backend_factory, not both")
        if backend is None:
            if model_path is None:
                raise ValueError("model_path is required when no backend is provided")
            resolved_model_path = Path(model_path)
            if backend_factory is not None:
                backend = backend_factory(
                    resolved_model_path,
                    max_hands=max_hands,
                    min_detection_confidence=min_detection_confidence,
                    min_presence_confidence=min_presence_confidence,
                    min_tracking_confidence=min_tracking_confidence,
                )
            else:
                backend = _create_mediapipe_backend(
                    resolved_model_path,
                    max_hands=max_hands,
                    min_detection_confidence=min_detection_confidence,
                    min_presence_confidence=min_presence_confidence,
                    min_tracking_confidence=min_tracking_confidence,
                )
        self._backend = backend
        self._last_timestamp_ms = -1

    def process(
        self,
        frame_bgr: Any,
        timestamp_ms: int | None = None,
    ) -> list[HandObservation]:
        """Run inference on one BGR frame with a strictly increasing timestamp."""
        if timestamp_ms is None:
            timestamp_ms = int(time.monotonic() * 1000)
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms
        return self._backend.detect(frame_bgr, timestamp_ms)

    def close(self) -> None:
        """Release backend resources."""
        self._backend.close()

    def __enter__(self) -> HandTracker:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
