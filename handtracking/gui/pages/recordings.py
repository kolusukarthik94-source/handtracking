"""Recordings page: screenshot and video gallery with previews and metadata."""

from __future__ import annotations

import os
import subprocess  # nosec B404 - only used to launch the system file manager
import sys
from datetime import datetime

from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...config import AppConfig
from ..controller import StudioController
from .base import BasePage


class RecordingsPage(BasePage):
    """Screenshot and video recording gallery with file details."""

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

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["File", "Type", "Size", "Created"])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)  # type: ignore[attr-defined]
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)  # type: ignore[attr-defined]
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)  # type: ignore[attr-defined]
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)  # type: ignore[attr-defined]
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self._table)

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
        self._table.setRowCount(0)
        output_dir = self.config.output_dir
        if not output_dir.exists():
            return

        files = [
            p
            for p in output_dir.iterdir()
            if p.is_file() and p.suffix.lower() in (".png", ".mp4", ".jpg", ".jpeg")
        ]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        for path in files:
            row = self._table.rowCount()
            self._table.insertRow(row)

            stat = path.stat()
            created = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            size_kb = stat.st_size / 1024.0
            size_str = f"{size_kb:.1f} KiB" if size_kb < 1024 else f"{size_kb / 1024:.1f} MiB"
            file_type = "Video" if path.suffix.lower() == ".mp4" else "Image"

            self._table.setItem(row, 0, QTableWidgetItem(path.name))
            self._table.setItem(row, 1, QTableWidgetItem(file_type))
            self._table.setItem(row, 2, QTableWidgetItem(size_str))
            self._table.setItem(row, 3, QTableWidgetItem(created))

    def _open_directory(self) -> None:
        path = str(self.config.output_dir)
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore[attr-defined]  # nosec B606 - fixed Windows shell API, local path only
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])  # nosec - fixed system executable, local path only
            else:
                subprocess.Popen(["xdg-open", path])  # nosec - fixed system executable, local path only
        except OSError as exc:
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.warning(self, "Cannot open directory", str(exc))
