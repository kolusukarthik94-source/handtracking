"""Live Tracking page: real-time camera preview with controls."""

from __future__ import annotations

import cv2
import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...config import AppConfig
from ..controller import StudioController
from .base import BasePage


class LiveTrackingPage(BasePage):
    """Primary screen: webcam preview, landmarks, gestures, and capture controls."""

    start_requested = Signal()
    stop_requested = Signal()
    mirror_toggled = Signal()
    hud_toggled = Signal()
    help_toggled = Signal()
    screenshot_requested = Signal()
    record_toggled = Signal(bool)
    config_changed = Signal(object)  # AppConfig

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._config: AppConfig | None = None
        self._recording = False
        self._hand_count = 0
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Preview area
        preview_frame = QWidget()
        preview_frame.setObjectName("card")
        preview_layout = QVBoxLayout(preview_frame)
        preview_layout.setContentsMargins(16, 16, 16, 16)

        self._preview = QLabel("Camera preview")
        self._preview.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        self._preview.setMinimumSize(640, 480)
        self._preview.setStyleSheet(
            "QLabel { background: #000000; border: 2px solid #2A2A2A; "
            "border-radius: 8px; color: #666666; }"
        )
        preview_layout.addWidget(self._preview)
        layout.addWidget(preview_frame, stretch=1)

        # Status bar
        status = QHBoxLayout()
        self._fps_label = QLabel("FPS: --")
        self._hands_label = QLabel("Hands: 0")
        self._gesture_label = QLabel("Gesture: --")
        self._latency_label = QLabel("Latency: -- ms")
        for lbl in (self._fps_label, self._hands_label, self._gesture_label, self._latency_label):
            lbl.setStyleSheet("color: #B0B0B0; padding: 4px 8px;")
            status.addWidget(lbl)
        status.addStretch()
        layout.addLayout(status)

        # Controls
        controls = QGridLayout()
        controls.setSpacing(10)

        self._start_btn = QPushButton("Start Tracking")
        self._start_btn.setObjectName("primaryButton")
        self._start_btn.clicked.connect(lambda: self.start_requested.emit())

        self._stop_btn = QPushButton("Stop Tracking")
        self._stop_btn.setObjectName("dangerButton")
        self._stop_btn.clicked.connect(lambda: self.stop_requested.emit())
        self._stop_btn.setEnabled(False)

        self._record_btn = QPushButton("Record")
        self._record_btn.setCheckable(True)
        self._record_btn.toggled.connect(lambda checked: self.record_toggled.emit(checked))

        self._screenshot_btn = QPushButton("Screenshot")
        self._screenshot_btn.clicked.connect(lambda: self.screenshot_requested.emit())

        self._mirror_cb = QCheckBox("Mirror")
        self._mirror_cb.setChecked(True)
        self._mirror_cb.toggled.connect(lambda checked: self.mirror_toggled.emit())

        self._hud_cb = QCheckBox("Show HUD")
        self._hud_cb.setChecked(True)
        self._hud_cb.toggled.connect(lambda checked: self.hud_toggled.emit())

        self._help_cb = QCheckBox("Show Help")
        self._help_cb.toggled.connect(lambda checked: self.help_toggled.emit())

        controls.addWidget(self._start_btn, 0, 0)
        controls.addWidget(self._stop_btn, 0, 1)
        controls.addWidget(self._record_btn, 0, 2)
        controls.addWidget(self._screenshot_btn, 0, 3)
        controls.addWidget(self._mirror_cb, 1, 0)
        controls.addWidget(self._hud_cb, 1, 1)
        controls.addWidget(self._help_cb, 1, 2)

        layout.addLayout(controls)

        # Wire up controller signals
        self.controller.tracking_started.connect(self._on_tracking_started)
        self.controller.tracking_stopped.connect(self._on_tracking_stopped)
        self.controller.recording_started.connect(self._on_recording_started)
        self.controller.recording_stopped.connect(self._on_recording_stopped)

    def update_frame(self, frame: np.ndarray) -> None:
        """Display a BGR frame in the preview label."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        scaled = pixmap.scaled(
            self._preview.size(),
            Qt.KeepAspectRatio,  # type: ignore[attr-defined]
            Qt.SmoothTransformation,  # type: ignore[attr-defined]
        )
        self._preview.setPixmap(scaled)

    def update_result(self, result: object) -> None:
        """Update status labels from a FrameResult."""
        hand_count = getattr(result, "hand_count", 0)
        self._hand_count = hand_count
        gestures = getattr(result, "gestures", ())
        self._hands_label.setText(f"Hands: {hand_count}")
        gesture_text = ", ".join(gestures) if gestures else "--"
        self._gesture_label.setText(f"Gesture: {gesture_text}")

    @property
    def hand_count(self) -> int:
        return self._hand_count

    def set_recording(self, recording: bool) -> None:
        self._recording = recording
        self._record_btn.setChecked(recording)
        self._record_btn.setText("Stop" if recording else "Record")

    def _on_tracking_started(self) -> None:
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._record_btn.setEnabled(True)

    def _on_tracking_stopped(self) -> None:
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._record_btn.setEnabled(False)
        self._record_btn.setChecked(False)
        self._record_btn.setText("Record")
        self._preview.clear()
        self._preview.setText("Camera preview")

    def _on_recording_started(self, path: str) -> None:
        self._recording = True
        self._record_btn.setChecked(True)
        self._record_btn.setText("Stop")

    def _on_recording_stopped(self, path: str) -> None:
        self._recording = False
        self._record_btn.setChecked(False)
        self._record_btn.setText("Record")
