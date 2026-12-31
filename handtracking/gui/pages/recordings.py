"""Recordings page: screenshot and video gallery."""

from __future__ import annotations

from PySide6.QtWidgets import (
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


class RecordingsPage(BasePage):
    """Screenshot and video recording gallery."""

    def __init__(
        self, controller: StudioController, config: AppConfig, parent: QWidget | None = None
    ) -> None:
        super().__init__(controller, parent)
        self.config = config
        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Recordings")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        self._list = QListWidget()
        layout.addWidget(self._list)

        btn_layout = QHBoxLayout()
        self._refresh_btn = QPushButton("Refresh")
        self._refresh_btn.clicked.connect(self._refresh)
        self._open_btn = QPushButton("Open Output Directory")
        self._open_btn.clicked.connect(self._open_directory)
        btn_layout.addWidget(self._refresh_btn)
        btn_layout.addWidget(self._open_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        layout.addStretch()

    def _refresh(self) -> None:
        self._list.clear()
        output_dir = self.config.output_dir
        if not output_dir.exists():
            return
        for path in sorted(output_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if path.is_file() and path.suffix.lower() in (".png", ".mp4", ".jpg", ".jpeg"):
                size_kb = path.stat().st_size / 1024.0
                item = QListWidgetItem(f"{path.name}  ({size_kb:.1f} KiB)")
                self._list.addItem(item)

    def _open_directory(self) -> None:
        import os
        import subprocess
        import sys

        path = str(self.config.output_dir)
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
