# 🖐️ HandTrack

[![CI](https://github.com/kolusukarthik94-source/handtracking/actions/workflows/ci.yml/badge.svg)](https://github.com/kolusukarthik94-source/handtracking/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**Real-time hand tracking and gesture recognition for webcams, built with MediaPipe and OpenCV.**

HandTrack turns a standard webcam into a hands-free interaction surface. It detects up to two
hands, draws their 21-point skeletons, recognizes seven gestures, smooths predictions across
frames, and saves screenshots or video without leaving the preview window.

## 📖 Project story

This repository started as a small prototype that downloaded a hand model and stopped there.
The original model URL is no longer available, and a download alone is not an application.
HandTrack is the full rebuild: model management, camera capture, landmark inference, gesture
classification, temporal smoothing, a live HUD, keyboard controls, recording, tests, packaging,
and CI.

## ✨ Features

- Real-time tracking of up to two hands with the MediaPipe Hand Landmarker.
- 21 landmarks per hand, including relative depth, rendered as a colored skeleton.
- Seven rule-based gestures plus an `Unknown` state.
- Majority-vote smoothing that removes one-frame gesture flicker.
- Persistent hand IDs that stay stable across frames, brief occlusions, and detection
  reordering.
- Gesture lifecycle events (`started`, `held`, `changed`, `ended`) with timing for
  downstream integrations.
- Live HUD with FPS, hand count, active gestures, session time, and recording status.
- Screenshot capture with a single key.
- Annotated MP4 recording with start/stop control.
- Automatic, atomic model download on first run.
- Configurable camera, resolution, confidence thresholds, smoothing, and output directory.
- Graceful camera and model errors with actionable messages.
- Unit tests for geometry, gesture rules, smoothing, configuration, and model handling.

## 👋 Supported gestures

| Gesture | Shape |
| --- | --- |
| `Open palm` | All four fingers extended |
| `Fist` | All four fingers curled, thumb not raised |
| `Peace` | Index and middle extended, ring and pinky curled |
| `Pointing` | Index extended, other fingers curled |
| `Thumbs up` | Thumb extended and pointing upward, other fingers curled |
| `Pinch` | Thumb tip close to index tip |
| `OK` | Pinch with middle, ring, and pinky extended |
| `Unknown` | Any shape that does not match the rules |

The classifier is intentionally geometry-based rather than model-based: it is deterministic,
fast, easy to debug, and simple to extend with your own gestures.

## ⚙️ How it works

```mermaid
flowchart LR
    Camera[Webcam] --> Capture[OpenCV capture]
    Capture --> Mirror[Mirror / color conversion]
    Mirror --> Landmarker[MediaPipe Hand Landmarker]
    Landmarker --> Points[21 landmarks per hand]
    Points --> Geometry[Finger extension + pinch geometry]
    Geometry --> Gesture[Gesture rules]
    Gesture --> Smooth[Majority-vote smoother]
    Points --> Render[Skeleton renderer]
    Smooth --> Render
    Render --> HUD[HUD + labels]
    HUD --> Display[Preview]
    HUD --> CaptureOut[Screenshot / MP4]
```

1. OpenCV reads a frame from the camera and, by default, mirrors it for a natural selfie view.
2. MediaPipe returns 21 normalized landmarks for each detected hand.
3. Hand geometry is derived from wrist-relative distances and thumb-to-pinky measurements.
4. The gesture rules classify each hand, and a short majority vote stabilizes the result.
5. OpenCV draws the skeleton, the gesture label, and the HUD, then displays the frame.
6. Screenshots and recordings are written to `captures/`.

## 🧰 Requirements

- Python 3.10 or newer.
- A webcam.
- A desktop environment with OpenCV window support.
- Internet access on the first run, or a manually supplied model bundle.

MediaPipe, OpenCV, and NumPy are installed from `requirements.txt`. The application runs on the
CPU and does not require a dedicated GPU.

## 📦 Installation

```bash
git clone https://github.com/kolusukarthik94-source/handtracking.git
cd handtracking

python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install the runtime dependencies:

```bash
pip install -r requirements.txt
```

For an editable install with the `handtracking` console command:

```bash
pip install -e .
```

## 🚀 Quick start

```bash
python -m handtracking
```

On the first run, HandTrack downloads the official Hand Landmarker bundle (about 8 MB) to
`models/hand_landmarker.task`. The download is verified against a pinned SHA-256 checksum,
cached locally, and ignored by Git. A cached bundle that fails verification is replaced
automatically. To download it ahead of time:

```bash
python -m handtracking --download-model
```

A preview window opens. Hold one or two hands in view. Press `Q` or `Esc` to quit.

## ⌨️ Command-line options

| Option | Default | Description |
| --- | --- | --- |
| `--camera INDEX` | `0` | Camera device index |
| `--width PX` | `1280` | Requested capture width |
| `--height PX` | `720` | Requested capture height |
| `--max-hands {1,2}` | `2` | Maximum hands to track |
| `--detection-confidence F` | `0.5` | Hand detection threshold |
| `--presence-confidence F` | `0.5` | Hand presence threshold |
| `--tracking-confidence F` | `0.5` | Landmark tracking threshold |
| `--smoothing-window N` | `5` | Frames used by the majority vote |
| `--model PATH` | `models/hand_landmarker.task` | Model bundle location |
| `--output-dir DIR` | `captures` | Screenshot and video directory |
| `--gestures PATH` | built-in rules | JSON file with custom gesture definitions |
| `--config PATH` | none | JSON configuration file; CLI options override file values |
| `--no-mirror` | off | Disable the selfie-view mirror |
| `--no-hud` | off | Hide the status panel |
| `--record` | off | Start recording immediately |
| `--download-model` | off | Download the model and exit |
| `--force-download` | off | Re-download even when a bundle exists |
| `--log-level LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, or `ERROR` |

Examples:

```bash
# Use a second camera at a lower resolution
python -m handtracking --camera 1 --width 960 --height 540

# Single-hand mode with a longer smoothing window
python -m handtracking --max-hands 1 --smoothing-window 9

# Record from the moment the window opens
python -m handtracking --record

# Use custom gesture rules from a JSON file
python -m handtracking --gestures examples/custom_gestures.json

# Load validated settings from a configuration file
python -m handtracking --config examples/config.json
```

## Configuration file

`--config path/to/config.json` loads validated settings from a versioned JSON file (see
`examples/config.json`):

```json
{
  "version": 1,
  "camera": {"index": 0, "width": 1280, "height": 720, "max_hands": 2},
  "tracking": {
    "detection_confidence": 0.5,
    "presence_confidence": 0.5,
    "tracking_confidence": 0.5
  },
  "gestures": {"smoothing_window": 5, "config_file": "custom_gestures.json"},
  "visualization": {"mirror": true, "show_hud": true},
  "recording": {"enabled": false, "output_directory": "captures"},
  "model": {"path": "models/hand_landmarker.task"},
  "logging": {"level": "INFO"}
}
```

- Precedence is explicit command-line options > configuration file > built-in defaults.
- `version` must be `1`; unknown sections or keys, wrong types, out-of-range values, and
  malformed JSON are rejected with the file path and field name in the error.
- Relative paths (`recording.output_directory`, `model.path`, `gestures.config_file`)
  resolve relative to the directory containing the configuration file.
- `logging.level` accepts `DEBUG`, `INFO`, `WARNING` or `ERROR` and is overridden by
  `--log-level`.
- `--no-mirror` and `--no-hud` override `visualization.mirror` and `visualization.show_hud`;
  there is no positive CLI flag to re-enable a feature disabled by the file.
- The same loader is available from Python:

```python
from handtracking.config import build_config

config = build_config("examples/config.json", overrides={"width": 960})
```

## 🎛️ Keyboard controls

| Key | Action |
| --- | --- |
| `Q` / `Esc` | Quit |
| `S` | Save a PNG screenshot |
| `R` | Start or stop MP4 recording |
| `M` | Toggle the mirror view |
| `H` | Toggle the keyboard reference |

## 📤 Output

Screenshots and recordings are written to `captures/` with timestamped names:

```text
captures/
  handtracking_20261203_143012_481.png
  handtracking_20261203_143105_920.mp4
```

Recording includes the skeleton, gesture labels, and HUD, so the saved video matches the
on-screen preview.

## 🗂️ Project structure

```text
handtracking/
  handtracking/
    __main__.py        python -m entry point
    app.py             camera loop, controls, recording orchestration
    backends/          inference backend protocol and MediaPipe implementation
    cli.py             argument parsing and error handling
    config.py          validated settings and JSON configuration loader
    gestures.py        configurable gesture engine, rules, and temporal smoothing
    identity.py        persistent hand ID association across frames
    landmarks.py       geometry and reusable hand feature extraction
    lifecycle.py       gesture lifecycle events (started/held/changed/ended)
    metrics.py         latency and memory measurement helpers
    model.py           atomic model download and validation
    pipeline.py        camera-independent gesture and smoothing pipeline
    recording.py       screenshot and video writers
    render.py          skeleton, labels, HUD, and help overlay
    session.py         session statistics
    tracker.py         backend-agnostic tracker with monotonic timestamps
    types.py           shared types and MediaPipe-result conversion
  benchmarks/          reproducible performance benchmark scripts
  docs/benchmarks.md   benchmark methodology and recorded baseline
  examples/            example application configuration and gesture definitions
  tests/               unit and integration tests
  .github/workflows/   CI matrix for Python 3.10-3.12
  pyproject.toml       packaging, dependencies, and tooling
  requirements.txt     runtime dependencies
```

## 🧠 Gesture engine details

The classifier uses normalized coordinates, so it does not depend on the camera resolution or
on where the hand appears in the frame.

- A finger counts as extended when its tip is farther from the wrist than its PIP joint.
- The thumb is measured against the pinky base, which sits on the palm.
- Pinch strength is the thumb-tip to index-tip distance divided by palm size.
- A thumbs-up also requires the thumb tip to sit above the wrist in image coordinates.
- A `GestureSmoother` keeps a short history per hand and returns the majority label only when
  it has enough votes.
- `extract_features(points)` returns a `HandFeatures` snapshot (finger states, palm size,
  pinch ratio, pinch and thumbs-up flags, extended finger names/count, hand center) while
  measuring palm size once; the gesture engine consumes it directly.

This design keeps the rules readable, testable without a camera, and easy to replace or extend.

### Custom gesture definitions

Pass `--gestures path/to/gestures.json` to replace the built-in rules with declarative
definitions (see `examples/custom_gestures.json`):

```json
{
  "version": 1,
  "pinch_threshold": 0.35,
  "unknown_label": "Unknown",
  "gestures": [
    {"name": "Pinch", "pinch": true},
    {
      "name": "Paper",
      "index": "extended",
      "middle": "extended",
      "ring": "extended",
      "pinky": "extended"
    },
    {
      "name": "Thumbs up",
      "thumb": "extended",
      "thumb_up": true,
      "index": "folded",
      "middle": "folded",
      "ring": "folded",
      "pinky": "folded"
    },
    {
      "name": "Rock",
      "index": "folded",
      "middle": "folded",
      "ring": "folded",
      "pinky": "folded"
    }
  ]
}
```

- Rules are evaluated in order; the first matching rule wins.
- Per-finger constraints `thumb`, `index`, `middle`, `ring`, `pinky` accept
  `"extended"`, `"folded"` or `"any"` (the default).
- `pinch` and `thumb_up` are optional boolean feature checks.
- Every rule needs a unique `name` plus at least one condition, and rule names must
  differ from `unknown_label`.
- `pinch_threshold` must be greater than 0 and at most 1; `version` must be `1`.
- Unmatched poses receive `unknown_label`; malformed JSON, unknown keys, and invalid
  values fail with a clear error.

The same engine is available from Python:

```python
from handtracking.gestures import GestureEngine

engine = GestureEngine.from_json("examples/custom_gestures.json")
prediction = engine.predict(landmarks)
print(prediction.label)
```

`GestureEngine()` (or `GestureEngine.default()`) uses the built-in seven gestures.
`classify_gesture()` keeps its original behavior and return type, and `GestureSmoother`
can smooth custom string labels with `GestureSmoother[str](window, unknown=engine.unknown_label)`.

### Processing pipeline

`handtracking.pipeline.ProcessingPipeline` separates gesture processing from camera and
window I/O. It consumes framework-neutral `HandObservation` values (from
`handtracking.types`), classifies each hand with the configured engine, smooths labels per
hand (falling back to per-index keys when handedness is unknown), drops smoothing history
for hands that leave the frame, and returns an immutable `FrameResult` of `TrackedHand`
entries. `reset()` clears smoothing history, for example when the mirror view toggles.

Each `TrackedHand` also carries a persistent `hand_id` assigned by
`handtracking.identity.HandIdentityTracker`. Hands are associated across frames by
landmark-center proximity with handedness as a tie-breaker, so IDs survive detection
reordering and brief disappearances while stale identities are dropped after a frame
budget. Pass `timestamp=` to `process()` so associations are time-stamped, and call
`reset()` to forget identities (IDs are never reused).

```python
from handtracking.pipeline import ProcessingPipeline
from handtracking.types import HandObservation

pipeline = ProcessingPipeline(engine, smoothing_window=5)
result = pipeline.process(
    [HandObservation(tuple(landmarks), "Right", 0.98)],
    timestamp=1.25,
)
print(result.hand_count, result.gestures, [hand.hand_id for hand in result.hands])
```

### Gesture lifecycle events

`handtracking.lifecycle.GestureLifecycleTracker` models gesture episodes over time.
Feed it each `FrameResult` with an elapsed timestamp and it emits:

- `started` — a recognized gesture appears on a hand.
- `held` — the same gesture persists, emitted at most every `hold_interval` seconds and
  carrying the episode `duration` and `held_frames`.
- `changed` — the hand switches directly to a different recognized gesture.
- `ended` — the gesture becomes unknown or the hand leaves the frame, with total episode
  `duration`.

```python
from handtracking.lifecycle import GestureLifecycleTracker

lifecycle = GestureLifecycleTracker(hold_interval=0.5)
for result, timestamp in frames:
    for event in lifecycle.process(result, timestamp):
        print(event.kind, event.hand, event.gesture, event.duration)
```

The camera loop logs these transitions (`Gesture started: ...`) and resets the tracker
when the mirror view toggles. HUD hand labels include the persistent hand ID, for
example `Right #0 | Fist 96%`.

### Inference backends

`HandTracker` delegates detection to any object implementing the `TrackerBackend`
protocol (`detect(frame_bgr, timestamp_ms) -> list[HandObservation]` and `close()`), and
keeps timestamps strictly increasing for video inference. By default it lazily creates
the bundled `handtracking.backends.mediapipe_backend.MediaPipeBackend`; pass `backend=`
for an existing instance or `backend_factory=` to customise construction. This keeps
tracker orchestration unit-testable without MediaPipe installed.

## ⚡ Performance tips

- Lower `--width` and `--height` on slower machines. `960x540` is a good balance.
- Set `--max-hands 1` when only one hand needs tracking.
- Keep the hand well lit and fully inside the frame.
- Close other applications that hold the camera open.
- Raise confidence thresholds if the detector is picking up false positives; lower them if it
  loses the hand too easily.

## 🛠️ Troubleshooting

### 📷 The camera does not open

Close other camera applications, check operating-system camera permissions, and try another
index with `--camera 1` or `--camera 2`.

### 🌐 The model download fails

Check the network connection and proxy settings, then retry. Downloads are attempted up to
three times with a timeout, and must match the pinned SHA-256 checksum. If a cached file is
corrupted, HandTrack replaces it automatically; pass `--force-download` to force a fresh
copy. You can also download the bundle manually from the URL in `handtracking/model.py` and
pass it with `--model PATH`; the file must match the same checksum.

### 🪟 No window appears

The application needs a desktop session with OpenCV GUI support. It is not designed for
headless servers or remote shells without display forwarding.

### 🐢 The preview is slow

Reduce the requested resolution, track one hand, or close background applications competing
for the camera or CPU.

### 🔁 The handedness label looks reversed

MediaPipe assumes a mirrored selfie view. HandTrack mirrors by default and adjusts labels when
the mirror is disabled. If you process frames elsewhere, apply the same convention.

## 🧪 Development

Install the development tools. `constraints.txt` pins the direct dependency and tool
versions tested in CI, while the library keeps permissive ranges for users:

```bash
pip install -c constraints.txt -r requirements-dev.txt
```

Run the checks:

```bash
python -m pytest -m "not integration"   # camera-free unit tests
python -m ruff check .                   # lint
python -m ruff format --check .          # formatting
python -m mypy                           # static type checking
```

Run the runtime integration tests (need the runtime dependencies and the verified model):

```bash
pip install -c constraints.txt -r requirements.txt
python -m handtracking --download-model
python -m pytest tests/integration -m integration
```

Optional local quality checks:

```bash
pip install -c constraints.txt pre-commit
pre-commit install
```

The unit test suite covers the camera-free core: landmark geometry, gesture classification,
temporal smoothing, configuration validation, CLI behaviour, model handling, and session
statistics. Integration tests exercise the MediaPipe tracker, rendering, screenshots, and
video recording. CI runs linting, type checking, unit tests with an 85% core coverage gate,
cross-platform unit tests (Windows and macOS), a runtime job, a package build check, and
security scans (pip-audit, Bandit, Gitleaks) plus a CycloneDX SBOM artifact (`sbom-cyclonedx`).

Performance benchmarks live in `benchmarks/` and are documented, with a recorded
baseline and methodology, in [docs/benchmarks.md](docs/benchmarks.md). Quick start:

```bash
python benchmarks/gesture_benchmark.py
python benchmarks/tracking_benchmark.py
python benchmarks/inference_benchmark.py --max-hands 2   # needs runtime deps + model
```

## 🗺️ Roadmap

- [ ] Custom gesture definitions loaded from a configuration file.
- [ ] Two-hand interaction events and gesture triggers.
- [ ] Screenshot gallery and recording metadata sidecar.
- [ ] Optional packaged desktop build.
- [ ] Browser demo using the MediaPipe web runtime.

## 🙏 Acknowledgments

- [MediaPipe](https://developers.google.com/mediapipe) for the Hand Landmarker model and runtime.
- [OpenCV](https://opencv.org/) for capture, drawing, and video output.
- The open-source computer-vision community for the landmark layout and gesture conventions.

## 🖥️ HandTrack Studio (GUI)

HandTrack Studio is an optional professional desktop application built with PySide6.
It shares the same core processing engine as the command-line application and adds:

- Real-time webcam preview with landmark overlays and gesture labels
- Sidebar navigation (Dashboard, Live Tracking, Gesture Laboratory, 3D Visualization,
  Analytics, Recordings, Settings, About)
- Camera selection, resolution, mirror, HUD, and skeleton toggles
- Screenshot and annotated MP4 recording controls
- Settings persistence and gesture laboratory for custom rules
- Background worker thread so the UI never blocks on inference
- Real-time analytics charts (FPS, latency, hand count)
- Landmark stabilization filters (EMA, One Euro) configurable from Settings
- Recordings gallery with file metadata and output directory access

Install the GUI extras and launch it:

```bash
pip install -e ".[gui]"
handtrack-studio
```

The GUI is optional: the core library and CLI work without PySide6 or any desktop
dependency.

### Landmark Stabilization

The processing pipeline supports optional landmark stabilization filters:

- **EMA (Exponential Moving Average)**: Lightweight smoothing with configurable alpha.
  Lower alpha = smoother but more latency.
- **One Euro Filter**: Adaptive filter that balances jitter reduction against
  responsiveness based on movement speed.

Configure these from the Settings page or via `AppConfig.landmark_filter` and
`AppConfig.ema_alpha` in Python.

## 📄 License

MIT. See [LICENSE](LICENSE).
