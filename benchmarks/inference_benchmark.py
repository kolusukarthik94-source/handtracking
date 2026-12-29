"""Measure MediaPipe inference and rendering cost on synthetic generated frames.

The frames are generated in memory and contain no hands, so the results describe
model and render overhead on this machine. Camera capture, display, and real hand
detection are intentionally excluded.
"""

from __future__ import annotations

import argparse
import itertools
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks import common  # noqa: E402
from handtracking.config import DEFAULT_MODEL_PATH  # noqa: E402
from handtracking.metrics import LatencyStats, memory_usage  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common.add_common_arguments(parser)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--max-hands", type=int, choices=(1, 2), default=2)
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="skip the render pipeline measurement",
    )
    return parser


def _synthetic_frame(width: int, height: int) -> Any:
    import cv2
    import numpy as np

    ramp = np.linspace(0, 255, width, dtype=np.uint8)
    base = np.tile(ramp, (height, 1))
    frame = np.dstack((base, base[:, ::-1], np.full_like(base, 90)))
    cv2.rectangle(
        frame,
        (width // 4, height // 4),
        (width // 2, height // 2),
        (40, 180, 220),
        -1,
    )
    cv2.circle(
        frame,
        (width * 3 // 4, height * 2 // 3),
        min(width, height) // 8,
        (180, 60, 160),
        -1,
    )
    return np.ascontiguousarray(frame)


def _render_landmarks(point_cls: Any) -> tuple[Any, ...]:
    return tuple(
        point_cls(
            0.5 + 0.12 * ((index % 5) - 2) / 2.0,
            0.35 + 0.06 * (index // 5),
            0.0,
        )
        for index in range(21)
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    common.validate_common_arguments(parser, args)
    if args.width < 320 or args.height < 240:
        parser.error("--width must be at least 320 and --height at least 240")

    from handtracking.gestures import Gesture
    from handtracking.landmarks import Point
    from handtracking.model import ensure_model, sha256_file
    from handtracking.render import HandVisual, draw_hand, draw_hud
    from handtracking.session import SessionStats
    from handtracking.tracker import HandTracker

    model_path = ensure_model(args.model)
    frame = _synthetic_frame(args.width, args.height)
    memory_before = memory_usage()
    environment = common.environment_info()

    with HandTracker(model_path, max_hands=args.max_hands) as tracker:
        counter = itertools.count()

        def inference_step() -> None:
            tracker.process(frame, timestamp_ms=next(counter) * 33)

        inference_stats, inference_cpu = common.measure_with_cpu(
            inference_step,
            frames=args.frames,
            warmup=args.warmup,
        )

    pipeline_stats: LatencyStats | None = None
    pipeline_cpu: float | None = None
    if not args.skip_render:
        landmarks = _render_landmarks(Point)
        session_stats = SessionStats()
        with HandTracker(model_path, max_hands=args.max_hands) as tracker:
            counter = itertools.count()

            def pipeline_step() -> None:
                observations = tracker.process(frame, timestamp_ms=next(counter) * 33)
                canvas = frame.copy()
                draw_hand(
                    canvas,
                    HandVisual(landmarks, "Right", 0.9, Gesture.OPEN_PALM),
                )
                draw_hud(
                    canvas,
                    fps=0.0,
                    hand_count=max(len(observations), 1),
                    gestures=[Gesture.OPEN_PALM.value],
                    stats=session_stats,
                    recording=False,
                )

            pipeline_stats, pipeline_cpu = common.measure_with_cpu(
                pipeline_step,
                frames=args.frames,
                warmup=args.warmup,
            )

    memory_after = memory_usage()

    payload: dict[str, Any] = {
        "benchmark": "inference",
        "environment": environment,
        "parameters": {
            "model": str(model_path),
            "model_sha256": sha256_file(model_path),
            "width": args.width,
            "height": args.height,
            "max_hands": args.max_hands,
            "frames": args.frames,
            "warmup": args.warmup,
            "render": not args.skip_render,
        },
        "inference": common.latency_with_cpu(inference_stats, inference_cpu),
        "pipeline": (
            common.latency_with_cpu(pipeline_stats, pipeline_cpu)
            if pipeline_stats is not None
            else None
        ),
        "memory": {
            "before": common.memory_dict(memory_before),
            "after": common.memory_dict(memory_after),
        },
        "notes": (
            "Synthetic generated frames without hands; measures model inference and render "
            "overhead only. Excludes camera capture, display, and real hand detection."
        ),
    }

    print("HandTrack inference benchmark")
    print(
        f"model: {model_path} (max_hands={args.max_hands}, {args.width}x{args.height}, "
        f"frames={args.frames}, warmup={args.warmup})"
    )
    print(
        f"inference: {common.format_latency(inference_stats)} "
        f"cpu={common.format_cpu(inference_cpu)}"
    )
    if pipeline_stats is not None:
        print(
            f"pipeline:  {common.format_latency(pipeline_stats)} "
            f"cpu={common.format_cpu(pipeline_cpu)}"
        )
    print(
        f"memory: before={common.format_memory(memory_before)} "
        f"after={common.format_memory(memory_after)}"
    )

    if args.json is not None:
        common.write_json(args.json, payload)
        print(f"wrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
