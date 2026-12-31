"""HandTrack Studio GUI entry point.

Launches the PySide6 desktop application. PySide6 is an optional dependency;
install with ``pip install -e ".[gui]"`` or ``pip install pyside6``.
"""

from __future__ import annotations

import logging

from ..config import build_config
from .controller import StudioController
from .main_window import MainWindow

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Launch HandTrack Studio and return a process exit code."""
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        logger.error("PySide6 is required for the GUI. Install it with: pip install -e '.[gui]'")
        return 1

    app = QApplication(argv)  # type: ignore[arg-type]
    app.setApplicationName("HandTrack Studio")

    config = build_config()
    controller = StudioController(config)
    window = MainWindow(config, controller)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
