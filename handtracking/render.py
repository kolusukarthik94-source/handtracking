"""OpenCV rendering for the skeleton, gesture labels, and HUD."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .gestures import Gesture
from .landmarks import FINGERTIPS, HAND_CONNECTIONS, Point
from .session import SessionStats

FONT = cv2.FONT_HERSHEY_DUPLEX
COLORS = {
    "Left": (255, 144, 30),
    "Right": (80, 220, 120),
    "Unknown": (200, 200, 200),
}
WHITE = (245, 245, 245)
MUTED = (185, 185, 185)
ACCENT = (90, 200, 255)
RECORDING = (60, 60, 230)


@dataclass(frozen=True, slots=True)
class HandVisual:
    """Everything needed to draw one detected hand."""

    landmarks: tuple[Point, ...]
    handedness: str
    score: float
    gesture: Gesture | str
    hand_id: str = ""


def _pixel(point: Point, width: int, height: int) -> tuple[int, int]:
    x = max(0, min(width - 1, int(point.x * width)))
    y = max(0, min(height - 1, int(point.y * height)))
    return x, y


def _panel(frame: np.ndarray, bounds: tuple[int, int, int, int], alpha: float = 0.58) -> None:
    x, y, width, height = bounds
    overlay = frame.copy()
    cv2.rectangle(overlay, (x, y), (x + width, y + height), (10, 10, 10), -1)
    cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, frame)
    cv2.rectangle(frame, (x, y), (x + width, y + height), (70, 70, 70), 1)


def _label(
    frame: np.ndarray,
    text: str,
    origin: tuple[int, int],
    color: tuple[int, int, int],
) -> None:
    x, y = origin
    scale = 0.64
    thickness = 2
    (text_width, text_height), baseline = cv2.getTextSize(text, FONT, scale, thickness)
    cv2.rectangle(
        frame,
        (x - 7, y - text_height - 8),
        (x + text_width + 7, y + baseline + 6),
        (16, 16, 16),
        -1,
    )
    cv2.putText(frame, text, (x, y), FONT, scale, color, thickness, cv2.LINE_AA)


def draw_hand(frame: np.ndarray, hand: HandVisual) -> None:
    """Draw one hand's skeleton, joints, and gesture label."""
    height, width = frame.shape[:2]
    points = [_pixel(point, width, height) for point in hand.landmarks]
    color = COLORS.get(hand.handedness, COLORS["Unknown"])

    for start, end in HAND_CONNECTIONS:
        cv2.line(frame, points[start], points[end], color, 3, cv2.LINE_AA)
    for index, point in enumerate(points):
        radius = 6 if index in FINGERTIPS else 4
        cv2.circle(frame, point, radius, WHITE, -1, cv2.LINE_AA)
        cv2.circle(frame, point, radius, color, 1, cv2.LINE_AA)

    gesture_text = hand.gesture.value if isinstance(hand.gesture, Gesture) else hand.gesture
    identity = f" #{hand.hand_id.rsplit('-', 1)[-1]}" if hand.hand_id else ""
    label = f"{hand.handedness}{identity} | {gesture_text} {hand.score:.0%}"
    x, y = points[0]
    _label(
        frame,
        label,
        (max(14, min(x - 80, width - 270)), max(32, y - 40)),
        color,
    )


def draw_hud(
    frame: np.ndarray,
    *,
    fps: float,
    hand_count: int,
    gestures: list[str],
    stats: SessionStats,
    recording: bool,
    recording_name: str | None = None,
    notice: str | None = None,
) -> None:
    """Draw the top-left status panel."""
    height, width = frame.shape[:2]
    panel_width = min(500, width - 24)
    panel_height = 154
    _panel(frame, (12, 12, panel_width, panel_height))

    cv2.putText(frame, "HandTrack", (28, 44), FONT, 0.86, WHITE, 2, cv2.LINE_AA)
    cv2.putText(
        frame,
        f"FPS {fps:5.1f}",
        (panel_width - 102, 44),
        FONT,
        0.62,
        ACCENT,
        2,
        cv2.LINE_AA,
    )

    unique_gestures = ", ".join(dict.fromkeys(gestures)) if gestures else "none"
    top = stats.top_gesture() or "none"
    lines = [
        f"Hands {hand_count}   Frames {stats.frames}   Max hands {stats.max_hands}",
        f"Gestures: {unique_gestures[:52]}",
        f"Top gesture: {top}   Session {stats.elapsed_seconds:5.1f}s",
    ]
    for offset, line in enumerate(lines, start=74):
        cv2.putText(frame, line, (28, offset), FONT, 0.54, MUTED, 1, cv2.LINE_AA)

    cv2.putText(
        frame,
        "H help   S screenshot   R record   M mirror   Q quit",
        (28, 149),
        FONT,
        0.44,
        (145, 145, 145),
        1,
        cv2.LINE_AA,
    )

    if recording:
        cv2.circle(frame, (panel_width - 34, 76), 7, RECORDING, -1, cv2.LINE_AA)
        name = recording_name or "recording"
        cv2.putText(
            frame,
            name,
            (28, 178),
            FONT,
            0.46,
            RECORDING,
            1,
            cv2.LINE_AA,
        )
    if notice:
        cv2.putText(frame, notice, (28, 178), FONT, 0.48, ACCENT, 1, cv2.LINE_AA)


def draw_help(frame: np.ndarray) -> None:
    """Draw the keyboard shortcut reference in the lower-left corner."""
    height, width = frame.shape[:2]
    panel_width = min(360, width - 24)
    panel_height = 190
    x = 12
    y = max(12, height - panel_height - 12)
    _panel(frame, (x, y, panel_width, panel_height), alpha=0.7)

    cv2.putText(frame, "Keyboard", (x + 16, y + 28), FONT, 0.62, WHITE, 2, cv2.LINE_AA)
    shortcuts = [
        ("Q / Esc", "quit"),
        ("S", "save screenshot"),
        ("R", "start / stop recording"),
        ("M", "toggle mirror"),
        ("H", "toggle this help"),
    ]
    for row, (key, action) in enumerate(shortcuts, start=1):
        line_y = y + 28 + row * 27
        cv2.putText(frame, key, (x + 16, line_y), FONT, 0.5, ACCENT, 1, cv2.LINE_AA)
        cv2.putText(frame, action, (x + 110, line_y), FONT, 0.5, MUTED, 1, cv2.LINE_AA)
