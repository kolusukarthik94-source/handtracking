"""Download and validate the MediaPipe Hand Landmarker model bundle."""

from __future__ import annotations

import os
import urllib.request
from collections.abc import Callable
from pathlib import Path

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MIN_MODEL_BYTES = 1_000_000
CHUNK_SIZE = 256 * 1024

ProgressCallback = Callable[[int, int | None], None]


def model_is_usable(path: Path) -> bool:
    """Return True when a plausible model bundle already exists."""
    return path.is_file() and path.stat().st_size >= MIN_MODEL_BYTES


def ensure_model(
    path: Path,
    *,
    url: str = MODEL_URL,
    force: bool = False,
    progress: ProgressCallback | None = None,
    timeout: float = 60.0,
) -> Path:
    """Return a usable model path, downloading it atomically when needed."""
    path = Path(path).expanduser()
    if not force and model_is_usable(path):
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            total_header = response.headers.get("Content-Length")
            total = int(total_header) if total_header and total_header.isdigit() else None
            written = 0
            with temporary.open("wb") as handle:
                while True:
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    handle.write(chunk)
                    written += len(chunk)
                    if progress is not None:
                        progress(written, total)
        if temporary.stat().st_size < MIN_MODEL_BYTES:
            raise OSError("downloaded model is unexpectedly small; check the model URL")
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return path
