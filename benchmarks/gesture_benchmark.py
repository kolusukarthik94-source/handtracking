"""Check gesture rule consistency and classification throughput on synthetic poses.

Poses are generated from the benchmark's own hand model with deterministic jitter,
so accuracy here is a rule-engine sanity check, not real-world gesture accuracy.
"""

from __future__ import annotations

import argparse
import itertools
import random
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks import common, synthetic  # noqa: E402
from handtracking.gestures import Gesture, classify_gesture  # noqa: E402
from handtracking.metrics import memory_usage  # noqa: E402

GESTURE_POSES: dict[Gesture, dict[str, Any]] = {
    Gesture.FIST: {},
    Gesture.OPEN_PALM: {"extended": {"index", "middle", "ring", "pinky"}, "thumb": True},
    Gesture.PEACE: {"extended": {"index", "middle"}},
    Gesture.POINTING: {"extended": {"index"}},
    Gesture.THUMBS_UP: {"thumb": True},
    Gesture.PINCH: {"pinch": True},
    Gesture.OK: {"extended": {"middle", "ring", "pinky"}, "pinch": True},
    Gesture.UNKNOWN: {"extended": {"ring"}},
}

DEFAULT_JITTER_AMPLITUDES = (0.0, 0.005, 0.01)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common.add_common_arguments(parser, default_frames=5000, default_warmup=500)
    parser.add_argument(
        "--trials",
        type=int,
        default=20,
        help="jittered samples per gesture and amplitude (default: 20)",
    )
    return parser


def build_corpus(trials: int) -> tuple[dict[Gesture, list[Any]], dict[Gesture, list[bool]]]:
    poses: dict[Gesture, list[Any]] = {}
    correct: dict[Gesture, list[bool]] = {}
    for gesture, kwargs in GESTURE_POSES.items():
        base = synthetic.synthetic_hand(**kwargs)
        gesture_poses: list[Any] = []
        gesture_correct: list[bool] = []
        for amplitude_index, amplitude in enumerate(DEFAULT_JITTER_AMPLITUDES):
            for trial in range(trials):
                rng = random.Random(f"{gesture.value}:{amplitude_index}:{trial}")
                pose = synthetic.jitter_hand(base, amplitude=amplitude, rng=rng)
                gesture_poses.append(pose)
                gesture_correct.append(classify_gesture(pose) is gesture)
        poses[gesture] = gesture_poses
        correct[gesture] = gesture_correct
    return poses, correct


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    common.validate_common_arguments(parser, args)
    if args.trials < 1:
        parser.error("--trials must be at least 1")

    memory_before = memory_usage()
    poses, correct = build_corpus(args.trials)

    per_gesture: dict[str, dict[str, float | int]] = {}
    total_correct = 0
    total_samples = 0
    for gesture, results in correct.items():
        gesture_correct = sum(results)
        gesture_total = len(results)
        total_correct += gesture_correct
        total_samples += gesture_total
        per_gesture[gesture.value] = {
            "correct": gesture_correct,
            "total": gesture_total,
            "accuracy_percent": round(100.0 * gesture_correct / gesture_total, 2)
            if gesture_total
            else 0.0,
        }

    flat_poses = [pose for gesture_poses in poses.values() for pose in gesture_poses]
    cursor = itertools.count()

    def step() -> None:
        classify_gesture(flat_poses[next(cursor) % len(flat_poses)])

    latency, cpu_percent = common.measure_with_cpu(
        step,
        frames=args.frames,
        warmup=args.warmup,
    )
    memory_after = memory_usage()

    payload: dict[str, Any] = {
        "benchmark": "gesture",
        "environment": common.environment_info(),
        "parameters": {
            "trials_per_gesture_amplitude": args.trials,
            "jitter_amplitudes": list(DEFAULT_JITTER_AMPLITUDES),
            "frames": args.frames,
            "warmup": args.warmup,
        },
        "accuracy": {
            "overall": {
                "correct": total_correct,
                "total": total_samples,
                "accuracy_percent": round(100.0 * total_correct / total_samples, 2)
                if total_samples
                else 0.0,
            },
            "per_gesture": per_gesture,
        },
        "latency": common.latency_with_cpu(latency, cpu_percent),
        "memory": {
            "before": common.memory_dict(memory_before),
            "after": common.memory_dict(memory_after),
        },
        "notes": (
            "Synthetic landmark poses with deterministic uniform jitter; rule-engine "
            "sanity check, not real-world gesture accuracy."
        ),
    }

    overall = payload["accuracy"]["overall"]
    print("HandTrack gesture benchmark (synthetic poses)")
    print(f"accuracy: {overall['accuracy_percent']:.2f}% ({overall['correct']}/{overall['total']})")
    for name, entry in per_gesture.items():
        print(
            f"  {name:<10} {entry['accuracy_percent']:6.2f}% ({entry['correct']}/{entry['total']})"
        )
    print(f"classification: {common.format_latency(latency)} cpu={common.format_cpu(cpu_percent)}")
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
