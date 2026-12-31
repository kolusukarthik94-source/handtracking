"""Application configuration and validation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .exceptions import ConfigFileError, ResolutionError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "hand_landmarker.task"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "captures"
CONFIG_FILE_VERSION = 1
LOG_LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR")
MAX_CONFIG_BYTES = 256 * 1024
MAX_FRAME_WIDTH = 7680
MAX_FRAME_HEIGHT = 4320

_SECTION_SCHEMA: dict[str, dict[str, tuple[str, str]]] = {
    "camera": {
        "index": ("camera_index", "int"),
        "width": ("width", "int"),
        "height": ("height", "int"),
        "max_hands": ("max_hands", "int"),
    },
    "tracking": {
        "detection_confidence": ("min_detection_confidence", "float"),
        "presence_confidence": ("min_presence_confidence", "float"),
        "tracking_confidence": ("min_tracking_confidence", "float"),
        "smoothing_window": ("smoothing_window", "int"),
        "landmark_filter": ("landmark_filter", "str"),
        "ema_alpha": ("ema_alpha", "float"),
    },
    "gestures": {
        "config_file": ("gesture_config", "path"),
    },
    "visualization": {
        "mirror": ("mirror", "bool"),
        "show_hud": ("show_hud", "bool"),
    },
    "recording": {
        "enabled": ("record", "bool"),
        "output_directory": ("output_dir", "path"),
    },
    "model": {
        "path": ("model_path", "path"),
    },
    "logging": {
        "level": ("log_level", "log_level"),
    },
}

_APP_CONFIG_FIELDS = frozenset(
    {
        "camera_index",
        "width",
        "height",
        "max_hands",
        "min_detection_confidence",
        "min_presence_confidence",
        "min_tracking_confidence",
        "smoothing_window",
        "landmark_filter",
        "ema_alpha",
        "mirror",
        "show_hud",
        "record",
        "model_path",
        "output_dir",
        "gesture_config",
        "log_level",
    }
)


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Validated runtime settings for camera capture and hand detection."""

    camera_index: int = 0
    width: int = 1280
    height: int = 720
    max_hands: int = 2
    min_detection_confidence: float = 0.5
    min_presence_confidence: float = 0.5
    min_tracking_confidence: float = 0.5
    smoothing_window: int = 5
    mirror: bool = True
    show_hud: bool = True
    record: bool = False
    model_path: Path = DEFAULT_MODEL_PATH
    output_dir: Path = DEFAULT_OUTPUT_DIR
    gesture_config: Path | None = None
    log_level: str = "INFO"
    landmark_filter: str | None = None
    ema_alpha: float = 0.3

    def __post_init__(self) -> None:
        object.__setattr__(self, "model_path", Path(self.model_path))
        object.__setattr__(self, "output_dir", Path(self.output_dir))
        if self.gesture_config is not None:
            gesture_path = Path(self.gesture_config)
            if not gesture_path.is_file():
                raise ValueError(f"gesture config file not found: {gesture_path}")
            object.__setattr__(self, "gesture_config", gesture_path)

        if self.camera_index < 0:
            raise ValueError("camera_index must be zero or greater")
        if self.width < 320 or self.height < 240:
            raise ValueError("width must be at least 320 and height at least 240")
        if self.width > MAX_FRAME_WIDTH:
            raise ResolutionError(f"width must be at most {MAX_FRAME_WIDTH}")
        if self.height > MAX_FRAME_HEIGHT:
            raise ResolutionError(f"height must be at most {MAX_FRAME_HEIGHT}")
        if self.max_hands not in (1, 2):
            raise ValueError("max_hands must be 1 or 2")

        confidences = {
            "min_detection_confidence": self.min_detection_confidence,
            "min_presence_confidence": self.min_presence_confidence,
            "min_tracking_confidence": self.min_tracking_confidence,
        }
        for name, value in confidences.items():
            if not 0.0 < value <= 1.0:
                raise ValueError(f"{name} must be greater than 0 and at most 1")

        if self.smoothing_window < 1:
            raise ValueError("smoothing_window must be at least 1")
        if self.log_level not in LOG_LEVELS:
            raise ValueError(f"log_level must be one of: {', '.join(LOG_LEVELS)}")
        if self.landmark_filter is not None and self.landmark_filter not in ("ema", "one_euro"):
            raise ValueError("landmark_filter must be None, 'ema', or 'one_euro'")
        if not 0.0 < self.ema_alpha <= 1.0:
            raise ValueError("ema_alpha must be greater than 0 and at most 1")


def _invalid_config(path: Path, message: str) -> ConfigFileError:
    return ConfigFileError(f"invalid config file {path}: {message}")


def _validate_config_value(
    path: Path,
    dotted: str,
    raw: object,
    kind: str,
    base_dir: Path,
) -> object:
    if kind == "int":
        if type(raw) is not int:
            raise _invalid_config(path, f"{dotted} must be an integer")
        return raw
    if kind == "float":
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise _invalid_config(path, f"{dotted} must be a number")
        return float(raw)
    if kind == "bool":
        if not isinstance(raw, bool):
            raise _invalid_config(path, f"{dotted} must be true or false")
        return raw
    if kind == "path":
        if not isinstance(raw, str) or not raw.strip():
            raise _invalid_config(path, f"{dotted} must be a non-empty path string")
        candidate = Path(raw).expanduser()
        resolved = candidate if candidate.is_absolute() else base_dir / candidate
        return resolved.resolve()
    if kind == "log_level":
        if not isinstance(raw, str) or raw not in LOG_LEVELS:
            raise _invalid_config(path, f"{dotted} must be one of: {', '.join(LOG_LEVELS)}")
        return raw
    raise AssertionError(f"unsupported schema kind: {kind}")  # pragma: no cover


def _parse_config_object(path: Path, data: dict[str, Any]) -> dict[str, object]:
    version = data.get("version")
    if type(version) is not int:
        raise _invalid_config(path, f"version must be {CONFIG_FILE_VERSION}")
    if version != CONFIG_FILE_VERSION:
        raise _invalid_config(
            path, f"unsupported version {version}; expected {CONFIG_FILE_VERSION}"
        )

    unknown_sections = set(data) - set(_SECTION_SCHEMA) - {"version"}
    if unknown_sections:
        section = sorted(unknown_sections)[0]
        raise _invalid_config(path, f"unknown configuration section: {section}")

    base_dir = path.resolve().parent
    values: dict[str, object] = {}
    for section, section_value in data.items():
        if section == "version":
            continue
        schema = _SECTION_SCHEMA[section]
        if not isinstance(section_value, dict):
            raise _invalid_config(path, f"{section} must be an object")
        unknown_keys = set(section_value) - set(schema)
        if unknown_keys:
            key = sorted(unknown_keys)[0]
            raise _invalid_config(path, f"unknown configuration key: {section}.{key}")
        for key, raw_value in section_value.items():
            field, kind = schema[key]
            values[field] = _validate_config_value(
                path, f"{section}.{key}", raw_value, kind, base_dir
            )
    return values


def read_config_file(path: Path) -> dict[str, object]:
    """Load and validate a versioned JSON configuration file into AppConfig fields."""
    config_path = Path(path)
    if not config_path.is_file():
        raise ConfigFileError(f"config file not found: {config_path}")
    try:
        if config_path.stat().st_size > MAX_CONFIG_BYTES:
            raise ConfigFileError(f"config file {config_path} exceeds {MAX_CONFIG_BYTES} bytes")
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ConfigFileError(f"could not parse config file {config_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise _invalid_config(config_path, "root value must be a JSON object")
    return _parse_config_object(config_path, raw)


def build_config(
    config_file: Path | None = None,
    *,
    overrides: Mapping[str, object] | None = None,
) -> AppConfig:
    """Build settings with precedence: explicit overrides > config file > defaults."""
    values: dict[str, object] = {}
    if config_file is not None:
        values.update(read_config_file(Path(config_file)))
    if overrides:
        for key, value in overrides.items():
            if key not in _APP_CONFIG_FIELDS:
                raise ValueError(f"unknown configuration field: {key}")
            values[key] = value
    return AppConfig(**values)  # type: ignore[arg-type]
