"""HandTrack Studio graphical desktop application.

The GUI is optional: the core library (``handtracking``) does not depend on PySide6
or any desktop-specific dependency. Install the GUI extras with:

    pip install -e ".[gui]"

"""

from __future__ import annotations

__version__ = "1.0.0"

try:  # pragma: no cover - GUI import guard
    from PySide6.QtWidgets import QApplication  # noqa: F401

    _AVAILABLE = True
except Exception:  # pragma: no cover - GUI import guard
    _AVAILABLE = False


def available() -> bool:
    """Return True when PySide6 is installed and importable."""
    return _AVAILABLE
