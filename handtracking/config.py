"""Application configuration and validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "hand_landmarker.task"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "captures"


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
