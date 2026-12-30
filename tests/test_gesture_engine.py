from __future__ import annotations

import json
from pathlib import Path

import pytest

from handtracking.gestures import (
    CONFIG_VERSION,
    PINCH_THRESHOLD,
    Gesture,
    GestureConfigError,
    GestureEngine,
    GesturePrediction,
    GestureRule,
    GestureSmoother,
    classify_gesture,
)
from handtracking.landmarks import Point
from tests.hand_factory import make_hand

SAMPLE_CONFIG = Path(__file__).resolve().parents[1] / "examples" / "custom_gestures.json"


def _minimal_config(**overrides: object) -> dict[str, object]:
    config: dict[str, object] = {
        "version": CONFIG_VERSION,
        "gestures": [{"name": "Only", "index": "extended"}],
    }
    config.update(overrides)
    return config


def test_default_engine_matches_classify_gesture() -> None:
    engine = GestureEngine.default()
    assert engine.unknown_label == Gesture.UNKNOWN.value
    assert engine.pinch_threshold == PINCH_THRESHOLD
    assert engine.labels == (
        Gesture.OK.value,
        Gesture.PINCH.value,
        Gesture.OPEN_PALM.value,
        Gesture.THUMBS_UP.value,
        Gesture.FIST.value,
        Gesture.PEACE.value,
        Gesture.POINTING.value,
    )
    poses = [
        make_hand({"index", "middle", "ring", "pinky"}, thumb=True),
        make_hand(),
        make_hand({"index", "middle"}),
        make_hand({"index"}),
        make_hand(thumb=True),
        make_hand(pinch=True),
        make_hand({"middle", "ring", "pinky"}, pinch=True),
        make_hand({"index", "middle", "ring"}),
        make_hand({"ring"}),
        make_hand({"index", "ring"}),
    ]
    for pose in poses:
        prediction = engine.predict(pose)
        assert isinstance(prediction, GesturePrediction)
        assert prediction.label == classify_gesture(pose).value


def test_predict_rejects_short_input() -> None:
    with pytest.raises(ValueError, match="21"):
        GestureEngine.default().predict([])


def test_custom_rules_use_declaration_order_and_labels() -> None:
    engine = GestureEngine(
        [
            GestureRule(name="Pinching", pinch=True),
            GestureRule(
                name="Rock", index="folded", middle="folded", ring="folded", pinky="folded"
            ),
            GestureRule(name="Not pinching", pinch=False),
        ],
        unknown_label="Nothing",
    )
    assert engine.predict(make_hand(pinch=True)).label == "Pinching"
    assert engine.predict(make_hand()).label == "Rock"
    assert engine.predict(make_hand({"index"})).label == "Not pinching"
    assert engine.labels == ("Pinching", "Rock", "Not pinching")
    assert engine.unknown_label == "Nothing"


def test_rule_matches_feature_flags() -> None:
    states = {"thumb": True, "index": True, "middle": False, "ring": False, "pinky": False}
    rule = GestureRule(
        name="R",
        thumb="extended",
        index="extended",
        middle="folded",
        ring="folded",
        pinky="folded",
        pinch=False,
        thumb_up=True,
    )
    assert rule.matches(states, pinching=False, thumb_pointing_up=True)
    assert not rule.matches(states, pinching=True, thumb_pointing_up=True)
    assert not rule.matches(states, pinching=False, thumb_pointing_up=False)
    assert not rule.matches({**states, "thumb": False}, pinching=False, thumb_pointing_up=True)
    assert not rule.matches({**states, "middle": True}, pinching=False, thumb_pointing_up=True)
    no_thumb_up = GestureRule(name="N", thumb_up=False)
    assert no_thumb_up.matches(states, pinching=False, thumb_pointing_up=False)
    assert not no_thumb_up.matches(states, pinching=False, thumb_pointing_up=True)
    folded_only = GestureRule(name="F", index="folded")
    assert not folded_only.matches(states, pinching=False, thumb_pointing_up=True)


def test_unknown_fallback_used_when_nothing_matches() -> None:
    engine = GestureEngine([GestureRule(name="Peace", index="extended", middle="extended")])
    assert engine.predict(make_hand({"index", "middle"})).label == "Peace"
    assert engine.predict(make_hand({"index"})).label == "Unknown"


def test_pinch_threshold_override_changes_predictions() -> None:
    pose = make_hand({"middle", "ring", "pinky"})
    pose[4] = Point(0.50, 0.74)
    assert GestureEngine(pinch_threshold=0.35).predict(pose).label == Gesture.OK.value
    assert GestureEngine(pinch_threshold=0.1).predict(pose).label == Gesture.UNKNOWN.value
    assert classify_gesture(pose, pinch_threshold=0.1) is Gesture.UNKNOWN


def test_from_dict_matches_sample_configuration() -> None:
    engine = GestureEngine.from_json(SAMPLE_CONFIG)
    assert engine.labels == (
        "OK",
        "Pinch",
        "Paper",
        "Thumbs up",
        "Rock",
        "Victory",
        "Point",
    )
    assert (
        engine.predict(make_hand({"index", "middle", "ring", "pinky"}, thumb=True)).label == "Paper"
    )
    assert engine.predict(make_hand()).label == "Rock"
    assert engine.predict(make_hand({"index", "middle"})).label == "Victory"
    assert engine.predict(make_hand({"index"})).label == "Point"
    assert engine.predict(make_hand(thumb=True)).label == "Thumbs up"
    assert engine.predict(make_hand(pinch=True)).label == "Pinch"
    assert engine.predict(make_hand({"middle", "ring", "pinky"}, pinch=True)).label == "OK"
    assert engine.predict(make_hand({"ring"})).label == "Unknown"


def test_from_dict_accepts_minimal_configuration() -> None:
    engine = GestureEngine.from_dict(_minimal_config())
    assert engine.labels == ("Only",)
    assert engine.unknown_label == "Unknown"
    assert engine.pinch_threshold == PINCH_THRESHOLD
    assert engine.predict(make_hand({"index"})).label == "Only"
    assert engine.predict(make_hand()).label == "Unknown"

    implicit = GestureEngine.from_dict({"gestures": [{"name": "Only", "index": "extended"}]})
    assert implicit.labels == ("Only",)
    assert implicit.pinch_threshold == PINCH_THRESHOLD


def test_from_json_roundtrip(tmp_path: Path) -> None:
    rules_file = tmp_path / "rules.json"
    payload = {
        "version": CONFIG_VERSION,
        "pinch_threshold": 0.3,
        "unknown_label": "None",
        "gestures": [{"name": "Word", "index": "extended", "pinch": False}],
    }
    rules_file.write_text(json.dumps(payload), encoding="utf-8")
    engine = GestureEngine.from_json(rules_file)
    assert engine.labels == ("Word",)
    assert engine.unknown_label == "None"
    assert engine.pinch_threshold == 0.3
    assert engine.predict(make_hand({"index"})).label == "Word"


def test_from_json_reports_bad_file_errors(tmp_path: Path) -> None:
    with pytest.raises(GestureConfigError, match="could not read"):
        GestureEngine.from_json(tmp_path / "missing.json")

    invalid = tmp_path / "invalid.json"
    invalid.write_text("{not json", encoding="utf-8")
    with pytest.raises(GestureConfigError, match="invalid JSON"):
        GestureEngine.from_json(invalid)

    array = tmp_path / "array.json"
    array.write_text("[]", encoding="utf-8")
    with pytest.raises(GestureConfigError, match="JSON object"):
        GestureEngine.from_json(array)


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ("not-a-mapping", "JSON object"),
        (_minimal_config(extra=1), "unknown top-level keys: extra"),
        (_minimal_config(version=2), "unsupported gesture config version"),
        (_minimal_config(version=True), "unsupported gesture config version"),
        (_minimal_config(version="1"), "unsupported gesture config version"),
        (_minimal_config(pinch_threshold="0.3"), "pinch_threshold must be a number"),
        (_minimal_config(pinch_threshold=True), "pinch_threshold must be a number"),
        (_minimal_config(pinch_threshold=0), "pinch_threshold must be greater"),
        (_minimal_config(pinch_threshold=1.5), "pinch_threshold must be greater"),
        (_minimal_config(unknown_label=""), "unknown_label"),
        (_minimal_config(unknown_label=5), "unknown_label"),
        (_minimal_config(gestures=[]), "non-empty list"),
        (_minimal_config(gestures={}), "non-empty list"),
        (_minimal_config(gestures=["bad"]), r"gestures\[0\] must be an object"),
        (_minimal_config(gestures=[{"index": "extended"}]), "missing required field: name"),
        (_minimal_config(gestures=[{"name": "X"}]), "at least one condition"),
        (_minimal_config(gestures=[{"name": " "}]), "non-empty string"),
        (_minimal_config(gestures=[{"name": "X", "index": "sideways"}]), "index must be one of"),
        (_minimal_config(gestures=[{"name": "X", "pinch": "yes"}]), "pinch must be true"),
        (_minimal_config(gestures=[{"name": "X", "thumb_up": 1}]), "thumb_up must be true"),
        (
            _minimal_config(gestures=[{"name": "X", "index": "extended", "oops": 1}]),
            "unknown fields: oops",
        ),
        (
            _minimal_config(
                gestures=[
                    {"name": "Same", "index": "extended"},
                    {"name": "Same", "index": "folded"},
                ]
            ),
            "duplicate gesture rule name: Same",
        ),
        (
            _minimal_config(
                unknown_label="Unknown",
                gestures=[{"name": "Unknown", "index": "extended"}],
            ),
            "must differ from unknown_label",
        ),
    ],
)
def test_from_dict_rejects_invalid_configuration(config: object, message: str) -> None:
    with pytest.raises(GestureConfigError, match=message):
        GestureEngine.from_dict(config)  # type: ignore[arg-type]


def test_rule_validation_for_programmatic_use() -> None:
    with pytest.raises(GestureConfigError, match="non-empty"):
        GestureRule(name="")
    with pytest.raises(GestureConfigError, match="thumb must be one of"):
        GestureRule(name="X", thumb="sideways")  # type: ignore[arg-type]
    with pytest.raises(GestureConfigError, match="at least one condition"):
        GestureRule(name="Empty")


def test_engine_validation_for_programmatic_use() -> None:
    rule = GestureRule(name="X", index="extended")
    with pytest.raises(GestureConfigError, match="at least one gesture rule"):
        GestureEngine([])
    with pytest.raises(GestureConfigError, match="GestureRule instances"):
        GestureEngine(["not a rule"])  # type: ignore[list-item]
    with pytest.raises(GestureConfigError, match="duplicate"):
        GestureEngine([rule, rule])
    with pytest.raises(GestureConfigError, match="unknown_label"):
        GestureEngine([rule], unknown_label="X")
    with pytest.raises(GestureConfigError, match="unknown_label"):
        GestureEngine([rule], unknown_label="  ")
    with pytest.raises(GestureConfigError, match="pinch_threshold"):
        GestureEngine([rule], pinch_threshold=0.0)
    with pytest.raises(GestureConfigError, match="pinch_threshold"):
        GestureEngine([rule], pinch_threshold=float("nan"))
    with pytest.raises(GestureConfigError, match="pinch_threshold"):
        GestureEngine([rule], pinch_threshold=True)  # type: ignore[arg-type]


def test_smoother_supports_custom_string_labels() -> None:
    smoother = GestureSmoother[str](3, unknown="Nothing")
    assert smoother.update("Rock") == "Nothing"
    assert smoother.update("Rock") == "Rock"
    assert smoother.update("Paper") == "Rock"
    assert smoother.update("Paper") == "Paper"
    smoother.reset()
    assert smoother.update("Rock") == "Nothing"


def test_rule_name_is_trimmed() -> None:
    rule = GestureRule(name="  Rock  ", index="folded")
    assert rule.name == "Rock"
    assert rule.has_conditions()
