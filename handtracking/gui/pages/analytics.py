"""Analytics page: real-time charts and session summaries."""

from __future__ import annotations

from collections import deque

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from ..controller import StudioController
from .base import BasePage

MAX_SAMPLES = 120  # ~2 minutes at 1 sample/sec


class _Sparkline(QWidget):
    """A lightweight sparkline chart for a single metric."""

    def __init__(self, label: str, color: QColor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._label = label
        self._color = color
        self._values: deque[float] = deque(maxlen=MAX_SAMPLES)
        self._min = 0.0
        self._max = 1.0
        self.setMinimumHeight(120)
        self.setMinimumWidth(200)

    def add_value(self, value: float) -> None:
        self._values.append(value)
        if self._values:
            self._min = min(self._values)
            self._max = max(self._values)
        self.update()

    def reset(self) -> None:
        self._values.clear()
        self.update()

    def paintEvent(self, event: object) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(20, 10, -10, -30)

        if not self._values:
            painter.setPen(QColor("#666666"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No data")
            return

        # Draw axis labels
        painter.setPen(QColor("#888888"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(5, 20, f"{self._max:.1f}")
        painter.drawText(5, rect.height() + 25, f"{self._min:.1f}")

        # Draw line
        pen = QPen(self._color)
        pen.setWidth(2)
        painter.setPen(pen)

        points = []
        n = len(self._values)
        if n < 2:
            return
        for i, value in enumerate(self._values):
            x = rect.left() + (i / (n - 1)) * rect.width()
            if self._max > self._min:
                y = rect.bottom() - ((value - self._min) / (self._max - self._min)) * rect.height()
            else:
                y = rect.center().y()
            points.append((x, y))

        for i in range(len(points) - 1):
            painter.drawLine(
                int(points[i][0]), int(points[i][1]), int(points[i + 1][0]), int(points[i + 1][1])
            )

        # Draw current value label
        painter.setPen(self._color)
        painter.drawText(rect.right() - 60, rect.top() - 5, f"{self._values[-1]:.1f}")


class AnalyticsPage(BasePage):
    """Session analytics and performance charts."""

    def __init__(self, controller: StudioController, parent: QWidget | None = None) -> None:
        super().__init__(controller, parent)
        self._fps_chart: _Sparkline | None = None
        self._latency_chart: _Sparkline | None = None
        self._hands_chart: _Sparkline | None = None
        self._fps_label: QLabel | None = None
        self._latency_label: QLabel | None = None
        self._hands_label: QLabel | None = None
        self._duration_label: QLabel | None = None
        self._build_ui()

        # Update timer for metrics polling
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll_metrics)
        self._timer.start(500)

    def update_metrics(self, fps: float, latency_ms: float, hand_count: int) -> None:
        """Update all charts with new metric samples."""
        if self._fps_label:
            self._fps_label.setText(f"FPS: {fps:.1f}")
        if self._latency_label:
            self._latency_label.setText(f"Latency: {latency_ms:.1f} ms")
        if self._hands_label:
            self._hands_label.setText(f"Hands: {hand_count}")
        if self._fps_chart:
            self._fps_chart.add_value(fps)
        if self._latency_chart:
            self._latency_chart.add_value(latency_ms)
        if self._hands_chart:
            self._hands_chart.add_value(float(hand_count))

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Analytics")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        # Metrics summary row
        summary = QGridLayout()
        summary.setSpacing(12)

        self._fps_label = QLabel("FPS: --")
        self._fps_label.setObjectName("metricValue")
        self._latency_label = QLabel("Latency: -- ms")
        self._latency_label.setObjectName("metricValue")
        self._hands_label = QLabel("Hands: 0")
        self._hands_label.setObjectName("metricValue")
        self._duration_label = QLabel("Duration: 0.0s")
        self._duration_label.setObjectName("metricValue")

        for lbl in (self._fps_label, self._latency_label, self._hands_label, self._duration_label):
            lbl.setStyleSheet("color: #4FD1C5; font-size: 16px; font-weight: bold;")

        summary.addWidget(self._metric_card("FPS", self._fps_label), 0, 0)
        summary.addWidget(self._metric_card("Latency", self._latency_label), 0, 1)
        summary.addWidget(self._metric_card("Hands", self._hands_label), 0, 2)
        summary.addWidget(self._metric_card("Duration", self._duration_label), 0, 3)

        layout.addLayout(summary)

        # Charts
        charts = QGridLayout()
        charts.setSpacing(12)

        self._fps_chart = _Sparkline("FPS", QColor("#4FD1C5"))
        self._latency_chart = _Sparkline("Latency (ms)", QColor("#FF8C42"))
        self._hands_chart = _Sparkline("Hand Count", QColor("#8B5CF6"))

        charts.addWidget(self._fps_chart, 0, 0)
        charts.addWidget(self._latency_chart, 0, 1)
        charts.addWidget(self._hands_chart, 1, 0)

        layout.addLayout(charts)

        # Notes
        note = QLabel(
            "Charts show the most recent 120 samples (~2 minutes at 1 sample/sec). "
            "All values come from actual application state."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #888888; font-size: 12px; font-style: italic;")
        layout.addWidget(note)

        layout.addStretch()

    def _metric_card(self, label: str, value_label: QLabel) -> QWidget:
        card = QWidget()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(4)

        name = QLabel(label)
        name.setStyleSheet("color: #B0B0B0; font-size: 11px;")
        card_layout.addWidget(name)
        card_layout.addWidget(value_label)
        return card

    def _poll_metrics(self) -> None:
        pass

    def on_show(self) -> None:
        if self._fps_chart:
            self._fps_chart.reset()
        if self._latency_chart:
            self._latency_chart.reset()
        if self._hands_chart:
            self._hands_chart.reset()
