"""Application controller coordinating the GUI, worker thread, and configuration."""

from __future__ import annotations

import logging

import numpy as np
from PySide6.QtCore import QObject, Signal

from ..config import AppConfig, build_config
from .workers import TrackingWorker

logger = logging.getLogger(__name__)


class StudioController(QObject):
    """Coordinates the main window, tracking worker, and application configuration."""

    status_changed = Signal(str)
    tracking_started = Signal()
    tracking_stopped = Signal()
    recording_started = Signal(str)
    recording_stopped = Signal(str)
    screenshot_saved = Signal(str)
    error_occurred = Signal(str)
    frame_ready = Signal(object)
    result_ready = Signal(object)

    def __init__(self, config: AppConfig | None = None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.config = config or build_config()
        self._worker: TrackingWorker | None = None

    @property
    def is_tracking(self) -> bool:
        return self._worker is not None and self._worker.is_running

    @property
    def is_recording(self) -> bool:
        return self._worker is not None and self._worker.is_recording

    def start_tracking(self) -> None:
        """Start the background tracking worker."""
        if self.is_tracking:
            return
        self._worker = TrackingWorker(self.config)
        self._worker.signals.status_changed.connect(self._on_status_changed)
        self._worker.signals.camera_error.connect(self._on_camera_error)
        self._worker.signals.recording_started.connect(self.recording_started.emit)
        self._worker.signals.recording_stopped.connect(self.recording_stopped.emit)
        self._worker.signals.screenshot_saved.connect(self.screenshot_saved.emit)
        self._worker.signals.error.connect(self.error_occurred.emit)
        self._worker.signals.engine_restart_required.connect(self._on_engine_restart_required)
        self._worker.signals.frame_ready.connect(self.frame_ready.emit)
        self._worker.signals.result_ready.connect(self.result_ready.emit)
        self._worker.start()
        self.tracking_started.emit()
        self.status_changed.emit("tracking")

    def stop_tracking(self) -> None:
        """Stop the background tracking worker."""
        if self._worker is not None:
            self._worker.stop()
            self._worker.wait(5000)
            self._worker = None
        self.tracking_stopped.emit()
        self.status_changed.emit("stopped")

    def toggle_mirror(self) -> None:
        if self._worker is not None:
            self._worker.toggle_mirror()

    def toggle_hud(self) -> None:
        if self._worker is not None:
            self._worker.toggle_hud()

    def toggle_help(self) -> None:
        if self._worker is not None:
            self._worker.toggle_help()

    def start_recording(self) -> None:
        if self._worker is not None:
            self._worker.start_recording()

    def stop_recording(self) -> None:
        if self._worker is not None:
            self._worker.stop_recording()

    def take_screenshot(self, frame: np.ndarray) -> None:
        if self._worker is not None:
            self._worker.take_screenshot(frame)

    def update_config(self, config: AppConfig) -> None:
        """Update configuration and restart the worker if needed."""
        self.config = config
        was_tracking = self.is_tracking
        if was_tracking:
            self.stop_tracking()
        if was_tracking:
            self.start_tracking()

    def _on_status_changed(self, status: str) -> None:
        self.status_changed.emit(status)

    def _on_camera_error(self, message: str) -> None:
        self.error_occurred.emit(f"Camera error: {message}")
        self.stop_tracking()

    def _on_engine_restart_required(self) -> None:
        self.stop_tracking()
        self.start_tracking()
