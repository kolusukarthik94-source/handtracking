from __future__ import annotations

import math
import sys
import types
from types import SimpleNamespace

import pytest

from handtracking.metrics import (
    BenchmarkTimer,
    LatencyStats,
    MemoryStats,
    format_bytes,
    memory_usage,
    percentile,
    run_benchmark,
    summarize_latencies,
)


class FakeClock:
    def __init__(self, step: float = 0.1) -> None:
        self.value = 0.0
        self.step = step

    def __call__(self) -> float:
        self.value += self.step
        return self.value


def test_percentile_uses_nearest_rank() -> None:
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert percentile(values, 0.0) == 10.0
    assert percentile(values, 0.5) == 30.0
    assert percentile(values, 0.95) == 50.0
    assert percentile(values, 1.0) == 50.0
    assert percentile([7.5], 0.5) == 7.5
    assert percentile([5.0, 1.0, 3.0], 0.5) == 3.0


@pytest.mark.parametrize("fraction", [-0.1, 1.1, math.nan])
def test_percentile_rejects_invalid_fraction(fraction: float) -> None:
    with pytest.raises(ValueError, match="fraction"):
        percentile([1.0], fraction)


def test_percentile_rejects_empty_values() -> None:
    with pytest.raises(ValueError, match="empty"):
        percentile([], 0.5)


def test_summarize_latencies_computes_statistics() -> None:
    stats = summarize_latencies([10.0, 20.0, 30.0, 40.0, 50.0])
    assert isinstance(stats, LatencyStats)
    assert stats.samples == 5
    assert stats.total_ms == pytest.approx(150.0)
    assert stats.mean_ms == pytest.approx(30.0)
    assert stats.min_ms == 10.0
    assert stats.max_ms == 50.0
    assert stats.p50_ms == 30.0
    assert stats.p95_ms == 50.0
    assert stats.fps == pytest.approx(1000.0 * 5 / 150.0)


def test_summarize_latencies_zero_total_has_zero_fps() -> None:
    stats = summarize_latencies([0.0, 0.0])
    assert stats.fps == 0.0
    assert stats.mean_ms == 0.0


def test_summarize_latencies_accepts_iterators() -> None:
    stats = summarize_latencies(iter([1.0, 2.0]))
    assert stats.samples == 2


@pytest.mark.parametrize("samples", [[], [-1.0], [math.nan], [math.inf]])
def test_summarize_latencies_rejects_invalid_samples(samples: list[float]) -> None:
    with pytest.raises(ValueError):
        summarize_latencies(samples)


def test_benchmark_timer_records_samples_with_fake_clock() -> None:
    clock = FakeClock(step=0.05)
    timer = BenchmarkTimer(clock)
    with timer.sample():
        pass
    with timer.sample():
        pass
    assert timer.samples == pytest.approx((50.0, 50.0))
    stats = timer.stats()
    assert stats.samples == 2
    assert stats.mean_ms == pytest.approx(50.0)
    timer.reset()
    assert timer.samples == ()
    with pytest.raises(ValueError):
        timer.stats()


@pytest.mark.parametrize("value", [-1.0, math.nan, math.inf])
def test_benchmark_timer_rejects_invalid_values(value: float) -> None:
    timer = BenchmarkTimer()
    with pytest.raises(ValueError):
        timer.record_ms(value)


def test_benchmark_timer_records_sample_when_block_raises() -> None:
    clock = FakeClock(step=0.01)
    timer = BenchmarkTimer(clock)
    with pytest.raises(RuntimeError), timer.sample():
        raise RuntimeError("boom")
    assert len(timer.samples) == 1


def test_run_benchmark_runs_warmup_and_measured_frames() -> None:
    calls = 0

    def step() -> None:
        nonlocal calls
        calls += 1

    clock = FakeClock(step=0.01)
    stats = run_benchmark(step, frames=4, warmup=2, clock=clock)
    assert calls == 6
    assert stats.samples == 4
    assert stats.mean_ms == pytest.approx(10.0)


@pytest.mark.parametrize(("frames", "warmup"), [(0, 0), (1, -1)])
def test_run_benchmark_validates_arguments(frames: int, warmup: int) -> None:
    with pytest.raises(ValueError):
        run_benchmark(lambda: None, frames=frames, warmup=warmup)
    with pytest.raises(ValueError):
        run_benchmark(lambda: None, frames=frames, warmup=warmup)


def test_memory_usage_without_psutil(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "psutil", None)
    monkeypatch.setattr("handtracking.metrics._posix_peak_rss_bytes", lambda: 4096)
    stats = memory_usage()
    assert stats == MemoryStats(rss_bytes=None, peak_rss_bytes=4096)


def test_memory_usage_with_fake_psutil(monkeypatch: pytest.MonkeyPatch) -> None:
    info = SimpleNamespace(rss=2048, peak_wset=8192)
    fake = types.ModuleType("psutil")
    fake.Process = lambda: SimpleNamespace(memory_info=lambda: info)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "psutil", fake)
    stats = memory_usage()
    assert stats == MemoryStats(rss_bytes=2048, peak_rss_bytes=8192)


def test_memory_usage_falls_back_to_posix_peak(monkeypatch: pytest.MonkeyPatch) -> None:
    info = SimpleNamespace(rss=2048)
    fake = types.ModuleType("psutil")
    fake.Process = lambda: SimpleNamespace(memory_info=lambda: info)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "psutil", fake)
    monkeypatch.setattr("handtracking.metrics._posix_peak_rss_bytes", lambda: 16384)
    stats = memory_usage()
    assert stats == MemoryStats(rss_bytes=2048, peak_rss_bytes=16384)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "n/a"),
        (0, "0 B"),
        (512, "512 B"),
        (1024, "1.0 KiB"),
        (1536, "1.5 KiB"),
        (5 * 1024 * 1024, "5.0 MiB"),
        (3 * 1024**3, "3.0 GiB"),
        (2048 * 1024**3, "2048.0 GiB"),
    ],
)
def test_format_bytes(value: int | None, expected: str) -> None:
    assert format_bytes(value) == expected
