from __future__ import annotations

from pathlib import Path

from handtracking.model import MIN_MODEL_BYTES, ensure_model, model_is_usable


def test_usable_model_is_reused_without_download(tmp_path: Path) -> None:
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(b"x" * MIN_MODEL_BYTES)
    assert model_is_usable(path)
    assert ensure_model(path) == path


def test_small_model_is_not_usable(tmp_path: Path) -> None:
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(b"not a model")
    assert not model_is_usable(path)


def test_missing_model_is_not_usable(tmp_path: Path) -> None:
    assert not model_is_usable(tmp_path / "missing.task")
