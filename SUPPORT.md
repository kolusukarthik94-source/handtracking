# Support

HandTrack is maintained on a best-effort, volunteer basis. There is no guaranteed
response time or support contract.

## Where to get help

| Need | Where |
| --- | --- |
| Bug report | [Open an issue](https://github.com/kolusukarthik94-source/handtracking/issues/new/choose) using the bug report template |
| Feature idea | [Open an issue](https://github.com/kolusukarthik94-source/handtracking/issues/new/choose) using the feature request template |
| Documentation fix | Issue or pull request using the documentation template |
| Security vulnerability | Privately via [SECURITY.md](SECURITY.md) — never a public issue |
| Usage and setup questions | [README.md](README.md), especially the Troubleshooting section |

## Before opening an issue

1. Read the Troubleshooting section of the [README](README.md).
2. Search existing [issues](https://github.com/kolusukarthik94-source/handtracking/issues)
   for the same problem.
3. Try the latest `main` branch or the latest release.

## What to include

- HandTrack version (`handtracking --version` or `python -m handtracking --version`).
- Operating system and Python version.
- Installed versions of the runtime dependencies:

  ```bash
  python -m pip show mediapipe opencv-python numpy
  ```

- The exact command or code you ran, and the full error output. Re-run with
  `--log-level DEBUG` for more detail.
- Camera index, requested resolution, and `--max-hands` value, if relevant.
- For performance reports: measured FPS, CPU and RAM usage, and hardware details.

## What is not supported

- Webcam or GUI support on headless servers and remote shells without display forwarding.
- Third-party dependencies (MediaPipe, OpenCV, NumPy) — report those to their projects.
- Private troubleshooting over email. Keep discussions in issues so others can benefit.
