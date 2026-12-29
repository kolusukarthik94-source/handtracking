from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from benchmarks import common, gesture_benchmark, inference_benchmark, synthetic, tracking_benchmark
from handtracking.gestures import Gesture, classify_gesture
from handtracking.metrics import summarize_latencies


def test_synthetic_poses_match_expected_gestures() -> None:
    for gesture, kwargs in gesture_benchmark.GESTURE_POSES.items():
        pose = synthetic.synthetic_hand(**kwargs)
        assert len(pose) == 21
        assert classify_gesture(pose) is gesture


def test_measure_with_cpu_skips_noisy_micro_windows() -> None:
    stats, cpu_percent = common.measure_with_cpu(lambda: None, frames=2, warmup=0)
    assert stats.samples == 2
    assert cpu_percent is None


def test_latency_with_cpu_and_format_cpu_handle_missing_value() -> None:
    stats = summarize_latencies([1.0, 2.0])
    payload = common.latency_with_cpu(stats, None)
    assert payload["cpu_percent"] is None
    assert payload["samples"] == 2
    assert common.format_cpu(None) == "n/a"
    assert common.format_cpu(42.0) == "42.0%"
    assert common.latency_with_cpu(stats, 42.25)["cpu_percent"] == 42.2


def test_jitter_hand_is_deterministic() -> None:
    base = synthetic.synthetic_hand({"index"})
    first = synthetic.jitter_hand(base, amplitude=0.01, rng=random.Random("seed"))
    second = synthetic.jitter_hand(base, amplitude=0.01, rng=random.Random("seed"))
    assert first == second
    assert first != base


def test_gesture_benchmark_writes_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "nested" / "gesture.json"
    code = gesture_benchmark.main(
        ["--frames", "50", "--warmup", "5", "--trials", "2", "--json", str(output)]
    )
    assert code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["benchmark"] == "gesture"
    per_gesture = payload["accuracy"]["per_gesture"]
    assert set(per_gesture) == {gesture.value for gesture in Gesture}
    expected_total = len(per_gesture) * 2 * len(gesture_benchmark.DEFAULT_JITTER_AMPLITUDES)
    assert payload["accuracy"]["overall"]["total"] == expected_total
    assert payload["latency"]["samples"] == 50
    assert set(payload["memory"]) == {"before", "after"}
    out = capsys.readouterr().out
    assert "accuracy" in out
    assert f"wrote {output}" in out


def test_gesture_benchmark_rejects_invalid_trials() -> None:
    with pytest.raises(SystemExit) as excinfo:
        gesture_benchmark.main(["--trials", "0"])
    assert excinfo.value.code == 2


def test_tracking_benchmark_writes_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "tracking.json"
    code = tracking_benchmark.main(["--frames", "40", "--warmup", "5", "--json", str(output)])
    assert code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["benchmark"] == "tracking"
    assert payload["hands"]["one_hand"]["samples"] == 40
    assert payload["hands"]["two_hands"]["samples"] == 40
    assert payload["hands"]["two_hand_cost_ratio"] is not None
    out = capsys.readouterr().out
    assert "one_hand" in out
    assert "two_hands" in out


def test_tracking_benchmark_rejects_invalid_window() -> None:
    with pytest.raises(SystemExit) as excinfo:
        tracking_benchmark.main(["--window", "0"])
    assert excinfo.value.code == 2


def test_inference_benchmark_rejects_invalid_size() -> None:
    with pytest.raises(SystemExit) as excinfo:
        inference_benchmark.main(["--width", "100"])
    assert excinfo.value.code == 2


def test_inference_benchmark_help_works_without_runtime(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as excinfo:
        inference_benchmark.main(["--help"])
    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    assert "--frames" in out
    assert "--max-hands" in out
