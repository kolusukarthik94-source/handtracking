"""GUI tests for HandTrack Studio.

These tests verify that the GUI package imports correctly, the Qt application
can be created, and the main window/controller instantiate without a physical
display (using the offscreen platform).

They are skipped automatically when the optional GUI dependencies
(numpy and PySide6) are not installed, for example in the core CI test jobs.
"""

from __future__ import annotations

import os

import pytest

# Use the offscreen platform so GUI tests do not require a physical display.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("numpy")
pytest.importorskip("PySide6")

from handtracking.config import build_config  # noqa: E402
from handtracking.gui import available  # noqa: E402
from handtracking.gui.controller import StudioController  # noqa: E402
from handtracking.gui.main_window import MainWindow  # noqa: E402


def test_gui_available() -> None:
    """PySide6 is installed and importable."""
    assert available() is True


def test_qapplication_creatable() -> None:
    """A QApplication instance can be created in offscreen mode."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    assert app is not None


def test_controller_creation() -> None:
    """StudioController instantiates with default config."""
    config = build_config()
    controller = StudioController(config)
    assert controller is not None
    assert controller.is_tracking is False
    assert controller.is_recording is False


def test_main_window_creation() -> None:
    """MainWindow instantiates without crashing."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    config = build_config()
    controller = StudioController(config)
    window = MainWindow(config, controller)
    assert window is not None
    window.close()


def test_settings_page_maps_landmark_filter_values() -> None:
    """SettingsPage applies the config-valid landmark_filter identifiers."""
    from PySide6.QtWidgets import QApplication

    from handtracking.gui.pages.settings import SettingsPage

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    config = build_config()
    controller = StudioController(config)
    page = SettingsPage(controller, config)

    page._landmark_filter.setCurrentText("One Euro")
    page._apply()
    assert page.config.landmark_filter == "one_euro"

    page._landmark_filter.setCurrentText("EMA")
    page._apply()
    assert page.config.landmark_filter == "ema"

    page._landmark_filter.setCurrentText("None")
    page._apply()
    assert page.config.landmark_filter is None
