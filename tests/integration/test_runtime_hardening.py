"""Integration tests for runtime hardening (disk-space checks around recording)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")
pytest.importorskip("cv2")

import numpy as np

from handtracking import filesystem
from handtracking.exceptions import DiskSpaceError
from handtracking.recording import VideoRecorder, save_screenshot

pytestmark = pytest.mark.integration


def test_recorder_requires_free_disk_space(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = SimpleNamespace(total=100, used=99, free=1)
    monkeypatch.setattr(
        "handtracking.filesystem.shutil.disk_usage",
        lambda _path: fake,
    )

    with pytest.raises(DiskSpaceError, match="insufficient disk space"):
        VideoRecorder(tmp_path, 30.0, (64, 48))


def test_screenshot_requires_free_disk_space(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = SimpleNamespace(total=100, used=99, free=1)
    monkeypatch.setattr(
        "handtracking.filesystem.shutil.disk_usage",
        lambda _path: fake,
    )
    frame = np.zeros((48, 64, 3), dtype=np.uint8)

    with pytest.raises(DiskSpaceError, match="insufficient disk space"):
        save_screenshot(frame, tmp_path)


def test_recorder_still_works_with_normal_disk(tmp_path) -> None:
    frame = np.zeros((48, 64, 3), dtype=np.uint8)
    recorder = VideoRecorder(tmp_path, 30.0, (64, 48))
    try:
        recorder.write(frame)
        assert recorder.path.exists()
    finally:
        recorder.close()
    assert recorder.path.exists()
    assert filesystem.ensure_free_space(tmp_path, 1) is None
