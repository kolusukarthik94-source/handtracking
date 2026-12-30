from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from handtracking.backends import TrackerBackend
from handtracking.tracker import HandTracker
from handtracking.types import HandObservation


class FakeBackend:
    def __init__(self) -> None:
        self.detect_calls: list[tuple[Any, int]] = []
        self.close_calls = 0
        self.observations = [HandObservation((), "Right", 0.9)]

    def detect(self, frame_bgr: Any, timestamp_ms: int) -> list[HandObservation]:
        self.detect_calls.append((frame_bgr, timestamp_ms))
        return self.observations

    def close(self) -> None:
        self.close_calls += 1


def test_fake_backend_satisfies_protocol() -> None:
    assert isinstance(FakeBackend(), TrackerBackend)
    assert not isinstance(object(), TrackerBackend)


def test_tracker_delegates_to_injected_backend() -> None:
    backend = FakeBackend()
    tracker = HandTracker(backend=backend)
    frame = object()

    result = tracker.process(frame, timestamp_ms=10)

    assert result is backend.observations
    assert backend.detect_calls == [(frame, 10)]


def test_timestamps_are_strictly_monotonic() -> None:
    backend = FakeBackend()
    tracker = HandTracker(backend=backend)

    tracker.process("frame", timestamp_ms=10)
    tracker.process("frame", timestamp_ms=5)
    tracker.process("frame", timestamp_ms=11)
    tracker.process("frame", timestamp_ms=11)

    assert [timestamp for _, timestamp in backend.detect_calls] == [10, 11, 12, 13]


def test_default_timestamps_use_monotonic_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    backend = FakeBackend()
    tracker = HandTracker(backend=backend)
    times = iter([1.5, 2.25])
    monkeypatch.setattr("handtracking.tracker.time.monotonic", lambda: next(times))

    tracker.process("frame")
    tracker.process("frame")

    assert [timestamp for _, timestamp in backend.detect_calls] == [1500, 2250]


def test_default_timestamp_is_bumped_after_explicit_future_timestamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = FakeBackend()
    tracker = HandTracker(backend=backend)
    monkeypatch.setattr("handtracking.tracker.time.monotonic", lambda: 1.0)

    tracker.process("frame", timestamp_ms=5000)
    tracker.process("frame")

    assert [timestamp for _, timestamp in backend.detect_calls] == [5000, 5001]


def test_backend_factory_receives_model_path_and_options() -> None:
    backend = FakeBackend()
    calls: list[tuple[object, dict[str, object]]] = []

    def factory(model_path: object, **options: object) -> FakeBackend:
        calls.append((model_path, options))
        return backend

    tracker = HandTracker(
        "model.task",
        backend_factory=factory,
        max_hands=1,
        min_detection_confidence=0.7,
        min_presence_confidence=0.6,
        min_tracking_confidence=0.4,
    )

    assert calls == [
        (
            Path("model.task"),
            {
                "max_hands": 1,
                "min_detection_confidence": 0.7,
                "min_presence_confidence": 0.6,
                "min_tracking_confidence": 0.4,
            },
        )
    ]
    assert tracker.process("frame", timestamp_ms=1) is backend.observations


def test_invalid_backend_combinations_raise() -> None:
    with pytest.raises(ValueError, match="either backend or backend_factory"):
        HandTracker("model.task", backend=FakeBackend(), backend_factory=FakeBackend)
    with pytest.raises(ValueError, match="model_path is required"):
        HandTracker()


def test_tracker_context_manager_closes_backend() -> None:
    backend = FakeBackend()
    with HandTracker(backend=backend) as tracker:
        tracker.process("frame", timestamp_ms=1)
    assert backend.close_calls == 1


def test_tracker_closes_backend_on_exception() -> None:
    backend = FakeBackend()
    with pytest.raises(RuntimeError, match="boom"), HandTracker(backend=backend):
        raise RuntimeError("boom")
    assert backend.close_calls == 1
