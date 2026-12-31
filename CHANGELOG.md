# Changelog

All notable changes to HandTrack are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- HandTrack Studio graphical desktop application (`handtracking.gui/`) built with PySide6
  (`handtrack-studio` entry point, optional `.[gui]` dependency group).
- Sidebar navigation with Dashboard, Live Tracking, Gesture Laboratory, 3D
  Visualization, Analytics, Recordings, Settings, and About pages.
- Background tracking worker (`TrackingWorker`) running camera capture and MediaPipe
  inference off the Qt GUI thread, with thread-safe signals for frames, results,
  recording, and screenshots.
- `StudioController` coordinating the worker, configuration, and application lifecycle.
- EMA (`ExponentialMovingAverage`) and One Euro (`OneEuroFilter`) landmark stabilization
  filters in `handtracking/filters.py`.
- GUI unit tests under `tests/gui/` using the offscreen Qt platform.
- `pytest-qt` added to development dependencies.
- Open-source community files: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`,
  `PRIVACY.md`, `SUPPORT.md`, `CHANGELOG.md`, `THIRD_PARTY_NOTICES.md`, `CITATION.cff`.
- GitHub issue templates and a pull request template.
- Model download metadata sidecar (`<model>.metadata.json`) recording source URL,
  version, SHA-256, size, and download time.
- CLI tests covering options, config construction, exit codes, logging, and error paths.
- Runtime integration tests for MediaPipe inference, rendering, screenshots, and video
  recording (`tests/integration/`, marker `integration`).
- CI jobs for lint/format/mypy, core coverage gate (85%), Windows/macOS unit tests,
  runtime integration tests, and package build verification.
- Security workflow running pip-audit, Bandit, and Gitleaks; Dependabot configuration;
  pre-commit hooks; mypy, pytest-cov, pip-audit, bandit, and pre-commit dev dependencies.
- `handtracking.metrics`: latency statistics, benchmark timing, memory sampling helpers.
- Benchmark scripts under `benchmarks/` (`inference_benchmark.py`,
  `gesture_benchmark.py`, `tracking_benchmark.py`) with JSON output, plus runtime CI
  smoke checks.
- `docs/benchmarks.md` with methodology and a recorded baseline (inference, render
  pipeline, synthetic gesture consistency, tracking throughput, startup time).
- Configurable gesture engine: declarative `GestureRule` definitions, validated
  `GestureEngine.from_dict`/`from_json` loading (JSON config `version: 1`),
  `GesturePrediction`, and clear `GestureConfigError` diagnostics. Built-in gestures
  are expressed with the same ordered rule model.
- `--gestures PATH` CLI option (and `AppConfig.gesture_config`) to run the application
  with custom gesture definitions; unknown rules fall back to a configurable
  `unknown_label`. `GestureSmoother` is now generic over label types and
  `HandVisual.gesture` accepts custom labels.
- `examples/custom_gestures.json` sample configuration and gesture-engine tests.
- Added inference backend abstraction: ``handtracking.backends.base.TrackerBackend``
  protocol, ``handtracking.backends.mediapipe_backend.MediaPipeBackend``, and a
  backend-agnostic ``HandTracker`` accepting ``backend=`` or ``backend_factory=`` while
  preserving monotonic timestamps, context-manager cleanup, and lazy default MediaPipe
  creation. Tracker orchestration is now unit-tested without MediaPipe installed.
- Added tracking, smoothing, and identity tests: duck-typed MediaPipe result
  conversion extracted to ``observations_from_result`` in ``handtracking.types``
  (missing handedness/category data, score handling, landmark conversion), smoother
  vote thresholds, flicker rejection, tie retention, reset semantics, handedness-based
  identity across detection-order changes, per-handedness history, and index-based
  identity for unknown handedness.
- Added gesture boundary and ambiguous-pose tests: strict pinch threshold boundary,
  custom threshold classification, pinch/OK priority over fist/open palm, thumbs-up
  requiring both an extended and raised thumb (otherwise Fist), thumb-independent
  Pointing/Peace/Open palm rules, non-gesture finger combinations falling back to
  Unknown, first-match priority for overlapping custom rules, explicit ``pinch=False``
  rules, and stable default rule ordering.
- Added landmark geometry edge-case tests: degenerate/collinear angles, zero 3D
  distances, clamped palm size for collapsed hands, strict 1.08/1.05 extension and
  thumbs-up thresholds, canonical finger-state keys, and feature extraction on
  degenerate input.
- Gesture event system (`handtracking.events`): `GestureEvent` (`appear`, `change`,
  `disappear`) and `GestureEventGenerator` turn successive `FrameResult` values into
  discrete per-hand events for downstream integrations; shared `hand_key` helper in
  `handtracking.types` keys smoothing and events identically. Covered by
  `tests/test_events.py`, plus additional CLI tests for invalid `--log-level` and
  negative camera indices.
- Extracted a camera-independent processing pipeline (`handtracking.pipeline`):
  `ProcessingPipeline` turns `HandObservation` values into `FrameResult` /
  `TrackedHand` results, owning gesture classification, per-hand smoothing, stale-track
  cleanup, and `reset()`. `HandObservation` moved to `handtracking.types` (still
  re-exported from `handtracking.tracker`); `app.py` now only handles camera, rendering,
  recording, and keyboard I/O around the pipeline.
- Validated external application configuration: `handtracking.config.read_config_file`
  and `build_config` load versioned JSON files (`version: 1`) with strict section/key/type
  validation and relative paths resolved against the config file directory;
  `--config PATH` CLI option with precedence CLI options > config file > defaults.
  `AppConfig` now carries a validated `log_level`; `examples/config.json` added.
- Fixed a Windows-only race in the model download lock: acquiring the lock while another
  process deletes it can raise `PermissionError` ("access denied") instead of
  `FileExistsError`; both are now treated as contention, eliminating a flaky failure in
  `test_concurrent_download_waits_for_lock`.
- Reusable feature extraction in `handtracking.landmarks`: `HandFeatures`
  (finger states, palm size, pinch ratio, pinch/thumbs-up flags, extended finger
  names/count, hand center) built by `extract_features()` with a single palm-size
  measurement; the gesture engine now classifies from these features.
- Shared exception hierarchy (`handtracking.exceptions`): a `HandTrackError` base plus
  `ConfigFileError`, `GestureConfigError`, `ModelError`/`ModelIntegrityError`/
  `ModelLockTimeoutError`, `CameraError`, `ResolutionError`, `RecordingError`, and
  `DiskSpaceError`. The original modules re-export their legacy classes, preserving
  `ValueError`/`OSError` compatibility.
- Structured logging configuration (`handtracking.logging_config`): `setup_logging`,
  `set_log_level`, `resolve_level`, and a JSON `StructuredFormatter`; the CLI now uses
  it instead of `logging.basicConfig` while preserving pre-existing handlers
  (for example pytest's `caplog`).
- Shared type aliases `GestureLabel` and `Timestamp` in `handtracking.types`, used by
  the processing pipeline.
- Runtime error hardening: `handtracking.camera` (typed `CameraError` on open failure,
  transient frame-read retries, disconnect detection, delivered-resolution validation
  with `ResolutionError`), `handtracking.filesystem.ensure_free_space` plus
  `RecordingError`/`DiskSpaceError` guards in screenshots and recordings, an
  `AppConfig` upper bound on requested resolution, and a `cli.main` safety net that
  logs unexpected exceptions and returns exit code 1. Covered by
  `tests/test_camera.py`, `tests/test_filesystem.py`, and
  `tests/integration/test_runtime_hardening.py`.
- Persistent hand identity tracking (`handtracking.identity`): `HandIdentityTracker`
  assigns stable `hand_id` values across frames using landmark proximity with
  handedness as a tie-breaker, tolerates brief disappearances, drops stale identities
  after a configurable frame budget, and never reuses IDs after `reset()`.
- Gesture lifecycle events (`handtracking.lifecycle`): `GestureLifecycleTracker` models
  gesture episodes and emits `started`, periodic `held` events (at `hold_interval`
  seconds with elapsed `duration` and `held_frames`), `changed`, and `ended` events with
  total episode duration; `unknown_labels` configures which labels end an episode.
- Pipeline and runtime integration: `TrackedHand.hand_id`, an optional `timestamp` in
  `ProcessingPipeline.process(observations, timestamp=...)`, HUD labels showing the
  persistent hand ID, and camera-loop logging of gesture lifecycle transitions (state
  reset on mirror toggle). Covered by `tests/test_identity.py`,
  `tests/test_lifecycle.py`, and extended `tests/test_pipeline.py`.

### Security

- Added `constraints.txt` with tested direct runtime, test, lint, security, and build
  tool versions for reproducible local and CI environments; all workflows and install
  instructions use `-c constraints.txt` while the library keeps permissive ranges.
- Dependabot ignores major runtime dependency bumps (`mediapipe`, `numpy`,
  `opencv-python`) so lower bounds in `pyproject.toml` stay permissive while
  `constraints.txt` tracks the verified versions.
- Added a CycloneDX software bill of materials (SBOM) job to the security workflow; the
  generated `sbom.cdx.json` is uploaded as the `sbom-cyclonedx` workflow artifact.
- Model download URLs must use HTTPS.
- CI actions are pinned to commit SHAs with least-privilege permissions.
- Fixed invalid `project.authors` metadata so source and wheel builds succeed; CI now
  builds and checks the distribution artifacts.

### Fixed

- Linux CI runtime job installs headless EGL/GLES/GL/GLib system libraries needed by MediaPipe.

- The wheel now includes the `handtracking.backends` subpackage; previously
  `packages = ["handtracking"]` omitted it, so an installed distribution could not
  construct the default MediaPipe backend.

- Model downloads and cached bundles are verified against a pinned SHA-256 digest of
  the official Hand Landmarker bundle.
- Model downloads enforce minimum and maximum size limits, bounded retries with
  exponential backoff, per-attempt timeouts, a lock file against concurrent downloads,
  stale-lock recovery, and atomic replacement with temporary-file cleanup.
- Corrupted cached models are detected and replaced; a failed repair leaves the
  existing file untouched.

## [1.0.0] - 2026-12-03

### Added

- Real-time webcam hand tracking for up to two hands using the MediaPipe Hand Landmarker.
- 21-point skeleton rendering with handedness, confidence, and gesture labels.
- Rule-based classification of seven gestures plus `Unknown`: Open palm, Fist, Peace,
  Pointing, Thumbs up, Pinch, OK.
- Majority-vote temporal gesture smoothing.
- Live HUD with FPS, hand count, active gestures, session time, and recording status.
- Screenshot capture (`S`) and annotated MP4 recording (`R`, `--record`).
- Automatic atomic download of the Hand Landmarker model bundle.
- Command-line configuration for camera, resolution, confidences, smoothing, model path,
  and output directory.
- Unit tests for landmark geometry, gesture rules, smoothing, configuration, model
  handling, and session statistics.
- GitHub Actions CI on Python 3.10–3.12 (tests, Ruff lint, byte-compilation).
- MIT License.

[Unreleased]: https://github.com/kolusukarthik94-source/handtracking/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/kolusukarthik94-source/handtracking/releases/tag/v1.0.0
