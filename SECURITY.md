# Security Policy

## Supported versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

Only the latest 1.0.x release receives security fixes. Once a newer minor or major
version is released, this table will be updated.

## Reporting a vulnerability

Please do **not** open a public issue for a suspected vulnerability.

Report it privately through GitHub's private vulnerability reporting:

1. Go to the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Describe the issue with enough detail to reproduce it.

Please include:

- A description of the vulnerability and its impact.
- Steps to reproduce, or a proof of concept.
- Affected version (output of `handtracking --version`), operating system, and Python
  version.
- Any suggested fix or mitigation.

You can expect an initial acknowledgement within 7 days. This is a volunteer-maintained
project, so response times may vary, but confirmed issues will be fixed and disclosed in
a GitHub Security Advisory and in [CHANGELOG.md](CHANGELOG.md).

## Scope

In scope:

- The `handtracking` Python package and CLI.
- Model download, validation, and caching in `handtracking/model.py`.
- Output handling (screenshots and recordings) in `handtracking/recording.py`.
- The GitHub Actions workflows and repository configuration.

Out of scope:

- Vulnerabilities in third-party dependencies (MediaPipe, OpenCV, NumPy). Report these
  to the upstream projects; we will update our dependency constraints when fixes are
  available.
- Issues that require an attacker to already control the local machine, the camera
  device, or the user's Python environment.
- The model file itself when supplied by the user from an untrusted source.

## Known design notes

- The MediaPipe Hand Landmarker model is downloaded at runtime from Google's MediaPipe
  model storage. At version 1.0.0, validation checks the minimum file size only;
  checksum verification is planned (see [ROADMAP.md](ROADMAP.md), Phase 3). Until
  then, use a model you obtained yourself from a trusted source via `--model PATH` if
  download integrity is a concern.
- HandTrack processes camera frames locally. It sends no telemetry. See
  [PRIVACY.md](PRIVACY.md).
