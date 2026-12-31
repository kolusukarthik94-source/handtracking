from __future__ import annotations

import json
from pathlib import Path

import pytest

from handtracking.config import (
    MAX_CONFIG_BYTES,
    AppConfig,
    ConfigFileError,
    build_config,
    read_config_file,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_defaults_are_valid() -> None:
    config = AppConfig()
    assert config.camera_index == 0
    assert config.max_hands == 2
    assert config.log_level == "INFO"
    assert isinstance(config.model_path, Path)


@pytest.mark.parametrize(
    "overrides",
    [
        {"camera_index": -1},
        {"width": 100},
        {"height": 100},
        {"width": 99999},
        {"height": 99999},
        {"max_hands": 3},
        {"min_detection_confidence": 0.0},
        {"min_presence_confidence": 1.01},
        {"min_tracking_confidence": -0.2},
        {"smoothing_window": 0},
        {"log_level": "TRACE"},
    ],
)
def test_invalid_settings_raise(overrides: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        AppConfig(**overrides)


def test_string_paths_are_coerced() -> None:
    config = AppConfig(model_path="model.task", output_dir="out")  # type: ignore[arg-type]
    assert config.model_path == Path("model.task")
    assert config.output_dir == Path("out")


def test_gesture_config_is_optional_and_validated(tmp_path: Path) -> None:
    assert AppConfig().gesture_config is None

    rules_file = tmp_path / "gestures.json"
    rules_file.write_text('{"gestures": [{"name": "Rock", "index": "folded"}]}', encoding="utf-8")
    config = AppConfig(gesture_config=rules_file)  # type: ignore[arg-type]
    assert config.gesture_config == rules_file

    with pytest.raises(ValueError, match="gesture config file not found"):
        AppConfig(gesture_config=tmp_path / "missing.json")


def _write_config(tmp_path: Path, payload: object) -> Path:
    path = tmp_path / "config.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_example_config_file_loads() -> None:
    values = read_config_file(PROJECT_ROOT / "examples" / "config.json")
    assert values["camera_index"] == 0
    assert values["width"] == 1280
    assert values["max_hands"] == 2
    assert values["min_detection_confidence"] == 0.5
    assert values["smoothing_window"] == 5
    assert values["mirror"] is True
    assert values["record"] is False
    assert values["log_level"] == "INFO"
    assert (
        values["gesture_config"] == (PROJECT_ROOT / "examples" / "custom_gestures.json").resolve()
    )
    assert values["output_dir"] == (PROJECT_ROOT / "examples" / "captures").resolve()

    config = build_config(PROJECT_ROOT / "examples" / "config.json")
    assert isinstance(config, AppConfig)
    assert config.gesture_config is not None
    assert config.gesture_config.is_file()


def test_config_file_values_and_precedence(tmp_path: Path) -> None:
    config_path = _write_config(
        tmp_path,
        {
            "version": 1,
            "camera": {"index": 1, "width": 960, "height": 540, "max_hands": 1},
            "tracking": {
                "detection_confidence": 0.7,
                "presence_confidence": 0.6,
                "tracking_confidence": 0.4,
                "smoothing_window": 9,
            },
            "gestures": {},
            "visualization": {"mirror": False, "show_hud": False},
            "recording": {"enabled": True, "output_directory": "out"},
            "model": {"path": "custom.task"},
            "logging": {"level": "DEBUG"},
        },
    )

    config = build_config(config_path)
    assert config.camera_index == 1
    assert config.width == 960
    assert config.height == 540
    assert config.max_hands == 1
    assert config.min_detection_confidence == 0.7
    assert config.min_presence_confidence == 0.6
    assert config.min_tracking_confidence == 0.4
    assert config.smoothing_window == 9
    assert config.mirror is False
    assert config.show_hud is False
    assert config.record is True
    assert config.output_dir == (tmp_path / "out").resolve()
    assert config.model_path == (tmp_path / "custom.task").resolve()
    assert config.log_level == "DEBUG"
    assert config.gesture_config is None

    overridden = build_config(
        config_path,
        overrides={
            "camera_index": 0,
            "width": 1280,
            "mirror": True,
            "record": False,
            "log_level": "WARNING",
        },
    )
    assert overridden.camera_index == 0
    assert overridden.width == 1280
    assert overridden.height == 540
    assert overridden.mirror is True
    assert overridden.record is False
    assert overridden.log_level == "WARNING"


def test_absolute_config_paths_are_preserved(tmp_path: Path) -> None:
    output = tmp_path / "absolute-out"
    model = tmp_path / "absolute.task"
    config_path = _write_config(
        tmp_path,
        {
            "version": 1,
            "recording": {"output_directory": str(output)},
            "model": {"path": str(model)},
        },
    )
    config = build_config(config_path)
    assert config.output_dir == output.resolve()
    assert config.model_path == model.resolve()


def test_config_gesture_file_relative_to_config(tmp_path: Path) -> None:
    rules = tmp_path / "rules.json"
    rules.write_text('{"gestures": [{"name": "Rock", "index": "folded"}]}', encoding="utf-8")
    config_path = _write_config(
        tmp_path,
        {"version": 1, "gestures": {"config_file": "rules.json"}},
    )
    config = build_config(config_path)
    assert config.gesture_config == rules.resolve()


def test_unknown_override_field_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown configuration field: nope"):
        build_config(overrides={"nope": 1})


def test_missing_config_file_raises() -> None:
    with pytest.raises(ConfigFileError, match="config file not found"):
        read_config_file(Path("definitely-missing-config.json"))


def test_directory_config_path_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigFileError, match="config file not found"):
        read_config_file(tmp_path)


def test_malformed_json_config_raises(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ConfigFileError, match="could not parse config file"):
        read_config_file(path)


def test_oversized_config_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text(" " * (MAX_CONFIG_BYTES + 1), encoding="utf-8")
    with pytest.raises(ConfigFileError, match="exceeds"):
        read_config_file(path)


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ([], "root value must be a JSON object"),
        ({}, "version must be 1"),
        ({"version": True}, "version must be 1"),
        ({"version": 1.0}, "version must be 1"),
        ({"version": 2}, "unsupported version 2; expected 1"),
        ({"version": 1, "unknown": {}}, "unknown configuration section: unknown"),
        ({"version": 1, "camera": []}, "camera must be an object"),
        ({"version": 1, "camera": {"zoom": 1}}, "unknown configuration key: camera.zoom"),
        ({"version": 1, "camera": {"width": "wide"}}, "camera.width must be an integer"),
        ({"version": 1, "camera": {"width": True}}, "camera.width must be an integer"),
        ({"version": 1, "camera": {"width": 1280.0}}, "camera.width must be an integer"),
        (
            {"version": 1, "tracking": {"detection_confidence": "high"}},
            "tracking.detection_confidence must be a number",
        ),
        (
            {"version": 1, "tracking": {"detection_confidence": False}},
            "tracking.detection_confidence must be a number",
        ),
        (
            {"version": 1, "visualization": {"mirror": "yes"}},
            "visualization.mirror must be true or false",
        ),
        (
            {"version": 1, "recording": {"output_directory": ""}},
            "recording.output_directory must be a non-empty path string",
        ),
        (
            {"version": 1, "recording": {"output_directory": 3}},
            "recording.output_directory must be a non-empty path string",
        ),
        (
            {"version": 1, "logging": {"level": "TRACE"}},
            "logging.level must be one of: DEBUG, INFO, WARNING, ERROR",
        ),
        (
            {"version": 1, "logging": {"level": 10}},
            "logging.level must be one of: DEBUG, INFO, WARNING, ERROR",
        ),
    ],
)
def test_invalid_config_files_raise(tmp_path: Path, payload: object, message: str) -> None:
    path = _write_config(tmp_path, payload)
    with pytest.raises(ConfigFileError, match=message.replace("(", r"\(")):
        read_config_file(path)


def test_config_file_validation_uses_app_rules(tmp_path: Path) -> None:
    path = _write_config(tmp_path, {"version": 1, "camera": {"width": 100}})
    with pytest.raises(ValueError, match="width must be at least 320"):
        build_config(path)


def test_config_file_unknown_gesture_path_raises(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        {"version": 1, "gestures": {"config_file": "missing-gestures.json"}},
    )
    with pytest.raises(ValueError, match="gesture config file not found"):
        build_config(path)
