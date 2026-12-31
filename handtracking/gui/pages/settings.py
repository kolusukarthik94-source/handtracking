"""Settings page: configurable tracking parameters and application settings."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...config import AppConfig
from ..controller import StudioController
from .base import BasePage


class SettingsPage(BasePage):
    """Application settings with validation and safe persistence."""

    config_applied = Signal(object)  # AppConfig

    def __init__(
        self, controller: StudioController, config: AppConfig, parent: QWidget | None = None
    ) -> None:
        super().__init__(controller, parent)
        self.config = config
        self._build_ui()
        self._load_values()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        # Camera group
        cam_group = QGroupBox("Camera")
        cam_layout = QGridLayout(cam_group)

        self._camera_index = QSpinBox()
        self._camera_index.setRange(0, 10)
        self._width = QSpinBox()
        self._width.setRange(320, 3840)
        self._height = QSpinBox()
        self._height.setRange(240, 2160)
        self._max_hands = QSpinBox()
        self._max_hands.setRange(1, 2)

        cam_layout.addWidget(QLabel("Camera index:"), 0, 0)
        cam_layout.addWidget(self._camera_index, 0, 1)
        cam_layout.addWidget(QLabel("Width:"), 1, 0)
        cam_layout.addWidget(self._width, 1, 1)
        cam_layout.addWidget(QLabel("Height:"), 2, 0)
        cam_layout.addWidget(self._height, 2, 1)
        cam_layout.addWidget(QLabel("Max hands:"), 3, 0)
        cam_layout.addWidget(self._max_hands, 3, 1)

        layout.addWidget(cam_group)

        # Tracking group
        track_group = QGroupBox("Tracking thresholds")
        track_layout = QGridLayout(track_group)

        self._det_conf = QDoubleSpinBox()
        self._det_conf.setRange(0.0, 1.0)
        self._det_conf.setSingleStep(0.05)
        self._det_conf.setDecimals(2)
        self._pres_conf = QDoubleSpinBox()
        self._pres_conf.setRange(0.0, 1.0)
        self._pres_conf.setSingleStep(0.05)
        self._pres_conf.setDecimals(2)
        self._track_conf = QDoubleSpinBox()
        self._track_conf.setRange(0.0, 1.0)
        self._track_conf.setSingleStep(0.05)
        self._track_conf.setDecimals(2)
        self._smoothing = QSpinBox()
        self._smoothing.setRange(1, 31)

        track_layout.addWidget(QLabel("Detection confidence:"), 0, 0)
        track_layout.addWidget(self._det_conf, 0, 1)
        track_layout.addWidget(QLabel("Presence confidence:"), 1, 0)
        track_layout.addWidget(self._pres_conf, 1, 1)
        track_layout.addWidget(QLabel("Tracking confidence:"), 2, 0)
        track_layout.addWidget(self._track_conf, 2, 1)
        track_layout.addWidget(QLabel("Smoothing window:"), 3, 0)
        track_layout.addWidget(self._smoothing, 3, 1)

        layout.addWidget(track_group)

        # Landmark stabilization group
        filt_group = QGroupBox("Landmark Stabilization")
        filt_layout = QGridLayout(filt_group)

        self._landmark_filter = QComboBox()
        self._landmark_filter.addItems(["None", "EMA", "One Euro"])
        self._ema_alpha = QDoubleSpinBox()
        self._ema_alpha.setRange(0.01, 1.0)
        self._ema_alpha.setSingleStep(0.05)
        self._ema_alpha.setDecimals(2)
        self._ema_alpha.setValue(0.3)

        filt_layout.addWidget(QLabel("Filter:"), 0, 0)
        filt_layout.addWidget(self._landmark_filter, 0, 1)
        filt_layout.addWidget(QLabel("EMA alpha:"), 1, 0)
        filt_layout.addWidget(self._ema_alpha, 1, 1)
        self._landmark_filter.currentTextChanged.connect(self._on_filter_changed)

        layout.addWidget(filt_group)

        # Visualization group
        vis_group = QGroupBox("Visualization")
        vis_layout = QVBoxLayout(vis_group)

        self._mirror_cb = QCheckBox("Mirror view (selfie)")
        self._hud_cb = QCheckBox("Show HUD")
        vis_layout.addWidget(self._mirror_cb)
        vis_layout.addWidget(self._hud_cb)

        layout.addWidget(vis_group)

        # Output group
        out_group = QGroupBox("Output")
        out_layout = QVBoxLayout(out_group)

        self._output_dir = QLabel(str(self.config.output_dir))
        self._output_dir.setWordWrap(True)
        self._output_dir.setStyleSheet("color: #888888; font-size: 11px;")
        btn_layout = QHBoxLayout()
        self._browse_btn = QPushButton("Browse...")
        self._browse_btn.clicked.connect(self._browse_output_dir)
        btn_layout.addWidget(self._browse_btn)
        btn_layout.addStretch()

        out_layout.addWidget(QLabel("Output directory:"))
        out_layout.addWidget(self._output_dir)
        out_layout.addLayout(btn_layout)

        layout.addWidget(out_group)

        # Apply button
        apply_layout = QHBoxLayout()
        self._apply_btn = QPushButton("Apply")
        self._apply_btn.setObjectName("primaryButton")
        self._apply_btn.clicked.connect(self._apply)
        apply_layout.addWidget(self._apply_btn)
        apply_layout.addStretch()
        layout.addLayout(apply_layout)

        layout.addStretch()

    def _load_values(self) -> None:
        cfg = self.config
        self._camera_index.setValue(cfg.camera_index)
        self._width.setValue(cfg.width)
        self._height.setValue(cfg.height)
        self._max_hands.setValue(cfg.max_hands)
        self._det_conf.setValue(cfg.min_detection_confidence)
        self._pres_conf.setValue(cfg.min_presence_confidence)
        self._track_conf.setValue(cfg.min_tracking_confidence)
        self._smoothing.setValue(cfg.smoothing_window)
        self._mirror_cb.setChecked(cfg.mirror)
        self._hud_cb.setChecked(cfg.show_hud)
        self._ema_alpha.setValue(cfg.ema_alpha)
        filter_map = {None: "None", "ema": "EMA", "one_euro": "One Euro"}
        self._landmark_filter.setCurrentText(filter_map.get(cfg.landmark_filter, "None"))
        self._ema_alpha.setEnabled(cfg.landmark_filter == "ema")
        self._output_dir.setText(str(cfg.output_dir))

    def _on_filter_changed(self, text: str) -> None:
        self._ema_alpha.setEnabled(text == "EMA")

    def _browse_output_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Output Directory")
        if path:
            self._output_dir.setText(path)

    def _apply(self) -> None:
        try:
            new_config = AppConfig(
                camera_index=self._camera_index.value(),
                width=self._width.value(),
                height=self._height.value(),
                max_hands=self._max_hands.value(),
                min_detection_confidence=self._det_conf.value(),
                min_presence_confidence=self._pres_conf.value(),
                min_tracking_confidence=self._track_conf.value(),
                smoothing_window=self._smoothing.value(),
                landmark_filter=(
                    None
                    if self._landmark_filter.currentText() == "None"
                    else self._landmark_filter.currentText().lower()
                ),
                ema_alpha=self._ema_alpha.value(),
                mirror=self._mirror_cb.isChecked(),
                show_hud=self._hud_cb.isChecked(),
                output_dir=Path(self._output_dir.text()),
                model_path=self.config.model_path,
                gesture_config=self.config.gesture_config,
                log_level=self.config.log_level,
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid settings", str(exc))
            return

        self.config = new_config
        self.config_applied.emit(new_config)
