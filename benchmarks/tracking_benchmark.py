"""Measure per-frame gesture tracking (classification + smoothing) throughput.

Uses deterministic synthetic hand poses in a tight Python loop, so it measures the
core tracking-state update cost for one and two hands independently of MediaPipe.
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

from benchmarks import common, synthetic  # noqa: E402
from handtracking.gestures import Gesture, GestureSmoother, classify_gesture  # noqa: E402
from handtracking.metrics import LatencyStats, memory_usage  # noqa: E402

POSE_CYCLE = (
    synthetic.synthetic_hand({"index", "middle", "ring", "pinky"}, thumb=True),
    synthetic.synthetic_hand(),
    synthetic.synthetic_hand({"index", "middle"}),
    synthetic.synthetic_hand({"index"}),
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common.add_common_arguments(parser, default_frames=2000, default_warmup=200)
    parser.add_argument(
        "--window",
        type=int,
        default=5,
        help="smoothing window passed to GestureSmoother (default: 5)",
    )
    return parser


def measure_hands(
    hand_count: int,
    *,
    frames: int,
    warmup: int,
    window: int,
) -> tuple[LatencyStats, float | None]:
    smoothers: list[GestureSmoother[Gesture]] = [GestureSmoother(window) for _ in range(hand_count)]
    state = itertools.count()

    def step() -> None:
        index = next(state)
        for hand_index in range(hand_count):
            pose = POSE_CYCLE[(index + hand_index) % len(POSE_CYCLE)]
            smoothers[hand_index].update(classify_gesture(pose))

    return common.measure_with_cpu(step, frames=frames, warmup=warmup)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    common.validate_common_arguments(parser, args)
    if args.window < 1:
        parser.error("--window must be at least 1")

    memory_before = memory_usage()
    one_hand, one_cpu = measure_hands(
        1,
        frames=args.frames,
        warmup=args.warmup,
        window=args.window,
    )
    two_hands, two_cpu = measure_hands(
        2,
        frames=args.frames,
        warmup=args.warmup,
        window=args.window,
    )
    memory_after = memory_usage()

    payload: dict[str, Any] = {
        "benchmark": "tracking",
        "environment": common.environment_info(),
        "parameters": {
            "frames": args.frames,
            "warmup": args.warmup,
            "window": args.window,
        },
        "hands": {
            "one_hand": common.latency_with_cpu(one_hand, one_cpu),
            "two_hands": common.latency_with_cpu(two_hands, two_cpu),
            "two_hand_cost_ratio": round(two_hands.mean_ms / one_hand.mean_ms, 2)
            if one_hand.mean_ms > 0.0
            else None,
        },
        "memory": {
            "before": common.memory_dict(memory_before),
            "after": common.memory_dict(memory_after),
        },
        "notes": (
            "Synthetic landmark frames in a tight Python loop; measures rule-based gesture "
            "classification and majority-vote smoothing cost, not MediaPipe inference."
        ),
    }

    print("HandTrack tracking benchmark")
    print(f"frames={args.frames} warmup={args.warmup} window={args.window}")
    print(f"one_hand:  {common.format_latency(one_hand)} cpu={common.format_cpu(one_cpu)}")
    print(f"two_hands: {common.format_latency(two_hands)} cpu={common.format_cpu(two_cpu)}")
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
