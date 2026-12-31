"""Dashboard page: overview, camera status, session stats, quick actions."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..controller import StudioController
from .base import BasePage


class DashboardPage(BasePage):
    """Application overview with status cards and quick actions."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Dashboard")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        # Status cards row
        cards = QGridLayout()
        cards.setSpacing(12)

        self._camera_card = self._stat_card("Camera", "Disconnected", "#888888")
        self._model_card = self._stat_card("Model", "Not loaded", "#888888")
        self._tracking_card = self._stat_card("Tracking", "Stopped", "#888888")
        self._hands_card = self._stat_card("Hands", "0", "#888888")

        cards.addWidget(self._camera_card, 0, 0)
        cards.addWidget(self._model_card, 0, 1)
        cards.addWidget(self._tracking_card, 0, 2)
        cards.addWidget(self._hands_card, 0, 3)

        layout.addLayout(cards)

        # Session stats
        stats_group = QWidget()
        stats_layout = QVBoxLayout(stats_group)
        stats_layout.setContentsMargins(0, 0, 0, 0)

        stats_title = QLabel("Session Statistics")
        stats_title.setObjectName("sectionTitle")
        stats_layout.addWidget(stats_title)

        self._frames_label = QLabel("Frames: 0")
        self._duration_label = QLabel("Duration: 0.0s")
        self._top_gesture_label = QLabel("Top gesture: none")
        stats_layout.addWidget(self._frames_label)
        stats_layout.addWidget(self._duration_label)
        stats_layout.addWidget(self._top_gesture_label)

        layout.addWidget(stats_group)

        # Quick actions
        actions_title = QLabel("Quick Actions")
        actions_title.setObjectName("sectionTitle")
        layout.addWidget(actions_title)

        actions = QHBoxLayout()
        self._start_btn = QPushButton("Start Tracking")
        self._start_btn.setObjectName("primaryButton")
        self._start_btn.clicked.connect(self.controller.start_tracking)
        self._stop_btn = QPushButton("Stop Tracking")
        self._stop_btn.setObjectName("dangerButton")
        self._stop_btn.clicked.connect(self.controller.stop_tracking)
        self._stop_btn.setEnabled(False)
        actions.addWidget(self._start_btn)
        actions.addWidget(self._stop_btn)
        actions.addStretch()
        layout.addLayout(actions)

        layout.addStretch()

        self.controller.status_changed.connect(self._on_status_changed)
        self.controller.tracking_started.connect(self._on_tracking_started)
        self.controller.tracking_stopped.connect(self._on_tracking_stopped)

    def _stat_card(self, label: str, value: str, color: str) -> QWidget:
        card = QWidget()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(4)

        name = QLabel(label)
        name.setObjectName("metricLabel")
        val = QLabel(value)
        val.setObjectName("metricValue")
        val.setStyleSheet(f"color: {color};")

        card_layout.addWidget(name)
        card_layout.addWidget(val)
        card._value_label = val  # type: ignore[attr-defined]
        card._color = color  # type: ignore[attr-defined]
        return card

    def _update_card(self, card: QWidget, value: str, color: str) -> None:
        val = card._value_label  # type: ignore[attr-defined]
        val.setText(value)
        val.setStyleSheet(f"color: {color};")

    def _on_status_changed(self, status: str) -> None:
        if status == "tracking":
            self._update_card(self._tracking_card, "Active", "#4FD1C5")
            self._start_btn.setEnabled(False)
            self._stop_btn.setEnabled(True)
        elif status == "stopped":
            self._update_card(self._tracking_card, "Stopped", "#888888")
            self._start_btn.setEnabled(True)
            self._stop_btn.setEnabled(False)

    def _on_tracking_started(self) -> None:
        self._update_card(self._camera_card, "Connected", "#4FD1C5")
        self._update_card(self._model_card, "Loaded", "#4FD1C5")
        self._update_card(self._tracking_card, "Active", "#4FD1C5")
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)

    def _on_tracking_stopped(self) -> None:
        self._update_card(self._camera_card, "Disconnected", "#888888")
        self._update_card(self._model_card, "Not loaded", "#888888")
        self._update_card(self._tracking_card, "Stopped", "#888888")
        self._update_card(self._hands_card, "0", "#888888")
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
