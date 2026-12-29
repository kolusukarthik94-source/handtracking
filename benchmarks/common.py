"""Shared helpers for HandTrack benchmark scripts."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import platform
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from handtracking.metrics import (
    LatencyStats,
    MemoryStats,
    format_bytes,
    run_benchmark,
)


def package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def environment_info() -> dict[str, Any]:
    """Collect machine and package versions relevant to a benchmark run."""
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "cpu_count": os.cpu_count(),
        "python": platform.python_version(),
        "packages": {
            "handtracking": package_version("handtracking"),
            "mediapipe": package_version("mediapipe"),
            "numpy": package_version("numpy"),
            "opencv-python": package_version("opencv-python"),
            "psutil": package_version("psutil"),
        },
    }


def add_common_arguments(
    parser: argparse.ArgumentParser,
    *,
    default_frames: int = 100,
    default_warmup: int = 10,
) -> None:
    parser.add_argument(
        "--frames",
        type=int,
        default=default_frames,
        help=f"measured iterations (default: {default_frames})",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=default_warmup,
        help=f"warm-up iterations before measuring (default: {default_warmup})",
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=None,
        metavar="PATH",
        help="also write the results as JSON to PATH",
    )


def validate_common_arguments(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.frames < 1:
        parser.error("--frames must be at least 1")
    if args.warmup < 0:
        parser.error("--warmup must not be negative")


MIN_CPU_WINDOW_SECONDS = 0.25


def measure_with_cpu(
    step: Callable[[], object],
    *,
    frames: int,
    warmup: int,
) -> tuple[LatencyStats, float | None]:
    """Time ``step`` and report average process CPU usage relative to wall time.

    The value can exceed 100% when native libraries use more than one thread. It is
    reported as ``None`` when the measured window is shorter than
    ``MIN_CPU_WINDOW_SECONDS`` because process CPU timers are too coarse to be
    meaningful for sub-100 ms microbenchmarks.
    """
    for _ in range(warmup):
        step()
    cpu_start = time.process_time()
    stats = run_benchmark(step, frames=frames, warmup=0)
    cpu_seconds = time.process_time() - cpu_start
    wall_seconds = stats.total_ms / 1000.0
    if wall_seconds < MIN_CPU_WINDOW_SECONDS:
        return stats, None
    return stats, cpu_seconds / wall_seconds * 100.0


def latency_dict(stats: LatencyStats) -> dict[str, float | int]:
    return {
        "samples": stats.samples,
        "total_ms": round(stats.total_ms, 3),
        "mean_ms": round(stats.mean_ms, 3),
        "min_ms": round(stats.min_ms, 3),
        "max_ms": round(stats.max_ms, 3),
        "p50_ms": round(stats.p50_ms, 3),
        "p95_ms": round(stats.p95_ms, 3),
        "fps": round(stats.fps, 2),
    }


def latency_with_cpu(
    stats: LatencyStats,
    cpu_percent: float | None,
) -> dict[str, float | int | None]:
    payload: dict[str, float | int | None] = dict(latency_dict(stats))
    payload["cpu_percent"] = round(cpu_percent, 1) if cpu_percent is not None else None
    return payload


def format_cpu(cpu_percent: float | None) -> str:
    return "n/a" if cpu_percent is None else f"{cpu_percent:.1f}%"


def memory_dict(stats: MemoryStats) -> dict[str, int | None]:
    return {
        "rss_bytes": stats.rss_bytes,
        "peak_rss_bytes": stats.peak_rss_bytes,
    }


def format_latency(stats: LatencyStats) -> str:
    return (
        f"frames={stats.samples} mean={stats.mean_ms:.2f} ms p50={stats.p50_ms:.2f} ms "
        f"p95={stats.p95_ms:.2f} ms min={stats.min_ms:.2f} ms max={stats.max_ms:.2f} ms "
        f"fps={stats.fps:.1f}"
    )


def format_memory(stats: MemoryStats) -> str:
    return f"rss={format_bytes(stats.rss_bytes)} peak={format_bytes(stats.peak_rss_bytes)}"


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
