# Third-Party Notices

HandTrack's own source code and documentation are licensed under the MIT License
(see [LICENSE](LICENSE)). That license does not apply to third-party software,
models, or assets, which remain under their own licenses.

This file is a summary, not legal advice. The full license text for each dependency is
included in its installed package distribution.

## Runtime dependencies

| Component | License | Copyright / Maintainer | Project |
| --- | --- | --- | --- |
| MediaPipe (Python package) | Apache License 2.0 | Google LLC and contributors | https://github.com/google-ai-edge/mediapipe |
| OpenCV (via `opencv-python`) | Apache License 2.0 (OpenCV); MIT (the `opencv-python` wrapper) | OpenCV team, Intel Corporation, and contributors; wrapper by the opencv-python maintainers | https://opencv.org/ · https://github.com/opencv/opencv-python |
| NumPy | BSD 3-Clause | NumPy developers | https://numpy.org/ |

MediaPipe wheels bundle additional third-party components (for example TensorFlow Lite
and Protocol Buffers) that carry their own notices. Consult the `mediapipe` package
metadata and its license files for the complete list.

## Pretrained model

HandTrack does not redistribute the MediaPipe Hand Landmarker model. On first run it
downloads the bundle at runtime from Google's MediaPipe model storage:

- URL: `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`
- Source: MediaPipe Hand Landmarker (`float16`, version 1)
- Terms: distributed as part of MediaPipe; see the MediaPipe project and its hand
  landmarker model card for licensing, attribution, and use terms:
  https://developers.google.com/mediapipe/solutions/vision/hand_landmarker

Refer to the model card and Google's MediaPipe terms before redistributing the model
file or deploying it commercially. A checksum verification mechanism from a pinned,
reviewed digest is planned for a future release (see
[ROADMAP.md](ROADMAP.md), Phase 3).

## Development-only tools

These tools are used to test and lint the project but are not shipped with the
application:

| Component | License | Project |
| --- | --- | --- |
| pytest | MIT | https://github.com/pytest-dev/pytest |
| Ruff | MIT | https://github.com/astral-sh/ruff |

## Assets

The repository does not currently include third-party images, fonts, sounds, or datasets.
Any asset added later must have its source and redistribution permission recorded here.

## Contact

If you believe a notice is missing or incorrect, please open an issue:
https://github.com/kolusukarthik94-source/handtracking/issues
