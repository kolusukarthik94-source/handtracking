"""Base page class for HandTrack Studio pages."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from ..controller import StudioController


class BasePage(QWidget):
    """Base class for all studio pages."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller

    def on_show(self) -> None:
        """Called when the page becomes visible."""
        pass
