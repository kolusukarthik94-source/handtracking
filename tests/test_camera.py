"""Unit tests for camera opening, resilient frame reading, and resolution checks."""

from __future__ import annotations

import os
import sys
import types

import pytest

from handtracking import camera
from handtracking.camera import (
    MAX_CONSECUTIVE_READ_FAILURES,
    FrameReader,
    check_resolution,
    open_camera,
)
from handtracking.config import AppConfig
from handtracking.exceptions import CameraError, ResolutionError


class FakeFrame:
    """Minimal stand-in for a numpy image (shape + size only)."""

    def __init__(self, width: int, height: int) -> None:
        self.shape = (height, width, 3)
        self.size = width * height * 3


class FakeCapture:
    """Duck-typed ``cv2.VideoCapture`` whose reads are scripted."""

    def __init__(
        self,
        opened: bool = True,
        reads: list[tuple[bool, FakeFrame | None]] | None = None,
    ) -> None:
        self.opened = opened
        self.reads: list[tuple[bool, FakeFrame | None]] = list(reads or [])
        self.props: dict[int, int] = {}
        self.released = False
        self.backends: list[int] = []

    def isOpened(self) -> bool:
        return self.opened

    def set(self, prop: int, value: int) -> bool:
        self.props[prop] = value
        return True

    def release(self) -> None:
        self.released = True

    def read(self) -> tuple[bool, FakeFrame | None]:
        if self.reads:
            return self.reads.pop(0)
        return False, None


def _install_fake_cv2(
    monkeypatch: pytest.MonkeyPatch,
    captures: list[FakeCapture],
    with_dshow: bool = True,
) -> types.ModuleType:
    module = types.ModuleType("cv2")
    if with_dshow:
        module.CAP_DSHOW = 700  # type: ignore[attr-defined]
    module.CAP_PROP_FRAME_WIDTH = 3  # type: ignore[attr-defined]
    module.CAP_PROP_FRAME_HEIGHT = 4  # type: ignore[attr-defined]
    module.CAP_PROP_BUFFERSIZE = 38  # type: ignore[attr-defined]

    def video_capture(index: int, backend: int = 0) -> FakeCapture:
        capture = captures.pop(0)
        capture.backends.append(backend)
        return capture

    module.VideoCapture = video_capture  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "cv2", module)
    return module


def test_open_camera_configures_capture(monkeypatch: pytest.MonkeyPatch) -> None:
    capture = FakeCapture()
    _install_fake_cv2(monkeypatch, [capture])
    config = AppConfig(camera_index=1, width=1280, height=720)

    result = open_camera(config)

    assert result is capture
    assert capture.props == {3: 1280, 4: 720, 38: 1}
    assert capture.released is False


def test_open_camera_windows_tries_dshow_first() -> None:
    capture = FakeCapture()
    mp = pytest.MonkeyPatch()
    try:
        config = AppConfig()
        mp.setattr(os, "name", "nt")
        _install_fake_cv2(mp, [capture])

        open_camera(config)
    finally:
        mp.undo()

    assert capture.backends == [700]


def test_open_camera_posix_skips_dshow() -> None:
    capture = FakeCapture()
    mp = pytest.MonkeyPatch()
    try:
        config = AppConfig()
        mp.setattr(os, "name", "posix")
        _install_fake_cv2(mp, [capture])

        open_camera(config)
    finally:
        mp.undo()

    assert capture.backends == [0]


def test_open_camera_without_dshow_attribute() -> None:
    capture = FakeCapture()
    mp = pytest.MonkeyPatch()
    try:
        config = AppConfig()
        mp.setattr(os, "name", "posix")
        module = _install_fake_cv2(mp, [capture], with_dshow=False)

        open_camera(config)
    finally:
        mp.undo()

    assert not hasattr(module, "CAP_DSHOW")
    assert capture.backends == [0]


def test_open_camera_failure_raises_camera_error() -> None:
    first, second = FakeCapture(opened=False), FakeCapture(opened=False)
    mp = pytest.MonkeyPatch()
    try:
        config = AppConfig()
        mp.setattr(os, "name", "nt")
        _install_fake_cv2(mp, [first, second])

        with pytest.raises(CameraError, match="could not open camera 0"):
            open_camera(config)
    finally:
        mp.undo()

    assert first.released is True
    assert second.released is True


def test_frame_reader_returns_valid_frame() -> None:
    frame = FakeFrame(640, 480)
    capture = FakeCapture(reads=[(True, frame)])
    reader = FrameReader(capture, camera_index=0)

    assert reader.read() is frame
    assert reader.consecutive_failures == 0


def test_frame_reader_retries_transient_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(camera.time, "sleep", lambda _seconds: None)
    frame = FakeFrame(640, 480)
    capture = FakeCapture(reads=[(False, None), (True, frame)])
    reader = FrameReader(capture, camera_index=0)

    assert reader.read() is frame
    assert reader.consecutive_failures == 0


def test_frame_reader_treats_empty_frame_as_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(camera.time, "sleep", lambda _seconds: None)
    frame = FakeFrame(640, 480)
    capture = FakeCapture(reads=[(True, None), (True, frame)])
    reader = FrameReader(capture, camera_index=0)

    assert reader.read() is frame


def test_frame_reader_raises_after_persistent_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(camera.time, "sleep", lambda _seconds: None)
    capture = FakeCapture(reads=[(False, None)] * MAX_CONSECUTIVE_READ_FAILURES)
    reader = FrameReader(capture, camera_index=2)

    with pytest.raises(CameraError, match="camera 2 stopped delivering frames"):
        reader.read()

    assert reader.consecutive_failures == MAX_CONSECUTIVE_READ_FAILURES


def test_check_resolution_accepts_matching_size() -> None:
    config = AppConfig(width=640, height=480)

    assert check_resolution(config, FakeFrame(640, 480)) == (640, 480)


def test_check_resolution_warns_on_fallback(
    caplog: pytest.LogCaptureFixture,
) -> None:
    config = AppConfig(width=1280, height=720)

    with caplog.at_level("WARNING", logger="handtracking.camera"):
        size = check_resolution(config, FakeFrame(640, 480))

    assert size == (640, 480)
    assert "instead of the requested 1280x720" in caplog.text


def test_check_resolution_rejects_below_minimum() -> None:
    config = AppConfig()

    with pytest.raises(ResolutionError, match="minimum supported resolution"):
        check_resolution(config, FakeFrame(160, 120))


def test_check_resolution_rejects_empty_frame() -> None:
    config = AppConfig()

    with pytest.raises(ResolutionError, match="empty frame"):
        check_resolution(config, FakeFrame(0, 0))


def test_check_resolution_rejects_shapeless_frame() -> None:
    config = AppConfig()

    with pytest.raises(ResolutionError, match="without a usable shape"):
        check_resolution(config, object())
