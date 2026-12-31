"""HandTrack Studio main window with sidebar navigation and page stack."""

from __future__ import annotations

import logging
import time

import numpy as np
from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..config import AppConfig
from .controller import StudioController
from .pages.about import AboutPage
from .pages.analytics import AnalyticsPage
from .pages.dashboard import DashboardPage
from .pages.gestures import GestureLaboratoryPage
from .pages.live_tracking import LiveTrackingPage
from .pages.recordings import RecordingsPage
from .pages.settings import SettingsPage
from .pages.visualization import VisualizationPage
from .themes.dark import DARK_THEME

logger = logging.getLogger(__name__)

NAV_ITEMS = [
    ("dashboard", "Dashboard", "\u2600"),
    ("live_tracking", "Live Tracking", "\u260e"),
    ("gestures", "Gesture Laboratory", "\u270d"),
    ("visualization", "3D Visualization", "\u25b2"),
    ("analytics", "Analytics", "\u2601"),
    ("recordings", "Recordings", "\u25b6"),
    ("settings", "Settings", "\u2699"),
    ("about", "About", "\u2139"),
]


class _NavButton(QPushButton):
    def __init__(self, key: str, label: str, icon: str, parent: QWidget | None = None) -> None:
        super().__init__(f"{icon}  {label}", parent)
        self._key = key
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)  # type: ignore[attr-defined]
        self.setMinimumHeight(44)
        self.setProperty("navButton", True)
        self.setStyleSheet(
            """
            QPushButton[navButton="true"] {
                text-align: left;
                padding: 10px 16px;
                font-size: 13px;
                color: #B0B0B0;
                border: none;
                background: transparent;
                border-left: 3px solid transparent;
            }
            QPushButton[navButton="true"]:checked {
                color: #4FD1C5;
                background: #1A1A1A;
                border-left: 3px solid #4FD1C5;
            }
            QPushButton[navButton="true"]:hover:!checked {
                color: #E0E0E0;
                background: #252525;
            }
            """
        )


class MainWindow(QMainWindow):
    """HandTrack Studio main application window."""

    def __init__(
        self,
        config: AppConfig,
        controller: StudioController,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.controller = controller
        self._current_frame: np.ndarray | None = None
        self._last_frame_time: float | None = None
        self._last_process_time: float = time.perf_counter()

        self.setWindowTitle("HandTrack Studio")
        self.resize(1280, 800)
        self.setStyleSheet(DARK_THEME)

        self._build_ui()
        self._connect_signals()

        # Status poller
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._poll_status)
        self._status_timer.start(200)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setObjectName("sidebar")
        sidebar.setStyleSheet(
            "QFrame#sidebar { background: #121212; border-right: 1px solid #2A2A2A; }"
        )
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 16, 0, 16)
        sidebar_layout.setSpacing(4)

        brand = QLabel("HandTrack Studio")
        brand.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        brand.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #4FD1C5; padding: 12px 8px;"
        )
        sidebar_layout.addWidget(brand)

        self._nav_buttons: dict[str, _NavButton] = {}
        for key, label, icon in NAV_ITEMS:
            btn = _NavButton(key, label, icon)
            btn.clicked.connect(lambda checked, k=key: self._navigate(k))
            self._nav_buttons[key] = btn
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()

        status = QLabel("Stopped")
        status.setObjectName("statusLabel")
        status.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        status.setStyleSheet(
            "font-size: 11px; color: #888888; padding: 8px; "
            "background: #1A1A1A; border-top: 1px solid #2A2A2A;"
        )
        self._status_label = status
        sidebar_layout.addWidget(status)

        layout.addWidget(sidebar)

        # Page stack
        self._stack = QStackedWidget()
        self._pages: dict[str, QWidget] = {}

        self._pages["dashboard"] = DashboardPage(self.controller)
        self._pages["live_tracking"] = LiveTrackingPage(self.controller)
        self._pages["gestures"] = GestureLaboratoryPage(self.controller)
        self._pages["visualization"] = VisualizationPage(self.controller)
        self._pages["analytics"] = AnalyticsPage(self.controller)
        self._pages["recordings"] = RecordingsPage(self.controller, self.config)
        self._pages["settings"] = SettingsPage(self.controller, self.config)
        self._pages["about"] = AboutPage(self.controller)

        for _key, page in self._pages.items():
            self._stack.addWidget(page)

        layout.addWidget(self._stack, stretch=1)

        self._navigate("dashboard")

    def _connect_signals(self) -> None:
        self.controller.status_changed.connect(self._on_status_changed)
        self.controller.frame_ready.connect(self._on_frame_ready)
        self.controller.recording_started.connect(self._on_recording_started)
        self.controller.recording_stopped.connect(self._on_recording_stopped)
        self.controller.screenshot_saved.connect(self._on_screenshot_saved)
        self.controller.error_occurred.connect(self._on_error)

        live = self._pages.get("live_tracking")
        if isinstance(live, LiveTrackingPage):
            live.start_requested.connect(self.controller.start_tracking)
            live.stop_requested.connect(self.controller.stop_tracking)
            live.mirror_toggled.connect(self.controller.toggle_mirror)
            live.hud_toggled.connect(self.controller.toggle_hud)
            live.help_toggled.connect(self.controller.toggle_help)
            live.screenshot_requested.connect(self._on_screenshot_requested)
            live.record_toggled.connect(self._on_record_toggled)
            live.config_changed.connect(self._on_config_changed)

        settings = self._pages.get("settings")
        if isinstance(settings, SettingsPage):
            settings.config_applied.connect(self._on_config_applied)

    @Slot(str)
    def _navigate(self, key: str) -> None:
        for k, btn in self._nav_buttons.items():
            btn.setChecked(k == key)
        page = self._pages.get(key)
        if page is not None:
            self._stack.setCurrentWidget(page)
            if hasattr(page, "on_show"):
                page.on_show()

    def _on_status_changed(self, status: str) -> None:
        self._status_label.setText(status.capitalize())

    @Slot(object)
    def _on_frame_ready(self, frame: np.ndarray) -> None:
        self._current_frame = frame
        now = time.perf_counter()
        fps = 0.0
        latency_ms = 0.0
        if self._last_frame_time is not None:
            fps = 1.0 / max(now - self._last_frame_time, 1e-6)
            latency_ms = (now - self._last_process_time) * 1000.0
        self._last_frame_time = now

        live = self._pages.get("live_tracking")
        if isinstance(live, LiveTrackingPage):
            live.update_frame(frame)

        analytics = self._pages.get("analytics")
        if isinstance(analytics, AnalyticsPage):
            hand_count = live.hand_count if isinstance(live, LiveTrackingPage) else 0
            analytics.update_metrics(fps, latency_ms, hand_count)

    @Slot(object)
    def _on_result_ready(self, result: object) -> None:
        live = self._pages.get("live_tracking")
        if isinstance(live, LiveTrackingPage):
            live.update_result(result)

        gestures_page = self._pages.get("gestures")
        if isinstance(gestures_page, GestureLaboratoryPage):
            gestures = getattr(result, "gestures", ())
            gesture_text = ", ".join(gestures) if gestures else "None"
            gestures_page.update_gesture(gesture_text)

    @Slot(str)
    def _on_recording_started(self, path: str) -> None:
        live = self._pages.get("live_tracking")
        if isinstance(live, LiveTrackingPage):
            live.set_recording(True)

    @Slot(str)
    def _on_recording_stopped(self, path: str) -> None:
        live = self._pages.get("live_tracking")
        if isinstance(live, LiveTrackingPage):
            live.set_recording(False)

    @Slot(str)
    def _on_screenshot_saved(self, path: str) -> None:
        logger.info("Screenshot saved: %s", path)

    def _on_record_toggled(self, recording: bool) -> None:
        if recording:
            self.controller.start_recording()
        else:
            self.controller.stop_recording()

    def _on_config_changed(self, config: AppConfig) -> None:
        self.controller.update_config(config)

    def _on_config_applied(self, config: AppConfig) -> None:
        self.config = config
        self.controller.update_config(config)

    @Slot(str)
    def _on_error(self, message: str) -> None:
        logger.error("GUI error: %s", message)

    def _on_screenshot_requested(self) -> None:
        if self._current_frame is not None:
            self.controller.take_screenshot(self._current_frame)

    def _poll_status(self) -> None:
        pass

    def closeEvent(self, event: QCloseEvent) -> None:
        self.controller.stop_tracking()
        super().closeEvent(event)
