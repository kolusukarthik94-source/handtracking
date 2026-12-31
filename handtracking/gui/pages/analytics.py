"""Analytics page: real-time charts and session summaries."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..controller import StudioController
from .base import BasePage


class AnalyticsPage(BasePage):
    """Session analytics and performance charts."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Analytics")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        placeholder = QWidget()
        placeholder.setObjectName("card")
        placeholder.setMinimumHeight(400)
        ph_layout = QVBoxLayout(placeholder)
        ph_layout.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]

        msg = QLabel(
            "Analytics\n\n"
            "Real-time charts and session summaries:\n"
            "• FPS history\n"
            "• Processing latency\n"
            "• Detected hand count\n"
            "• Gesture frequency\n"
            "• Gesture transitions\n"
            "• Session duration\n"
            "• CPU utilization\n"
            "• RAM consumption\n\n"
            "Bounded data buffers prevent uncontrolled memory growth. "
            "Optional CSV or JSON export is planned."
        )
        msg.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        msg.setStyleSheet("color: #888888; font-size: 14px; line-height: 1.6;")
        ph_layout.addWidget(msg)

        layout.addWidget(placeholder)
        layout.addStretch()
