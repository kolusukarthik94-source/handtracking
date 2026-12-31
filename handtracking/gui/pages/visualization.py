"""3D Visualization page: rotatable hand skeleton placeholder."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..controller import StudioController
from .base import BasePage


class VisualizationPage(BasePage):
    """3D hand landmark visualization (stub: OpenGL integration planned)."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("3D Visualization")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        placeholder = QWidget()
        placeholder.setObjectName("card")
        placeholder.setMinimumHeight(400)
        ph_layout = QVBoxLayout(placeholder)
        ph_layout.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]

        msg = QLabel(
            "3D landmark visualization\n\n"
            "Rotatable hand skeleton, all 21 landmarks, joint connections, "
            "and estimated spatial coordinates.\n\n"
            "Note: PyOpenGL-based 3D rendering is planned as an optional feature. "
            "This panel is reserved for that integration."
        )
        msg.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        msg.setStyleSheet("color: #888888; font-size: 14px; line-height: 1.6;")
        ph_layout.addWidget(msg)

        layout.addWidget(placeholder)

        note = QLabel(
            "Normalized image coordinates, estimated relative depth, and world-landmark "
            "estimates are distinguished clearly. No calibrated real-world position is "
            "claimed without camera calibration."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #666666; font-size: 12px; font-style: italic;")
        layout.addWidget(note)

        layout.addStretch()
