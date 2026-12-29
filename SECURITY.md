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
  model storage. Downloads and cached files are verified against a pinned SHA-256 digest
  (`fbc2a300...c7de1`, recorded in `handtracking/model.py` and cross-checked against
  Google's object metadata when pinned). Downloads use bounded size limits, timeouts and
  retries, a lock file to prevent concurrent downloads, and atomic replacement. A cached
  bundle that fails verification is replaced; a failed repair leaves the existing file
  untouched. A custom `--model PATH` must match the same digest, or pass a verified file
  through the Python API with `expected_sha256=None` to opt out of the pin.
- HandTrack processes camera frames locally. It sends no telemetry. See
  [PRIVACY.md](PRIVACY.md).
- Accepted dependency risk: `CVE-2026-137940` (Pillow < 13.1.0 `ImageMath` integer
  overflow crash). Pillow is a transitive dependency (`mediapipe -> matplotlib`), the
  project does not call `ImageMath`, and no patched Pillow release is available on PyPI
  as of this change. CI `pip-audit` ignores this advisory with an explicit flag; the
  ignore will be removed once Pillow 13.1.0+ ships (tracked in the repository issues).
