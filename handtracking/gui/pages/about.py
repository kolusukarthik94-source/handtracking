"""About and Documentation page."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .. import __version__
from ..controller import StudioController
from .base import BasePage


class AboutPage(BasePage):
    """About dialog with version, license, and acknowledgments."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("About HandTrack Studio")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        version = QLabel(f"Version {__version__}")
        version.setStyleSheet("color: #888888; font-size: 12px;")
        layout.addWidget(version)

        desc = QLabel(
            "HandTrack Studio is a professional desktop application for real-time "
            "hand tracking, gesture recognition, and computer vision analytics.\n\n"
            "Built with Python, MediaPipe, OpenCV, and PySide6.\n\n"
            "HandTrack Core provides a modular Python library for hand landmark "
            "detection, gesture classification, and developer integrations.\n\n"
            "License: MIT\n"
            "Repository: https://github.com/kolusukarthik94-source/handtracking"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #B0B0B0; font-size: 13px; line-height: 1.6;")
        layout.addWidget(desc)

        layout.addStretch()
