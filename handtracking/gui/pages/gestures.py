"""Gesture Laboratory page: supported gestures reference and custom rule management."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...config import AppConfig
from ..controller import StudioController
from .base import BasePage


class GestureLaboratoryPage(BasePage):
    """Gesture reference, current state, and custom rule management."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._config: AppConfig | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Gesture Laboratory")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        ref_label = QLabel("Supported gestures (rule-based, deterministic):")
        ref_label.setStyleSheet("color: #B0B0B0; font-size: 12px;")
        layout.addWidget(ref_label)

        self._gesture_list = QListWidget()
        gestures = [
            ("Open palm", "All four fingers extended"),
            ("Fist", "All four fingers curled, thumb not raised"),
            ("Peace", "Index and middle extended, ring and pinky curled"),
            ("Pointing", "Index extended, other fingers curled"),
            ("Thumbs up", "Thumb extended upward, other fingers curled"),
            ("Pinch", "Thumb tip close to index tip"),
            ("OK", "Pinch with middle, ring, and pinky extended"),
            ("Unknown", "Any shape that does not match the rules"),
        ]
        for name, desc in gestures:
            item = QListWidgetItem(f"{name} — {desc}")
            self._gesture_list.addItem(item)
        layout.addWidget(self._gesture_list)

        state_label = QLabel("Current recognized gesture:")
        state_label.setStyleSheet("color: #B0B0B0; font-size: 12px; margin-top: 12px;")
        layout.addWidget(state_label)

        self._current_gesture = QLabel("None")
        self._current_gesture.setStyleSheet("color: #4FD1C5; font-size: 18px; font-weight: bold;")
        layout.addWidget(self._current_gesture)

        custom_label = QLabel("Custom gesture definitions:")
        custom_label.setStyleSheet("color: #B0B0B0; font-size: 12px; margin-top: 20px;")
        layout.addWidget(custom_label)

        custom_desc = QLabel(
            "Load custom gestures from a validated JSON configuration file. "
            "Rules are evaluated in declaration order; the first matching rule wins. "
            "See examples/custom_gestures.json for the file format."
        )
        custom_desc.setWordWrap(True)
        custom_desc.setStyleSheet("color: #888888; font-size: 12px;")
        layout.addWidget(custom_desc)

        btn_layout = QHBoxLayout()
        self._load_btn = QPushButton("Load Custom Gestures JSON")
        self._load_btn.clicked.connect(self._load_custom)
        btn_layout.addWidget(self._load_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        layout.addStretch()

    def update_gesture(self, gesture: str) -> None:
        """Update the current recognized gesture display."""
        self._current_gesture.setText(gesture)
        if gesture and gesture != "None":
            self._current_gesture.setStyleSheet(
                "color: #4FD1C5; font-size: 18px; font-weight: bold;"
            )
        else:
            self._current_gesture.setStyleSheet(
                "color: #888888; font-size: 18px; font-weight: bold;"
            )

    def _load_custom(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Gesture Configuration JSON", "", "JSON Files (*.json)"
        )
        if path:
            from ..gestures import GestureEngine

            try:
                engine = GestureEngine.from_json(path)
                self._current_gesture.setText(
                    f"Loaded {len(engine.rules)} custom rules from {Path(path).name}"
                )
                self._current_gesture.setStyleSheet(
                    "color: #4FD1C5; font-size: 14px; font-weight: bold;"
                )
            except Exception as exc:  # pragma: no cover - user file error
                self._current_gesture.setText(f"Error: {exc}")
                self._current_gesture.setStyleSheet(
                    "color: #FF5555; font-size: 14px; font-weight: bold;"
                )
