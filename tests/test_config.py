from __future__ import annotations

from pathlib import Path

import pytest

from handtracking.config import AppConfig


def test_defaults_are_valid() -> None:
    config = AppConfig()
    assert config.camera_index == 0
    assert config.max_hands == 2
    assert isinstance(config.model_path, Path)


@pytest.mark.parametrize(
    "overrides",
    [
        {"camera_index": -1},
        {"width": 100},
        {"height": 100},
        {"max_hands": 3},
        {"min_detection_confidence": 0.0},
        {"min_presence_confidence": 1.01},
        {"min_tracking_confidence": -0.2},
        {"smoothing_window": 0},
    ],
)
def test_invalid_settings_raise(overrides: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        AppConfig(**overrides)


def test_string_paths_are_coerced() -> None:
    config = AppConfig(model_path="model.task", output_dir="out")  # type: ignore[arg-type]
    assert config.model_path == Path("model.task")
    assert config.output_dir == Path("out")
