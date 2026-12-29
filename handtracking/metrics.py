"""Lightweight runtime performance measurement helpers.

These helpers deliberately depend only on the standard library (with optional
``psutil`` for cheap memory sampling) so benchmarks and tests can import them
without loading MediaPipe or OpenCV.
"""

from __future__ import annotations

import math
import sys
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LatencyStats:
    """Summary of per-iteration latencies measured in milliseconds."""

    samples: int
    total_ms: float
    mean_ms: float
    min_ms: float
    max_ms: float
    p50_ms: float
    p95_ms: float
    fps: float


@dataclass(frozen=True, slots=True)
class MemoryStats:
    """Process memory in bytes; fields are ``None`` when unavailable."""

    rss_bytes: int | None
    peak_rss_bytes: int | None


def _is_valid_sample(value: float) -> bool:
    return math.isfinite(value) and value >= 0.0


def percentile(values: Sequence[float], fraction: float) -> float:
    """Return the nearest-rank percentile for ``fraction`` between 0 and 1."""
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be between 0 and 1")
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(float(value) for value in values)
    if len(ordered) == 1:
        return ordered[0]
    rank = math.ceil(fraction * len(ordered))
    index = min(len(ordered) - 1, max(0, rank - 1))
    return ordered[index]


def summarize_latencies(samples_ms: Iterable[float]) -> LatencyStats:
    """Aggregate latency samples (milliseconds) into summary statistics."""
    values = [float(value) for value in samples_ms]
    if not values:
        raise ValueError("at least one latency sample is required")
    if any(not _is_valid_sample(value) for value in values):
        raise ValueError("latency samples must be finite and non-negative")
    total = sum(values)
    mean = total / len(values)
    fps = 1000.0 * len(values) / total if total > 0.0 else 0.0
    return LatencyStats(
        samples=len(values),
        total_ms=total,
        mean_ms=mean,
        min_ms=min(values),
        max_ms=max(values),
        p50_ms=percentile(values, 0.5),
        p95_ms=percentile(values, 0.95),
        fps=fps,
    )


class BenchmarkTimer:
    """Collect per-iteration elapsed times in milliseconds."""

    def __init__(self, clock: Callable[[], float] = time.perf_counter) -> None:
        self._clock = clock
        self._samples: list[float] = []

    def record_ms(self, elapsed_ms: float) -> None:
        """Store one elapsed time in milliseconds."""
        if not _is_valid_sample(elapsed_ms):
            raise ValueError("elapsed time must be finite and non-negative")
        self._samples.append(float(elapsed_ms))

    @contextmanager
    def sample(self) -> Iterator[None]:
        """Time the wrapped block and record it when the block exits."""
        start = self._clock()
        try:
            yield
        finally:
            self.record_ms((self._clock() - start) * 1000.0)

    @property
    def samples(self) -> tuple[float, ...]:
        return tuple(self._samples)

    def stats(self) -> LatencyStats:
        """Return aggregate statistics for the recorded samples."""
        return summarize_latencies(self._samples)

    def reset(self) -> None:
        """Drop all recorded samples."""
        self._samples.clear()


def run_benchmark(
    step: Callable[[], object],
    *,
    frames: int,
    warmup: int = 0,
    clock: Callable[[], float] = time.perf_counter,
) -> LatencyStats:
    """Run ``step`` ``warmup`` times unrecorded, then ``frames`` times recorded."""
    if frames < 1:
        raise ValueError("frames must be at least 1")
    if warmup < 0:
        raise ValueError("warmup must not be negative")
    for _ in range(warmup):
        step()
    timer = BenchmarkTimer(clock)
    for _ in range(frames):
        with timer.sample():
            step()
    return timer.stats()


def _posix_peak_rss_bytes() -> int | None:
    if sys.platform == "win32":
        return None
    try:
        import resource
    except ImportError:
        return None
    usage = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return usage if sys.platform == "darwin" else usage * 1024


def memory_usage() -> MemoryStats:
    """Sample current and peak resident memory when the platform exposes it."""
    rss: int | None = None
    peak: int | None = None
    try:
        import psutil
    except ImportError:
        psutil = None  # type: ignore[assignment]
    if psutil is not None:
        info = psutil.Process().memory_info()
        rss = int(info.rss)
        peak_wset = getattr(info, "peak_wset", None)
        if peak_wset:
            peak = int(peak_wset)
    if peak is None:
        peak = _posix_peak_rss_bytes()
    return MemoryStats(rss_bytes=rss, peak_rss_bytes=peak)


def format_bytes(value: int | None) -> str:
    """Format a byte count using binary units."""
    if value is None:
        return "n/a"
    size = float(value)
    if size < 1024.0:
        return f"{int(size)} B"
    for unit in ("KiB", "MiB", "GiB"):
        size /= 1024.0
        if size < 1024.0 or unit == "GiB":
            return f"{size:.1f} {unit}"
    return f"{size:.1f} GiB"
