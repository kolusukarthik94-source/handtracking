"""Session statistics used by the HUD and the final summary."""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass(slots=True)
class SessionStats:
    """Counters that describe the current run."""

    started_at: float = field(default_factory=time.monotonic)
    frames: int = 0
    max_hands: int = 0
    gesture_counts: Counter[str] = field(default_factory=Counter)

    def observe(self, hand_count: int, gestures: Iterable[str] = ()) -> None:
        self.frames += 1
        self.max_hands = max(self.max_hands, hand_count)
        self.gesture_counts.update(gestures)

    @property
    def elapsed_seconds(self) -> float:
        return max(0.0, time.monotonic() - self.started_at)

    def top_gesture(self) -> str | None:
        if not self.gesture_counts:
            return None
        return self.gesture_counts.most_common(1)[0][0]
