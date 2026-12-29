# HandTrack Benchmarks

HandTrack ships three reproducible benchmark scripts under `benchmarks/` that measure
the CPU-side cost of the core pipeline without needing a camera or display:

| Script                                  | What it measures                                                                 | Runtime dependencies |
| --------------------------------------- | -------------------------------------------------------------------------------- | -------------------- |
| `benchmarks/inference_benchmark.py`     | MediaPipe landmarker inference and inference + OpenCV rendering cost per frame    | Yes (MediaPipe, OpenCV, NumPy, model) |
| `benchmarks/gesture_benchmark.py`       | Rule-engine classification consistency on jittered synthetic poses and throughput | No                   |
| `benchmarks/tracking_benchmark.py`      | Per-frame classification + majority-vote smoothing cost for one and two hands     | No                   |

Do not treat these numbers as promises across machines. They are a recorded baseline
for the hardware and software listed below, produced by the scripts in this repository.

## Running the benchmarks

From a checkout with the runtime dependencies installed and the verified model
downloaded:

```bash
pip install -r requirements.txt
python -m handtracking --download-model

python benchmarks/inference_benchmark.py --max-hands 2 --json benchmark-results/inference_2.json
python benchmarks/inference_benchmark.py --max-hands 1 --json benchmark-results/inference_1.json
python benchmarks/gesture_benchmark.py --json benchmark-results/gesture.json
python benchmarks/tracking_benchmark.py --json benchmark-results/tracking.json
```

Each script accepts `--frames`, `--warmup` and `--json PATH`; run with `--help` for the
full option list. `benchmark-results/` is gitignored. `psutil` (included in
`requirements-dev.txt`) is optional and only improves memory reporting
(`pip install psutil`).

## Methodology

- **Inference benchmark**: generates synthetic 1280x720 BGR frames in memory (a
  gradient with two drawn shapes, no hands) and feeds them to `HandTracker.process()`
  in MediaPipe `VIDEO` mode with strictly increasing timestamps. Because the frames
  contain no hands, the result measures the detector/model overhead floor, not the cost
  of tracking real hands. The "pipeline" measurement adds one synthetic 21-landmark
  hand drawn with `draw_hand()` plus `draw_hud()` on a frame copy. Camera capture and
  window display are excluded.
- **Gesture benchmark**: builds synthetic 21-point hands for each gesture class and
  applies deterministic uniform jitter (`0.0`, `0.005`, `0.01` in normalized
  coordinates, 20 trials each). Accuracy is a **rule-engine consistency check against
  synthetic poses**, not real-world gesture accuracy.
- **Tracking benchmark**: runs classification plus `GestureSmoother.update()` over a
  four-pose cycle for one and two hands in a tight Python loop.
- **CPU percent** is process CPU time divided by wall time over the measured window
  (warm-up excluded). It can exceed 100% because MediaPipe uses native worker threads.
  Values are reported only for windows of at least 250 ms; shorter microbenchmarks
  print `n/a` because the OS process-CPU timer is too coarse to be meaningful.
- **Memory** is sampled with `psutil` (RSS) plus a platform peak-RSS fallback.

## Recorded baseline (2026-12-29)

Run from a source checkout on the machine below. Absolute numbers will differ on other
hardware.

| Component               | Value                                                          |
| ----------------------- | -------------------------------------------------------------- |
| CPU                     | 13th Gen Intel Core i5-13420H (8 cores, 12 logical processors) |
| RAM                     | 15.6 GiB                                                       |
| GPU                     | NVIDIA GeForce RTX 4050 Laptop GPU (not used; default CPU delegate) |
| OS                      | Windows 11 Home, build 26300 (Python reports `Windows-10-10.0.26300-SP0`) |
| Python                  | 3.10.0                                                         |
| MediaPipe               | 0.10.32                                                        |
| NumPy                   | 2.2.6                                                          |
| OpenCV (`opencv-python`) | 4.13.0.92                                                     |
| psutil                  | 7.2.2                                                          |
| Model                   | `hand_landmarker.task`, SHA-256 `fbc2a300...3607cde1`          |

### MediaPipe inference and render pipeline

1280x720 synthetic frames, `--frames 100 --warmup 10`, default confidences, two
consecutive full runs of the script (each setting in its own process).

| Setting                  | Metric        | Mean    | p50     | p95     | FPS  | CPU % |
| ------------------------ | ------------- | ------- | ------- | ------- | ---- | ----- |
| `--max-hands 2`          | inference     | 22.18 ms | 21.93 ms | 23.91 ms | 45.1 | 167.0 |
| `--max-hands 2`          | + render      | 29.22 ms | 28.46 ms | 33.16 ms | 34.2 | 132.1 |
| `--max-hands 1`          | inference     | 22.12 ms | 21.95 ms | 24.01 ms | 45.2 | 162.5 |
| `--max-hands 1`          | + render      | 29.63 ms | 29.20 ms | 33.49 ms | 33.7 | 148.7 |

- Process RSS was 78.4 MiB before tracker creation, 90.1-90.4 MiB after the runs, and
  peak RSS reached ~157 MiB.
- With no hands in the frame, `--max-hands 1` and `--max-hands 2` perform within run-to-run
  noise of each other; this baseline does not measure the extra cost of actually
  tracking a second hand.

### Gesture rules (synthetic consistency and throughput)

`--trials 20` (480 synthetic samples), `--frames 5000 --warmup 500`:

- Overall agreement with intended labels: **99.79% (479/480)** — one `Fist` sample
  under `0.01` jitter was classified differently; all other classes scored 60/60.
- Classification throughput: mean **0.008 ms** (p50 0.007 ms, p95 0.014 ms),
  ~126,000 classifications/s.

### Tracking state update (classification + smoothing)

`--frames 2000 --warmup 200 --window 5`:

| Hands | Mean    | p50     | p95     | FPS     |
| ----- | ------- | ------- | ------- | ------- |
| 1     | 0.013 ms | 0.012 ms | 0.016 ms | 76,549 |
| 2     | 0.025 ms | 0.022 ms | 0.040 ms | 39,664 |

Two-hand tracking cost was 1.93x the one-hand cost in this run. These microsecond
figures are far below MediaPipe inference cost (tens of milliseconds per frame).

### Startup time

Measured with `subprocess` timing from an external Python driver (10 runs each, first
run reported separately from the median of the remaining 9 runs):

| Command                              | First run | Warm median | Warm range          |
| ------------------------------------ | --------- | ----------- | ------------------- |
| `python -m handtracking --version`   | 308.8 ms  | 305.6 ms    | 299.1-332.7 ms      |
| `python -c "import handtracking.tracker"` | 2113.8 ms | 1796.2 ms | 1777.6-1835.7 ms   |

The `--version` path imports only the CLI and stdlib; importing the tracker loads
MediaPipe, OpenCV, and NumPy, which dominates startup. Full application startup also
opens the camera and a window, which is not covered here.

## Metrics not yet baselined

These Phase 0 metrics require a camera and real hands, and are not claimed by the
numbers above:

- End-to-end camera-to-rendered-output latency.
- Real-world gesture accuracy and gesture response time on live video.
- Landmark variation across stationary real-hand frames.
- Two-hand vs single-hand performance with real hands detected.

Add measurements for these (with the same hardware/version details) once they are
collected with a webcam; do not estimate them.

## Interpreting results

- Compare runs on the same machine and software versions; CPU frequency scaling,
  background load, and power settings matter.
- Keep `--frames` and `--warmup` consistent when comparing before/after a change, and
  prefer medians/p95 over single runs.
- MediaPipe logs a harmless warning about a single-signature model when verbose
  stderr logging is enabled; it does not affect the measurements.
