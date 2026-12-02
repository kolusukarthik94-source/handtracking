from __future__ import annotations

from handtracking.session import SessionStats


def test_session_accumulates_counts() -> None:
    stats = SessionStats()
    stats.observe(2, ["Fist", "Peace"])
    stats.observe(1, ["Fist"])
    stats.observe(0)
    assert stats.frames == 3
    assert stats.max_hands == 2
    assert stats.gesture_counts["Fist"] == 2
    assert stats.top_gesture() == "Fist"
    assert stats.elapsed_seconds >= 0.0


def test_session_without_gestures() -> None:
    stats = SessionStats()
    stats.observe(0)
    assert stats.top_gesture() is None
