"""Dark theme stylesheet for HandTrack Studio."""

DARK_THEME = """
QMainWindow {
    background: #121212;
    color: #E0E0E0;
}

QWidget {
    background: #121212;
    color: #E0E0E0;
    font-family: 'Segoe UI', 'Roboto', 'Helvetica Neue', Arial, sans-serif;
    font-size: 13px;
}

QLabel {
    color: #E0E0E0;
    background: transparent;
}

QFrame {
    background: #1A1A1A;
    border: 1px solid #2A2A2A;
    border-radius: 6px;
}

QPushButton {
    background: #252525;
    border: 1px solid #3A3A3A;
    border-radius: 6px;
    padding: 8px 16px;
    color: #E0E0E0;
    font-size: 13px;
    min-height: 36px;
}

QPushButton:hover {
    background: #2D2D2D;
    border-color: #4FD1C5;
}

QPushButton:pressed {
    background: #3A3A3A;
}

QPushButton:disabled {
    background: #1A1A1A;
    color: #666666;
    border-color: #2A2A2A;
}

QPushButton#primaryButton {
    background: #4FD1C5;
    color: #000000;
    border: none;
    font-weight: bold;
}

QPushButton#primaryButton:hover {
    background: #6FE6DB;
}

QPushButton#dangerButton {
    background: #FF5555;
    color: #FFFFFF;
    border: none;
}

QPushButton#dangerButton:hover {
    background: #FF7777;
}

QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
    background: #1A1A1A;
    border: 1px solid #3A3A3A;
    border-radius: 4px;
    padding: 6px 10px;
    color: #E0E0E0;
    min-height: 32px;
}

QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QLineEdit:hover {
    border-color: #4FD1C5;
}

QCheckBox {
    color: #E0E0E0;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    background: #1A1A1A;
    border: 1px solid #3A3A3A;
    border-radius: 4px;
}

QCheckBox::indicator:checked {
    background: #4FD1C5;
    border-color: #4FD1C5;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #2A2A2A;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    width: 16px;
    height: 16px;
    background: #4FD1C5;
    border-radius: 8px;
    margin: -5px 0;
}

QTextEdit, QPlainTextEdit {
    background: #1A1A1A;
    border: 1px solid #3A3A3A;
    border-radius: 4px;
    color: #E0E0E0;
    padding: 8px;
}

QScrollBar:vertical {
    background: #121212;
    width: 12px;
    border: none;
}

QScrollBar::handle:vertical {
    background: #3A3A3A;
    border-radius: 6px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #4A4A4A;
}

QTabWidget::pane {
    border: 1px solid #2A2A2A;
    background: #1A1A1A;
    border-radius: 6px;
}

QTabBar::tab {
    background: #252525;
    color: #B0B0B0;
    padding: 8px 16px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
}

QTabBar::tab:selected {
    background: #1A1A1A;
    color: #4FD1C5;
    border-bottom: 2px solid #4FD1C5;
}

QGroupBox {
    border: 1px solid #2A2A2A;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
    color: #B0B0B0;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #4FD1C5;
}

QStatusBar {
    background: #1A1A1A;
    color: #888888;
    border-top: 1px solid #2A2A2A;
}

QLabel#statusLabel {
    color: #888888;
    background: #1A1A1A;
}

QLabel#metricValue {
    color: #4FD1C5;
    font-size: 16px;
    font-weight: bold;
}

QLabel#metricLabel {
    color: #888888;
    font-size: 11px;
}

QFrame#card {
    background: #1A1A1A;
    border: 1px solid #2A2A2A;
    border-radius: 8px;
    padding: 16px;
}

QLabel#sectionTitle {
    color: #4FD1C5;
    font-size: 16px;
    font-weight: bold;
}
"""
