# HandTrack Development Roadmap

> This document is the central development reference for HandTrack. It is a planning
> document: proposed architectures, features, targets, and schedules below are
> recommendations, not claims about existing capabilities.

- **Current version:** 1.0.0 (`pyproject.toml`)
- **License:** MIT
- **Primary objective:** Transform HandTrack from a standalone hand-tracking application
  into a reliable, extensible, well-documented and community-driven open-source computer
  vision framework.

Every proposed change should contribute to software reliability, usability,
maintainability, extensibility or community participation. Adding more features or more
files is not a goal by itself.

---

## 1. Project vision

### Current implementation (verified against the repository)

- Real-time webcam-based hand tracking.
- Detection of up to two hands.
- Visualization of 21 landmarks per hand, including relative depth.
- Seven rule-based gestures and an unknown state.
- Temporal gesture smoothing (majority vote).
- Screenshot and video recording.
- Automatic MediaPipe model downloading.
- Command-line configuration.
- Modular Python architecture (`app`, `cli`, `config`, `gestures`, `landmarks`, `model`,
  `recording`, `render`, `session`, `tracker`).
- Automated unit tests and GitHub Actions CI.
- MIT open-source licensing.

### Proposed long-term vision

HandTrack should evolve into a lightweight hand-interaction framework that enables
developers to build gesture-controlled applications without repeatedly implementing hand
detection, landmark processing and gesture classification.

---

## 2. Master development roadmap

| Phase | Development area                      | Priority   |
| ----- | ------------------------------------- | ---------- |
| 0     | Repository audit and baseline         | Critical   |
| 1     | Licensing and open-source foundation  | Critical   |
| 2     | Code architecture and refactoring     | High       |
| 3     | Security and reliability              | High       |
| 4     | Testing and quality assurance         | High       |
| 5     | Core feature development              | High       |
| 6     | Advanced AI and ML capabilities       | Medium     |
| 7     | Developer SDK and integrations        | Medium     |
| 8     | Packaging, documentation and releases | High       |
| 9     | Community development and maintenance | Continuous |

Each phase should have separate GitHub issues, acceptance criteria, tests and pull
requests. Avoid implementing everything in a single massive commit.

---

## Phase 0 — Repository audit and baseline

Establish a reliable baseline of the existing application before making changes.

### 0.1 Existing system audit

| Task                                   | Expected output              |
| -------------------------------------- | ---------------------------- |
| Review all Python source files         | Code review report           |
| Review commit history                  | Code provenance verification |
| Review existing dependencies           | Dependency inventory         |
| Review existing architecture           | Architecture documentation   |
| Execute existing unit tests            | Baseline test results        |
| Run the webcam application             | Runtime verification         |
| Test all seven gestures                | Functional verification      |
| Test screenshots and recordings        | Output verification          |
| Review GitHub Actions                  | CI verification              |
| Check known dependency vulnerabilities | Security report              |

### 0.2 Performance baseline

Record actual measurements before optimizing anything.

| Metric                | Measurement required                        |
| --------------------- | ------------------------------------------- |
| Average FPS           | Frames processed per second                 |
| Inference latency     | Time taken by MediaPipe                     |
| End-to-end latency    | Camera input to rendered output             |
| CPU utilization       | Average and peak utilization                |
| RAM consumption       | Average and peak memory                     |
| Gesture accuracy      | Correct predictions against labeled samples |
| Tracking stability    | Landmark variation across stationary frames |
| Gesture response time | Time required to recognize a gesture        |
| Two-hand performance  | Comparison against single-hand mode         |
| Startup time          | Cold and warm startup                       |

Do not publish estimated or fabricated benchmark results. Use actual measurements and
document the hardware, resolution, software versions and testing conditions.

---

## Phase 1 — Open-source foundation and licensing

### 1.1 Licensing changes

| Component            | Required action                              |
| -------------------- | -------------------------------------------- |
| Existing MIT License | Retain                                       |
| Copyright ownership  | Verify and preserve                          |
| MediaPipe license    | Document applicable Apache 2.0 terms         |
| OpenCV license       | Document applicable Apache 2.0 terms         |
| NumPy license        | Document BSD 3-Clause terms                  |
| Pretrained model     | Verify the specific bundle's licensing terms |
| External code        | Preserve required copyright notices          |
| Third-party assets   | Verify redistribution permissions            |

Add `THIRD_PARTY_NOTICES.md` to explain external software and model attribution. The MIT
License covers the code HandTrack owns; it does not relicense third-party components.

### 1.2 Community files

| File                     | Required contents                                                                  |
| ------------------------ | ---------------------------------------------------------------------------------- |
| `CONTRIBUTING.md`        | Development setup, coding standards, branch workflow, testing and PR instructions  |
| `CODE_OF_CONDUCT.md`     | Community behavior and reporting procedures                                        |
| `SECURITY.md`            | Supported versions and private vulnerability reporting                             |
| `SUPPORT.md`             | Where users can request help                                                       |
| `CHANGELOG.md`           | Features, fixes and breaking changes                                               |
| `THIRD_PARTY_NOTICES.md` | External library and model attribution                                             |
| `CITATION.cff`           | Software citation information                                                      |
| `GOVERNANCE.md`          | Maintainer roles and decision-making, when needed                                  |
| `ROADMAP.md`             | Public development objectives (this file)                                          |

### 1.3 GitHub templates

Create structured templates for bug reports, feature requests, performance problems,
documentation improvements and pull requests. The PR template must require contributors
to explain what changed, why it changed, how it was tested and whether it introduces
breaking changes.

### 1.4 Repository configuration

- Configure repository topics and enable Issues and Discussions.
- Set up labels (see Phase 9.1).
- Protect `main` from accidental force pushes.
- Require successful CI checks before merging once the workflow is stable.

Suggested description once framework APIs exist:

> An open-source Python framework for real-time hand tracking, gesture recognition and
> human-computer interaction, powered by MediaPipe and OpenCV.

Until then, keep describing HandTrack as an application.

---

## Phase 2 — Software architecture and code refactoring

Preserve working components instead of unnecessarily rewriting the codebase.

### 2.1 Architectural improvements

| Existing component | Proposed improvement                                              |
| ------------------ | ----------------------------------------------------------------- |
| `app.py`           | Separate application orchestration from input and output handling |
| `tracker.py`       | Add backend abstraction and persistent hand tracking              |
| `gestures.py`      | Introduce a configurable gesture engine                           |
| `landmarks.py`     | Add reusable geometry and feature extraction methods              |
| `render.py`        | Support customizable visualization themes                         |
| `recording.py`     | Improve timing and recording metadata                             |
| `model.py`         | Implement stronger model validation and cache management          |
| `config.py`        | Support validated external configuration files                    |
| `cli.py`           | Add subcommands and improved error reporting                      |
| `session.py`       | Add optional session metrics and performance statistics           |

### 2.2 New architectural components

| Module              | Responsibility                        |
| ------------------- | ------------------------------------- |
| `pipeline.py`       | Coordinate the processing pipeline    |
| `events.py`         | Gesture event generation and handling |
| `exceptions.py`     | Application-specific error types      |
| `types.py`          | Shared data structures and interfaces |
| `filters.py`        | Landmark noise reduction              |
| `identity.py`       | Persistent identity tracking          |
| `metrics.py`        | Runtime performance measurement       |
| `logging_config.py` | Configurable structured logging       |
| `backends/`         | Alternative inference implementations |
| `plugins/`          | Optional extension system             |

Introduce new modules only when they have an actual responsibility. Empty abstractions
and unnecessary design patterns make the project harder to maintain.

### 2.3 Coding standards

Use type annotations, meaningful names, focused classes, consistent formatting, useful
docstrings and deterministic tests. Prefer composition over complex inheritance.

Recommended tools: Ruff (lint/format), Pytest, Mypy, Coverage.py, Pre-commit.

---

## Phase 3 — Security, privacy and reliability

### 3.1 Model downloading

Validation in `handtracking/model.py` previously relied on minimum file size only; the
following improvements are now implemented (see [CHANGELOG.md](CHANGELOG.md)):

- SHA-256 checksum verification against a trusted, separately pinned expected digest.
- Download size validation and configurable limits.
- Bounded retry and timeout handling.
- Atomic file replacement and temporary-file cleanup.
- Concurrent download protection.
- Recovery from corrupted cached models.
- Offline operation with a verified local model.
- Model version and source metadata.

Do not simply compute a checksum from an arbitrary download and call it trusted.

### 3.2 Dependency security

| Improvement                  | Recommended implementation                     |
| ---------------------------- | ---------------------------------------------- |
| Vulnerability detection      | `pip-audit`                                    |
| Automated dependency updates | Dependabot                                     |
| Static security analysis     | Bandit                                         |
| Secret scanning              | Gitleaks                                       |
| GitHub Actions security      | Least-privilege permissions and pinned actions |
| Reproducible environments    | Development lock files or tested constraints   |
| Software inventory           | Optional SBOM using CycloneDX                  |

Avoid unnecessarily restrictive pins in the reusable library; use tested constraints or
lock files for reproducible application environments.

Implemented: pip-audit, Bandit, Gitleaks, and weekly Dependabot updates are configured
(major runtime bumps are ignored so library lower bounds stay permissive); GitHub Actions
are pinned with least-privilege permissions; `constraints.txt` pins tested direct
dependency versions for reproducible environments; and the security workflow generates and
uploads a CycloneDX SBOM artifact (see [CHANGELOG.md](CHANGELOG.md)).

### 3.3 Runtime reliability

Handle and test: unavailable camera, disconnected camera, unsupported resolutions,
corrupted video inputs, invalid model files, failed recordings, insufficient disk space and
unexpected termination.

Implemented: `handtracking.camera` opens cameras with a typed `CameraError` on
failure, retries transient frame-read failures and raises `CameraError` when a camera
stops delivering frames, and validates delivered resolution (`ResolutionError` on
unusable sizes, a warning on fallback sizes); `AppConfig` rejects absurd resolution
requests; `handtracking.filesystem.ensure_free_space` and `RecordingError`/`DiskSpaceError`
guard screenshots and recordings against full disks and writer failures; `cli.main`
logs unexpected exceptions and returns exit code 1 instead of crashing (see
[CHANGELOG.md](CHANGELOG.md)).

### 3.4 User privacy

Document these practices in `PRIVACY.md` and verify the implementation matches:

- Local processing by default.
- No hidden image or video uploads.
- No telemetry without explicit opt-in.
- Visible recording indicators.
- Clear output file locations.
- User-controlled data retention.
- No automatic collection of identifiable camera footage.

---

## Phase 4 — Testing and quality assurance

Keep the existing camera-independent tests intact. Expand coverage without replacing
useful tests.

### 4.1 Testing strategy

Testing pyramid: many fast unit tests, focused integration tests, fewer end-to-end tests.

### 4.2 Required test categories

| Category            | Coverage                                               |
| ------------------- | ------------------------------------------------------ |
| Landmark tests      | Distance, angle, normalization and invalid coordinates |
| Gesture tests       | All gestures, ambiguous poses and boundary cases       |
| Smoothing tests     | Stability, transitions and initialization              |
| Tracking tests      | Identity consistency and hand disappearance            |
| Model tests         | Invalid files, checksums and download failures         |
| Configuration tests | Invalid arguments and conflicting settings             |
| Event tests         | Gesture start, hold, change and end                    |
| Recording tests     | File creation, timing and resource cleanup             |
| CLI tests           | Commands, options and exit codes                       |
| Integration tests   | Runtime imports and model inference                    |
| Regression tests    | Previously reported bugs                               |
| Performance tests   | FPS, latency and memory usage                          |

### 4.3 CI/CD pipeline

CI currently tests Python 3.10–3.12 without installing full runtime dependencies. Evolve it
to separate fast unit tests from runtime integration tests:

1. Developer opens pull request
2. Formatting and linting
3. Static type checking
4. Unit and regression tests
5. Runtime dependency installation
6. Model inference smoke test
7. Dependency and security scanning
8. Package build verification
9. Maintainer review
10. Merge and release workflow

Test Windows, Linux and macOS wherever MediaPipe wheels are available. Webcam tests should
be manual and documented rather than assumed on hosted runners.

### 4.4 Quality acceptance criteria (targets, not current claims)

| Metric                                     | Target                               |
| ------------------------------------------ | ------------------------------------ |
| Automated regression tests                 | 100% passing                         |
| Core logic test coverage                   | At least 85%                         |
| Lint errors                                | Zero                                 |
| Known unmitigated critical vulnerabilities | Zero                                 |
| Runtime installation                       | Verified on supported configurations |
| Public API documentation                   | Complete for released interfaces     |
| Package build                              | Successful                           |
| Breaking changes                           | Explicitly documented                |

---

## Phase 5 — Core feature development

Complete foundational tracking and interaction capabilities before expanding into
advanced ML.

| Item | Capability                 | Priority | Difficulty |
| ---- | -------------------------- | -------- | ---------- |
| 5.1  | Persistent multi-hand tracking | High | Advanced |
| 5.2  | 3D landmark visualization  | Medium   | Intermediate |
| 5.3  | Configurable gesture engine | High    | Intermediate |
| 5.4  | Gesture-controlled mouse   | Medium   | Intermediate |
| 5.5  | Dynamic gesture recognition | Medium  | Advanced |
| 5.6  | Browser demonstration      | Medium   | Advanced |
| 5.7  | Landmark stabilization     | High     | Intermediate |
| 5.8  | Gesture event system       | High     | Intermediate |

### 5.1 Persistent multi-hand tracking

Assign stable identities across frames, handle temporary occlusion and prevent gesture
history from mixing between hands.

### 5.2 3D landmark visualization

Rotatable visualization, joint angles, finger movement and hand orientation. Distinguish
estimated relative depth from calibrated physical position.

### 5.3 Configurable gesture engine

Allow developers to define gesture rules through configuration files instead of modifying
core source code.

### 5.4 Gesture-controlled mouse

Cursor movement, click, drag and scroll through an optional interaction module with a
clear activation toggle.

### 5.5 Dynamic gesture recognition

Extend recognition beyond static poses to swipes, rotations, directional movement and
other time-dependent gestures.

### 5.6 Browser demonstration

Lightweight browser version using the MediaPipe web runtime.

### 5.7 Landmark stabilization

Investigate filtering methods rather than relying only on gesture majority voting:

| Algorithm                  | Purpose                                     |
| -------------------------- | ------------------------------------------- |
| Moving average             | Basic landmark smoothing                    |
| Exponential moving average | Lightweight real-time filtering             |
| One Euro Filter            | Adaptive balance between jitter and latency |
| Kalman Filter              | State estimation and movement prediction    |
| Savitzky–Golay Filter      | Experimental trajectory smoothing           |

Benchmark using stationary hands and controlled movements. Excessive smoothing reduces
jitter while adding undesirable interaction latency.

### 5.8 Gesture event system

Emit meaningful application events instead of repeating the same label every frame:
`GESTURE_STARTED`, `GESTURE_HELD`, `GESTURE_CHANGED`, `GESTURE_ENDED`, `HAND_DETECTED`
and `HAND_LOST`. This lets external developers build applications without managing every
webcam frame.

---

## Phase 6 — Advanced AI and machine learning

Develop an optional learned gesture classifier alongside the rule-based engine.

### 6.1 Proposed ML pipeline

1. Consent-based gesture data collection
2. 21-point hand landmark extraction
3. Landmark normalization
4. Geometric feature engineering
5. Participant-wise dataset splitting
6. Model training and hyperparameter tuning
7. Validation and independent evaluation
8. Model export and real-time integration

### 6.2 Dataset development

Create an optional data collection tool that records landmark coordinates and gesture
labels rather than storing identifiable video unnecessarily.

| Field                 | Description                             |
| --------------------- | --------------------------------------- |
| `sample_id`           | Unique sample identifier                |
| `participant_id`      | Pseudonymous participant identifier     |
| `session_id`          | Recording session                       |
| `gesture`             | Ground-truth class                      |
| `timestamp`           | Frame timestamp                         |
| `handedness`          | Left or right hand label                |
| `landmarks`           | 21 sets of X, Y and Z coordinates       |
| `sequence_id`         | Dynamic gesture sequence                |
| `tracking_confidence` | Available model confidence information  |
| `device_metadata`     | Non-identifying experimental conditions |

Collect diverse hand poses, orientations, backgrounds, lighting and participants. Obtain
consent and dataset redistribution permission before publishing collected data.

### 6.3 Candidate models

| Model                  | Application                       | Complexity |
| ---------------------- | --------------------------------- | ---------- |
| Logistic Regression    | Baseline static classifier        | Low        |
| K-Nearest Neighbors    | Landmark similarity               | Low        |
| Support Vector Machine | Static gesture classification     | Medium     |
| Random Forest          | Geometric feature classification  | Medium     |
| XGBoost                | Tabular landmark features         | Medium     |
| Multilayer Perceptron  | Nonlinear landmark classification | Medium     |
| 1D CNN                 | Temporal gesture sequences        | High       |
| LSTM / GRU             | Dynamic gesture recognition       | High       |
| Temporal Transformer   | Experimental sequence modeling    | Very high  |

Start with classical machine learning. Add deep learning only if experiments justify the
complexity.

### 6.4 Evaluation metrics

Compare the rule-based classifier against trained models using accuracy, balanced
accuracy, macro F1, per-class precision and recall, confusion matrices, inference latency,
memory consumption and robustness to unseen participants. Prevent participant/sequence
leakage between training and test sets.

### 6.5 Model deployment

Consider ONNX Runtime or TensorFlow Lite for the selected classifier. Preserve the
rule-based engine as a dependency-light option; developers choose the approach.

---

## Phase 7 — Developer SDK and application integrations

### 7.1 Python SDK (proposed future API, does not exist yet)

```python
from handtracking import HandTracker, GestureEngine

with HandTracker(max_hands=2) as tracker:
    engine = GestureEngine()

    for frame in tracker.frames():
        for hand in frame.hands:
            gesture = engine.predict(hand.landmarks)

            print(hand.id, gesture.label)
```

Expose hand observations, landmarks, timestamps, confidence information, gesture
predictions, event callbacks and configurable processing.

### 7.2 Plugin architecture

Optional extension system under `handtracking/plugins/` with a documented plugin
interface and lifecycle.

### 7.3 Possible integrations

| Integration              | Application                      |
| ------------------------ | -------------------------------- |
| Virtual mouse            | Touchless computer interaction   |
| Presentation controller  | Gesture-based slide navigation   |
| Media controller         | Volume and playback control      |
| Blender                  | Experimental 3D interaction      |
| ROS 2                    | Robotics applications            |
| MATLAB/Simulink          | Robotics and control experiments |
| Unity                    | Interactive 3D environments      |
| WebSocket API            | External real-time applications  |
| Accessibility tools      | Alternative computer input       |
| Educational applications | Interactive learning             |

Robotics integration starts in simulation, with explicit enable controls, bounded
commands and independent safety mechanisms before connecting to physical actuators.

### 7.4 Proposed configuration format

```yaml
camera:
  index: 0
  width: 1280
  height: 720
  max_hands: 2

tracking:
  backend: mediapipe
  detection_confidence: 0.5
  tracking_confidence: 0.5

gestures:
  engine: rule_based
  smoothing_window: 5

visualization:
  show_landmarks: true
  show_fps: true
  show_hud: true

recording:
  enabled: false
  output_directory: captures

privacy:
  telemetry: false
```

Support this format only after implementing schema validation and clear precedence rules
between CLI options and configuration files.

---

## Phase 8 — Documentation, packaging and distribution

### 8.1 Professional documentation

Restructure the README around what a new developer needs: introduction, genuine
screenshot/GIF, features, quick start, installation, usage, architecture, supported
gestures, configuration, verified benchmarks, troubleshooting, contributing, roadmap,
acknowledgments, license. Consider MkDocs Material if the public API grows significantly.

### 8.2 Package distribution

`pyproject.toml` already exists; improve it rather than starting again. Verify
installation, wheel/sdist builds, metadata, optional dependencies, entry points and
compatibility. Recommended commands:

```bash
python -m pip install build twine
python -m build
python -m twine check dist/*
```

After verification, consider TestPyPI and then PyPI. Check name availability before
publishing; do not assume `handtracking` is available.

### 8.3 Version management

Semantic versioning: `1.0.1` fixes, `1.1.0` backward-compatible features, `2.0.0` breaking
changes.

| Release  | Scope                                                   |
| -------- | ------------------------------------------------------- |
| `v1.0.0` | Verified existing application baseline                  |
| `v1.0.1` | Security and reliability fixes                          |
| `v1.1.0` | Configurable gestures and tracking improvements         |
| `v1.2.0` | Gesture events and optional interaction tools           |
| `v1.3.0` | Experimental ML classifiers                             |
| `v2.0.0` | Stable framework SDK, if breaking changes are necessary |

Adjust based on actual changes and existing Git tags.

---

## Phase 9 — Open-source community and maintenance

### 9.1 GitHub issue labels

| Label                | Purpose                                     |
| -------------------- | ------------------------------------------- |
| `bug`                | Confirmed software defects                  |
| `enhancement`        | Improvements to existing features           |
| `feature`            | Proposed new capabilities                   |
| `documentation`      | Documentation changes                       |
| `good first issue`   | Accessible beginner contributions           |
| `help wanted`        | Contributions encouraged                    |
| `testing`            | Quality assurance                           |
| `performance`        | Optimization                                |
| `security`           | Non-sensitive security-related improvements |
| `research`           | Experimental algorithms                     |
| `breaking change`    | API incompatibilities                       |
| `needs reproduction` | Unverified bug reports                      |

Actual vulnerabilities go through the private process in `SECURITY.md`.

### 9.2 Proposed contribution backlog

Verify each item against the current source before publishing. Do not create all issues
at once; begin with a small, maintainable verified backlog.

| Issue                                        | Area              | Difficulty   |
| -------------------------------------------- | ----------------- | ------------ |
| Add contributor documentation                | Documentation     | Beginner     |
| Add third-party license notices              | Licensing         | Beginner     |
| Add GitHub issue and PR templates            | Community         | Beginner     |
| Document application privacy behavior        | Privacy           | Beginner     |
| Add landmark geometry edge-case tests        | Testing           | Beginner     |
| Add gesture classification boundary tests    | Testing           | Beginner     |
| Add runtime dependency smoke tests           | CI/CD             | Intermediate |
| Verify downloaded model integrity            | Security          | Intermediate |
| Improve corrupted model recovery             | Reliability       | Intermediate |
| Handle unexpected camera disconnection       | Reliability       | Intermediate |
| Investigate video recording timing           | Bug investigation | Intermediate |
| Add runtime performance benchmarks           | Performance       | Intermediate |
| Implement landmark smoothing filters         | Enhancement       | Intermediate |
| Add configurable gesture rules               | Feature           | Intermediate |
| Implement gesture lifecycle events           | Feature           | Intermediate |
| Add persistent multi-hand identities         | Tracking          | Advanced     |
| Develop gesture dataset collection tool      | Machine learning  | Intermediate |
| Benchmark classical ML gesture classifiers   | Research          | Advanced     |
| Develop dynamic gesture recognition          | Machine learning  | Advanced     |
| Develop public Python SDK                    | Architecture      | Advanced     |
| Create optional virtual mouse plugin         | Integration       | Intermediate |
| Add interactive 3D visualization             | Visualization     | Intermediate |
| Develop browser demonstration                | Web               | Advanced     |
| Create robotics simulation integration       | Robotics          | Advanced     |
| Verify Python package distribution           | Packaging         | Intermediate |

### 9.3 Maintainer responsibilities

Develop experience in reviewing PRs, reproducing bug reports, assessing designs, testing
contributions, communicating respectfully, managing releases and maintaining backward
compatibility. Never merge a contribution purely because CI passes; check correctness,
scope, documentation, security implications and vision alignment.

---

## 3. Final proposed repository structure

Long-term target structure; do not create every directory immediately.

```text
handtracking/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── security.yml
│   │   └── release.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.yml
│   │   └── feature_request.yml
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── dependabot.yml
│   └── CODEOWNERS
├── handtracking/
│   ├── __init__.py
│   ├── __main__.py
│   ├── app.py
│   ├── cli.py
│   ├── config.py
│   ├── tracker.py
│   ├── landmarks.py
│   ├── gestures.py
│   ├── filters.py
│   ├── identity.py
│   ├── pipeline.py
│   ├── events.py
│   ├── exceptions.py
│   ├── types.py
│   ├── metrics.py
│   ├── model.py
│   ├── recording.py
│   ├── render.py
│   ├── session.py
│   ├── backends/
│   ├── classifiers/
│   └── plugins/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── regression/
│   └── fixtures/
├── benchmarks/
│   ├── inference_benchmark.py
│   ├── tracking_benchmark.py
│   └── gesture_benchmark.py
├── examples/
│   ├── basic_tracking.py
│   ├── gesture_events.py
│   ├── custom_gestures.py
│   └── virtual_mouse.py
├── research/
│   ├── data_collection/
│   ├── feature_engineering/
│   ├── training/
│   └── evaluation/
├── docs/
│   ├── architecture.md
│   ├── installation.md
│   ├── user_guide.md
│   ├── api_reference.md
│   ├── development.md
│   └── benchmarks.md
├── configs/
├── assets/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── PRIVACY.md
├── SUPPORT.md
├── CHANGELOG.md
├── ROADMAP.md
├── THIRD_PARTY_NOTICES.md
├── CITATION.cff
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── .pre-commit-config.yaml
└── .gitignore
```

Keep downloaded models, environments, temporary datasets and private camera recordings
outside the tracked repository.

---

## 4. Candidate technology stack

| Domain                   | Tools                                   |
| ------------------------ | --------------------------------------- |
| Programming              | Python                                  |
| Hand landmark detection  | MediaPipe                               |
| Computer vision          | OpenCV                                  |
| Numerical computation    | NumPy                                   |
| Machine learning         | Scikit-learn                            |
| Optional deep learning   | PyTorch                                 |
| Model deployment         | ONNX Runtime                            |
| 3D visualization         | Open3D or Plotly                        |
| Desktop GUI, if required | PySide6                                 |
| Virtual mouse            | PyAutoGUI or platform-specific adapters |
| Robotics                 | ROS 2                                   |
| Web demonstration        | MediaPipe Tasks Vision for JavaScript   |
| Testing                  | Pytest                                  |
| Linting                  | Ruff                                    |
| Type checking            | Mypy                                    |
| CI/CD                    | GitHub Actions                          |
| Security                 | Bandit, pip-audit, Gitleaks             |
| Documentation            | MkDocs                                  |
| Packaging                | Setuptools, build, Twine                |
| Version control          | Git and GitHub                          |

Advanced capabilities use optional dependency groups so the base application stays
lightweight.

---

## 5. Proposed 90-day schedule

Part-time planning estimate, not a guarantee.

| Period     | Primary deliverable                              |
| ---------- | ------------------------------------------------ |
| Week 1     | Audit, test baseline and open-source foundation  |
| Week 2     | Community documentation and security setup       |
| Weeks 3–4  | Reliability improvements and runtime CI          |
| Weeks 5–6  | Tracking improvements and regression testing     |
| Weeks 7–8  | Gesture configuration and event system           |
| Weeks 9–10 | Initial ML experiments and SDK design            |
| Week 11    | Integration examples and documentation           |
| Week 12    | Verified release and public contribution backlog |

Advanced features (robust dynamic gestures, browser support, robotics) may extend beyond
this schedule.

---

## 6. Risks and mitigation

| Risk                            | Mitigation                                              |
| ------------------------------- | ------------------------------------------------------- |
| Excessive scope                 | Prioritize small, independently releasable improvements |
| Dependency conflicts            | Test supported dependency combinations                  |
| Incorrect gesture recognition   | Collect representative samples and evaluate             |
| Performance degradation         | Establish and monitor benchmarks                        |
| Breaking existing functionality | Preserve regression tests                               |
| Dataset bias                    | Collect diverse, consent-based samples                  |
| Privacy concerns                | Local processing and explicit recording controls        |
| Licensing conflicts             | Verify third-party terms and code provenance            |
| Unmaintainable architecture     | Avoid unnecessary abstraction                           |
| Low contributor participation   | Publish meaningful beginner-friendly issues             |
| Maintainer burnout              | Limit active issues and avoid unrealistic commitments   |

---

## 7. Success criteria

| Criterion                                   | Target |
| ------------------------------------------- | ------ |
| Core test coverage                          | 85%+   |
| Regression tests passing                    | 100%   |
| Unmitigated critical vulnerabilities        | 0      |
| Public API documentation                    | 100%   |

Also: reproducible installation, verified benchmarks, reliable gesture transitions, clear
contribution guidelines, meaningful releases and an extensible public API. Accuracy, FPS
and latency thresholds are set after measuring the existing application.

---

## 8. Master development tracker

Status: **34 of 62 proposed tasks completed (55%)**

### Phase 0 — Baseline (3/4)

- [x] Verify existing source and commit history
- [x] Execute baseline tests
- [ ] Verify webcam runtime
- [x] Record baseline performance (see `docs/benchmarks.md`; camera-dependent metrics not yet measured)

### Phase 1 — Open-source foundation (8/8)

- [x] Verify licensing and copyright
- [x] Add contribution guidelines
- [x] Add code of conduct
- [x] Add security and privacy policies
- [x] Add third-party notices
- [x] Add issue and PR templates
- [x] Configure GitHub topics and labels
- [x] Document public roadmap

### Phase 2 — Architecture (6/6)

- [x] Separate orchestration from I/O in `app.py` (pipeline extraction)
- [x] Add backend abstraction to `tracker.py`
- [x] Introduce configurable gesture engine
- [x] Add reusable geometry and feature extraction to `landmarks.py`
- [x] Support validated external configuration files
- [x] Add shared types, exceptions and structured logging

### Phase 3 — Security and reliability (5/6)

- [x] Add SHA-256 verification for model downloads
- [x] Add bounded retries, timeouts, size limits and concurrency protection
- [x] Add corrupted model recovery and verified offline operation
- [x] Add pip-audit, Bandit, Dependabot and Gitleaks
- [x] Harden runtime error handling (camera, resolution, disk, recording)
- [ ] Document and verify privacy practices in `PRIVACY.md`

### Phase 4 — Quality assurance (7/7)

- [x] Add landmark geometry edge-case tests
- [x] Add gesture boundary and ambiguous-pose tests
- [x] Add tracking, smoothing and identity tests
- [x] Add model checksum and download-failure tests
- [x] Add CLI, configuration and event tests
- [x] Add integration and model inference smoke tests
- [x] Add coverage reporting and CI quality gates

### Phase 5 — Core development (3/7)

- [x] Persistent multi-hand tracking
- [x] Gesture lifecycle events
- [ ] 3D landmark visualization
- [x] Configurable gesture definitions
- [ ] Gesture-controlled mouse module
- [ ] Dynamic gesture recognition
- [ ] Browser demonstration

### Phase 6 — Machine learning (0/7)

- [ ] Develop gesture dataset collection tool
- [ ] Define dataset schema and consent workflow
- [ ] Benchmark classical ML gesture classifiers
- [ ] Evaluate with participant-wise splits and full metrics
- [ ] Develop dynamic gesture ML experiments
- [ ] Export models to ONNX / TFLite
- [ ] Integrate optional learned classifier

### Phase 7 — SDK and integrations (0/6)

- [ ] Design public Python SDK
- [ ] Implement plugin architecture
- [ ] Create virtual mouse plugin
- [ ] Add presentation and media controller integrations
- [ ] Create robotics simulation integration
- [ ] Add WebSocket API for external applications

### Phase 8 — Distribution (2/6)

- [ ] Restructure README for new developers
- [ ] Set up MkDocs documentation
- [x] Verify wheel and sdist builds with Twine checks
- [ ] Check package name availability and publish to TestPyPI
- [ ] Define semantic versioning and release process
- [x] Publish verified benchmark results

### Phase 9 — Community (0/5)

- [ ] Configure issue labels
- [ ] Publish verified starter issue backlog
- [ ] Enable GitHub Discussions
- [ ] Define maintainer roles (`GOVERNANCE.md` when needed)
- [ ] Establish release cadence and PR review workflow

---

## 9. Immediate execution strategy

Start with these five pull requests only:

| PR   | Title                                                  | Scope                                 |
| ---- | ------------------------------------------------------ | ------------------------------------- |
| PR 1 | `docs: establish open-source contribution guidelines`  | Community files and templates         |
| PR 2 | `fix: improve model download integrity and validation` | Model handling and regression tests   |
| PR 3 | `ci: expand runtime testing and dependency checks`     | Quality and security workflows        |
| PR 4 | `feat: add runtime performance benchmarking`           | FPS, latency and resource measurement |
| PR 5 | `feat: introduce configurable gesture definitions`     | First substantial framework feature   |

After completing these, review the project's direction and invite external developers to
take up well-defined issues.

---

## 10. Final project positioning

**HandTrack — Open-Source Hand Interaction Framework**

A lightweight, modular and extensible computer vision framework for real-time hand
tracking, gesture recognition, human-computer interaction and developer-driven
application integration.

The most valuable outcome is a project where other developers can use HandTrack as a
foundation for their own applications instead of rebuilding the entire hand-tracking
pipeline themselves.
