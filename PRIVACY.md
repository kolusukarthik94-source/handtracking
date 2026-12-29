# Privacy Policy

HandTrack processes webcam input, so privacy matters even though inference runs on your
own machine. This document describes what the software does with data. It applies to
HandTrack 1.0.x and should be updated whenever the behaviour changes.

## Summary

- **Local processing by default.** All hand detection and gesture recognition runs on
  your computer using MediaPipe and OpenCV. Camera frames are not uploaded anywhere.
- **No telemetry.** HandTrack contains no analytics, crash reporting, or usage tracking.
- **No hidden uploads.** The only network request the application makes is downloading
  the Hand Landmarker model bundle when it is not already cached.
- **User-controlled outputs.** Screenshots and recordings are only created when you ask
  for them, and are written to a directory you can choose.

## Network access

HandTrack makes network requests only to download the MediaPipe Hand Landmarker model
from Google's MediaPipe model storage (`storage.googleapis.com/mediapipe-models`).

- This happens on first run, when the cached model is missing or too small, or when you
  pass `--force-download`.
- No camera data, landmarks, gestures, or personal information are sent with that
  request.
- To run fully offline, place a verified `hand_landmarker.task` file on disk and pass it
  with `--model PATH`. The application will not download anything if the file is usable.

## Data written to disk

| Data | Location | When |
| --- | --- | --- |
| Model cache | `models/hand_landmarker.task` (or `--model PATH`) | First run or `--download-model` |
| Screenshots (PNG) | `captures/` (or `--output-dir DIR`) | Pressing `S` |
| Recordings (MP4) | `captures/` (or `--output-dir DIR`) | Pressing `R`, or at startup with `--record` |

Screenshots and recordings contain camera imagery with the skeleton, gesture labels, and
HUD drawn on top. They may be personally identifiable and should be handled like any
other photo or video of the people in front of the camera.

HandTrack does not delete these files. You are responsible for storing, sharing, or
removing them.

## Recording indicators

When the HUD is visible (the default), an active recording is shown with a red dot and
the output filename in the top-left status panel, and the start/stop is written to the
console log at `INFO` level.

If you disable the HUD with `--no-hud`, no on-screen recording indicator is displayed.
The console log still reports the recording path when recording starts and stops. If you
need a visible indicator while recording, keep the HUD enabled.

## Logs

HandTrack logs operational messages to the console only: model downloads, camera errors,
the output paths of saved screenshots and recordings, and a session summary (frame
count, duration, maximum hands, top gesture) when the session ends. Logs are not
transmitted or stored by the application. At `--log-level DEBUG`, tracebacks and
additional details may be printed locally.

## Consent and third parties

If you record other people, obtain their consent and follow the laws that apply where
you are. Do not publish recordings of people who have not agreed to it. This applies to
screenshots and recordings alike, because both contain camera imagery.

## Changes

Changes to this policy will be made in the repository and noted in
[CHANGELOG.md](CHANGELOG.md).
