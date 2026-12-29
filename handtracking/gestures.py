"""Transparent rule-based gesture recognition with temporal smoothing.

The rule engine is data-driven: the built-in gestures are expressed as ordered
``GestureRule`` objects, and custom rule sets can be loaded from validated JSON with
``GestureEngine.from_json``.
"""

from __future__ import annotations

import json
from collections import Counter, deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Generic, Literal, TypeVar, cast

from .landmarks import Point, finger_states, pinch_ratio, thumb_points_up

PINCH_THRESHOLD = 0.35
CONFIG_VERSION = 1

FingerRequirement = Literal["extended", "folded", "any"]
FINGER_NAMES: tuple[str, ...] = ("thumb", "index", "middle", "ring", "pinky")
FINGER_REQUIREMENTS: frozenset[str] = frozenset({"extended", "folded", "any"})

_TOP_LEVEL_KEYS = frozenset({"version", "pinch_threshold", "unknown_label", "gestures"})
_RULE_KEYS = frozenset({"name", "thumb", "index", "middle", "ring", "pinky", "pinch", "thumb_up"})
_REQUIRED_RULE_KEYS = frozenset({"name"})


class Gesture(str, Enum):
    """Gestures recognized by the built-in rule engine."""

    FIST = "Fist"
    OPEN_PALM = "Open palm"
    PEACE = "Peace"
    POINTING = "Pointing"
    THUMBS_UP = "Thumbs up"
    PINCH = "Pinch"
    OK = "OK"
    UNKNOWN = "Unknown"


class GestureConfigError(ValueError):
    """Raised when gesture definitions or configuration files are invalid."""


def _validate_rule_name(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GestureConfigError("gesture rule name must be a non-empty string")
    return value.strip()


def _validate_finger_requirement(value: object, *, field: str) -> FingerRequirement:
    if not isinstance(value, str) or value not in FINGER_REQUIREMENTS:
        raise GestureConfigError(f"{field} must be one of: extended, folded, any")
    return cast(FingerRequirement, value)


@dataclass(frozen=True, slots=True)
class GestureRule:
    """One declarative gesture rule; rules are evaluated in declaration order.

    Finger constraints are ``"extended"``, ``"folded"`` or ``"any"`` (default).
    ``pinch`` and ``thumb_up`` optionally require the corresponding feature to be
    true or false. Every rule must constrain at least one feature.
    """

    name: str
    thumb: FingerRequirement = "any"
    index: FingerRequirement = "any"
    middle: FingerRequirement = "any"
    ring: FingerRequirement = "any"
    pinky: FingerRequirement = "any"
    pinch: bool | None = None
    thumb_up: bool | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _validate_rule_name(self.name))
        requirements: tuple[tuple[str, object], ...] = (
            ("thumb", self.thumb),
            ("index", self.index),
            ("middle", self.middle),
            ("ring", self.ring),
            ("pinky", self.pinky),
        )
        for field, value in requirements:
            _validate_finger_requirement(value, field=field)
        if self.pinch is not None and not isinstance(self.pinch, bool):
            raise GestureConfigError("pinch must be true, false, or omitted")
        if self.thumb_up is not None and not isinstance(self.thumb_up, bool):
            raise GestureConfigError("thumb_up must be true, false, or omitted")
        if not self.has_conditions():
            raise GestureConfigError(
                f"gesture rule '{self.name}' must define at least one condition"
            )

    def has_conditions(self) -> bool:
        """Return whether the rule constrains at least one hand feature."""
        fingers: tuple[FingerRequirement, ...] = (
            self.thumb,
            self.index,
            self.middle,
            self.ring,
            self.pinky,
        )
        return (
            any(requirement != "any" for requirement in fingers)
            or self.pinch is not None
            or self.thumb_up is not None
        )

    def matches(
        self,
        states: Mapping[str, bool],
        *,
        pinching: bool,
        thumb_pointing_up: bool,
    ) -> bool:
        """Return whether extracted hand features satisfy this rule."""
        fingers: tuple[tuple[str, FingerRequirement], ...] = (
            ("thumb", self.thumb),
            ("index", self.index),
            ("middle", self.middle),
            ("ring", self.ring),
            ("pinky", self.pinky),
        )
        for finger, requirement in fingers:
            if requirement == "extended" and not states[finger]:
                return False
            if requirement == "folded" and states[finger]:
                return False
        if self.pinch is not None and pinching != self.pinch:
            return False
        return not (self.thumb_up is not None and thumb_pointing_up != self.thumb_up)


def default_rules() -> tuple[GestureRule, ...]:
    """Return the built-in rule set in the order used by ``classify_gesture``."""
    return (
        GestureRule(
            name=Gesture.OK.value,
            middle="extended",
            ring="extended",
            pinky="extended",
            pinch=True,
        ),
        GestureRule(name=Gesture.PINCH.value, pinch=True),
        GestureRule(
            name=Gesture.OPEN_PALM.value,
            index="extended",
            middle="extended",
            ring="extended",
            pinky="extended",
        ),
        GestureRule(
            name=Gesture.THUMBS_UP.value,
            thumb="extended",
            index="folded",
            middle="folded",
            ring="folded",
            pinky="folded",
            thumb_up=True,
        ),
        GestureRule(
            name=Gesture.FIST.value,
            index="folded",
            middle="folded",
            ring="folded",
            pinky="folded",
        ),
        GestureRule(
            name=Gesture.PEACE.value,
            index="extended",
            middle="extended",
            ring="folded",
            pinky="folded",
        ),
        GestureRule(
            name=Gesture.POINTING.value,
            index="extended",
            middle="folded",
            ring="folded",
            pinky="folded",
        ),
    )


@dataclass(frozen=True, slots=True)
class GesturePrediction:
    """Result of classifying one hand; ``label`` may be the unknown fallback."""

    label: str


class GestureEngine:
    """Ordered rule-based gesture classifier with validated configuration."""

    def __init__(
        self,
        rules: Sequence[GestureRule] | None = None,
        *,
        unknown_label: str = Gesture.UNKNOWN.value,
        pinch_threshold: float = PINCH_THRESHOLD,
    ) -> None:
        selected = tuple(default_rules() if rules is None else rules)
        if not selected:
            raise GestureConfigError("at least one gesture rule is required")
        if not isinstance(unknown_label, str) or not unknown_label.strip():
            raise GestureConfigError("unknown_label must be a non-empty string")
        unknown = unknown_label.strip()
        if isinstance(pinch_threshold, bool) or not isinstance(pinch_threshold, (int, float)):
            raise GestureConfigError("pinch_threshold must be a number")
        threshold = float(pinch_threshold)
        if not 0.0 < threshold <= 1.0:
            raise GestureConfigError("pinch_threshold must be greater than 0 and at most 1")
        seen: set[str] = set()
        for rule in selected:
            if not isinstance(rule, GestureRule):
                raise GestureConfigError("rules must be GestureRule instances")
            if rule.name in seen:
                raise GestureConfigError(f"duplicate gesture rule name: {rule.name}")
            if rule.name == unknown:
                raise GestureConfigError("gesture rule name must differ from unknown_label")
            seen.add(rule.name)
        self._rules = selected
        self._unknown_label = unknown
        self._pinch_threshold = threshold

    @classmethod
    def default(cls) -> GestureEngine:
        """Return an engine configured with the built-in gestures."""
        return cls()

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> GestureEngine:
        """Build an engine from a parsed JSON-style configuration mapping."""
        if not isinstance(data, Mapping):
            raise GestureConfigError("gesture configuration must be a JSON object")
        unknown_keys = set(data) - _TOP_LEVEL_KEYS
        if unknown_keys:
            names = ", ".join(sorted(str(key) for key in unknown_keys))
            raise GestureConfigError(f"unknown top-level keys: {names}")

        version = data.get("version", CONFIG_VERSION)
        if type(version) is not int or version != CONFIG_VERSION:
            raise GestureConfigError(
                f"unsupported gesture config version; expected {CONFIG_VERSION}"
            )

        raw_threshold = data.get("pinch_threshold", PINCH_THRESHOLD)
        if isinstance(raw_threshold, bool) or not isinstance(raw_threshold, (int, float)):
            raise GestureConfigError("pinch_threshold must be a number")
        raw_unknown = data.get("unknown_label", Gesture.UNKNOWN.value)
        if not isinstance(raw_unknown, str):
            raise GestureConfigError("unknown_label must be a non-empty string")

        raw_gestures = data.get("gestures")
        if not isinstance(raw_gestures, list) or not raw_gestures:
            raise GestureConfigError("gestures must be a non-empty list")
        rules = [_parse_rule(raw_rule, index) for index, raw_rule in enumerate(raw_gestures)]
        return cls(
            rules,
            unknown_label=raw_unknown,
            pinch_threshold=float(raw_threshold),
        )

    @classmethod
    def from_json(cls, path: str | Path) -> GestureEngine:
        """Load an engine from a JSON configuration file."""
        config_path = Path(path)
        try:
            raw_text = config_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise GestureConfigError(f"could not read gesture config {config_path}: {exc}") from exc
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise GestureConfigError(
                f"invalid JSON in gesture config {config_path}: {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise GestureConfigError("gesture configuration must be a JSON object")
        return cls.from_dict(data)

    @property
    def rules(self) -> tuple[GestureRule, ...]:
        return self._rules

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(rule.name for rule in self._rules)

    @property
    def unknown_label(self) -> str:
        return self._unknown_label

    @property
    def pinch_threshold(self) -> float:
        return self._pinch_threshold

    def predict(self, points: Sequence[Point]) -> GesturePrediction:
        """Classify one hand from its 21 normalized landmarks."""
        if len(points) < 21:
            raise ValueError("expected 21 hand landmarks")
        states = finger_states(points)
        pinching = pinch_ratio(points) < self._pinch_threshold
        thumb_pointing_up = thumb_points_up(points)
        for rule in self._rules:
            if rule.matches(
                states,
                pinching=pinching,
                thumb_pointing_up=thumb_pointing_up,
            ):
                return GesturePrediction(rule.name)
        return GesturePrediction(self._unknown_label)


def _parse_rule(raw: object, index: int) -> GestureRule:
    if not isinstance(raw, Mapping):
        raise GestureConfigError(f"gestures[{index}] must be an object")
    keys = set(raw)
    if _REQUIRED_RULE_KEYS - keys:
        raise GestureConfigError(f"gestures[{index}] is missing required field: name")
    unknown_keys = keys - _RULE_KEYS
    if unknown_keys:
        names = ", ".join(sorted(str(key) for key in unknown_keys))
        raise GestureConfigError(f"gestures[{index}] has unknown fields: {names}")

    kwargs: dict[str, object] = {"name": raw["name"]}
    for finger in FINGER_NAMES:
        if finger in raw:
            kwargs[finger] = raw[finger]
    for flag in ("pinch", "thumb_up"):
        if flag in raw:
            kwargs[flag] = raw[flag]
    try:
        return GestureRule(**kwargs)  # type: ignore[arg-type]
    except GestureConfigError as exc:
        raise GestureConfigError(f"gestures[{index}]: {exc}") from None


_DEFAULT_ENGINE = GestureEngine()


def classify_gesture(
    points: Sequence[Point],
    *,
    pinch_threshold: float = PINCH_THRESHOLD,
) -> Gesture:
    """Classify a single hand with the built-in rules.

    Rules run in a fixed order so ambiguous shapes resolve predictably: a pinch
    wins over a fist because the thumb and index tip are close in both poses.
    """
    engine = (
        _DEFAULT_ENGINE
        if pinch_threshold == PINCH_THRESHOLD
        else GestureEngine(pinch_threshold=pinch_threshold)
    )
    return Gesture(engine.predict(points).label)


LabelType = TypeVar("LabelType")

_DEFAULT_SMOOTHER_UNKNOWN: Any = Gesture.UNKNOWN


class GestureSmoother(Generic[LabelType]):
    """Majority vote over recent frames to remove one-frame flicker."""

    def __init__(
        self,
        window: int = 5,
        *,
        unknown: LabelType = _DEFAULT_SMOOTHER_UNKNOWN,
    ) -> None:
        if window < 1:
            raise ValueError("window must be at least 1")
        self._window = window
        self._history: deque[LabelType] = deque(maxlen=window)
        self._minimum_votes = window // 2 + 1
        self._unknown = unknown
        self._stable: LabelType = unknown

    def update(self, gesture: LabelType) -> LabelType:
        """Add a frame's classification and return the stable gesture."""
        self._history.append(gesture)
        candidate, votes = Counter(self._history).most_common(1)[0]
        if votes >= self._minimum_votes:
            self._stable = candidate
        return self._stable

    def reset(self) -> None:
        """Forget all history, for example after toggling the mirror view."""
        self._history.clear()
        self._stable = self._unknown
