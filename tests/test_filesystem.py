"""Unit tests for free-disk-space checks."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from handtracking.exceptions import DiskSpaceError
from handtracking.filesystem import ensure_free_space


def test_ensure_free_space_passes_when_space_is_available(tmp_path: Path) -> None:
    ensure_free_space(tmp_path, 1)


def test_ensure_free_space_raises_when_full(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = SimpleNamespace(total=100, used=97, free=3)
    monkeypatch.setattr(
        "handtracking.filesystem.shutil.disk_usage",
        lambda _path: fake,
    )

    with pytest.raises(DiskSpaceError, match="insufficient disk space"):
        ensure_free_space(tmp_path, 50 * 1024 * 1024)


def test_ensure_free_space_reports_stat_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failing_disk_usage(_path: str | Path) -> SimpleNamespace:
        raise OSError("permission denied")

    monkeypatch.setattr("handtracking.filesystem.shutil.disk_usage", failing_disk_usage)

    with pytest.raises(DiskSpaceError, match="could not determine free space"):
        ensure_free_space(tmp_path, 1)
