from __future__ import annotations

import logging
import sys
import types
from pathlib import Path

import pytest

from handtracking import __version__, cli


def test_version_flag_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--version"])
    assert excinfo.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_parser_defaults() -> None:
    args = cli.build_parser().parse_args([])
    assert args.camera == 0
    assert args.width == 1280
    assert args.height == 720
    assert args.max_hands == 2
    assert args.detection_confidence == 0.5
    assert args.presence_confidence == 0.5
    assert args.tracking_confidence == 0.5
    assert args.smoothing_window == 5
    assert args.model == cli.DEFAULT_MODEL_PATH
    assert args.output_dir == cli.DEFAULT_OUTPUT_DIR
    assert args.gestures is None
    assert args.config is None
    assert args.no_mirror is False
    assert args.no_hud is False
    assert args.record is False
    assert args.download_model is False
    assert args.force_download is False
    assert args.log_level == "INFO"


def test_invalid_choice_is_rejected() -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.build_parser().parse_args(["--max-hands", "3"])
    assert excinfo.value.code == 2


def test_progress_reports_percent_and_kib(capsys: pytest.CaptureFixture[str]) -> None:
    cli._download_progress(512, 1024)
    cli._download_progress(2048, None)
    out = capsys.readouterr().out
    assert "50%" in out
    assert "2 KiB" in out


def test_download_model_uses_parser_options(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path / "custom.task"
    calls: dict[str, object] = {}

    def fake_ensure_model(
        path: Path,
        *,
        force: bool = False,
        progress: object = None,
    ) -> Path:
        calls["path"] = path
        calls["force"] = force
        calls["progress"] = progress
        if callable(progress):
            progress(512, 1024)
        return path

    monkeypatch.setattr(cli, "ensure_model", fake_ensure_model)

    code = cli.main(["--download-model", "--force-download", "--model", str(target)])

    assert code == 0
    assert calls["path"] == target
    assert calls["force"] is True
    assert callable(calls["progress"])
    out = capsys.readouterr().out
    assert "50%" in out
    assert f"Model ready: {target}" in out


def test_download_model_failure_returns_error_code(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def failing_ensure_model(
        path: Path,
        *,
        force: bool = False,
        progress: object = None,
    ) -> Path:
        raise OSError("model checksum mismatch")

    monkeypatch.setattr(cli, "ensure_model", failing_ensure_model)

    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main(["--download-model", "--model", str(tmp_path / "m.task")])

    assert code == 1
    assert "model checksum mismatch" in caplog.text


def test_debug_logging_includes_traceback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def failing_ensure_model(
        path: Path,
        *,
        force: bool = False,
        progress: object = None,
    ) -> Path:
        raise OSError("boom")

    monkeypatch.setattr(cli, "ensure_model", failing_ensure_model)

    with caplog.at_level(logging.DEBUG, logger="handtracking.cli"):
        code = cli.main(
            [
                "--download-model",
                "--model",
                str(tmp_path / "m.task"),
                "--log-level",
                "DEBUG",
            ]
        )

    assert code == 1
    assert any(record.exc_info for record in caplog.records)


def _install_fake_app(monkeypatch: pytest.MonkeyPatch, behaviour: object) -> None:
    module = types.ModuleType("handtracking.app")
    module.run = behaviour  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "handtracking.app", module)


def test_run_builds_config_from_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    received: dict[str, object] = {}

    def fake_run(config: object) -> None:
        received["config"] = config

    _install_fake_app(monkeypatch, fake_run)

    code = cli.main(
        [
            "--camera",
            "1",
            "--width",
            "960",
            "--height",
            "540",
            "--max-hands",
            "1",
            "--detection-confidence",
            "0.7",
            "--presence-confidence",
            "0.6",
            "--tracking-confidence",
            "0.4",
            "--smoothing-window",
            "9",
            "--no-mirror",
            "--no-hud",
            "--record",
            "--output-dir",
            "out",
        ]
    )

    assert code == 0
    config = received["config"]
    assert config.camera_index == 1
    assert config.width == 960
    assert config.height == 540
    assert config.max_hands == 1
    assert config.min_detection_confidence == 0.7
    assert config.min_presence_confidence == 0.6
    assert config.min_tracking_confidence == 0.4
    assert config.smoothing_window == 9
    assert config.mirror is False
    assert config.show_hud is False
    assert config.record is True
    assert config.output_dir == Path("out")
    assert config.gesture_config is None


def test_custom_gesture_config_is_passed_to_app(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rules_file = tmp_path / "gestures.json"
    rules_file.write_text(
        '{"gestures": [{"name": "Rock", "index": "folded"}]}',
        encoding="utf-8",
    )
    received: dict[str, object] = {}

    def fake_run(config: object) -> None:
        received["config"] = config

    _install_fake_app(monkeypatch, fake_run)

    assert cli.main(["--gestures", str(rules_file)]) == 0
    config = received["config"]
    assert config.gesture_config == rules_file  # type: ignore[attr-defined]


def test_missing_gesture_config_returns_one(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main(["--gestures", str(tmp_path / "missing.json")])

    assert code == 1
    assert "gesture config file not found" in caplog.text


def test_config_file_is_loaded_and_cli_overrides_win(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config_file = tmp_path / "app.json"
    config_file.write_text(
        '{"version": 1, "camera": {"index": 1, "width": 960, "max_hands": 1}, '
        '"visualization": {"mirror": true, "show_hud": false}, '
        '"logging": {"level": "DEBUG"}}',
        encoding="utf-8",
    )
    received: dict[str, object] = {}

    def fake_run(config: object) -> None:
        received["config"] = config

    _install_fake_app(monkeypatch, fake_run)
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    try:
        code = cli.main(
            ["--config", str(config_file), "--width", "1280", "--no-mirror", "--record"]
        )
        assert root_logger.level == logging.DEBUG
    finally:
        root_logger.setLevel(previous_level)

    assert code == 0
    config = received["config"]
    assert config.camera_index == 1  # type: ignore[attr-defined]
    assert config.width == 1280  # type: ignore[attr-defined]
    assert config.height == 720  # type: ignore[attr-defined]
    assert config.max_hands == 1  # type: ignore[attr-defined]
    assert config.mirror is False  # type: ignore[attr-defined]
    assert config.show_hud is False  # type: ignore[attr-defined]
    assert config.record is True  # type: ignore[attr-defined]
    assert config.log_level == "DEBUG"  # type: ignore[attr-defined]


def test_cli_overrides_config_gesture_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from_config = tmp_path / "from-config.json"
    from_config.write_text('{"gestures": [{"name": "Rock", "index": "folded"}]}', encoding="utf-8")
    from_cli = tmp_path / "from-cli.json"
    from_cli.write_text('{"gestures": [{"name": "Paper", "index": "extended"}]}', encoding="utf-8")
    config_file = tmp_path / "app.json"
    config_file.write_text(
        '{"version": 1, "gestures": {"config_file": "from-config.json"}}',
        encoding="utf-8",
    )
    received: dict[str, object] = {}

    def fake_run(config: object) -> None:
        received["config"] = config

    _install_fake_app(monkeypatch, fake_run)

    assert cli.main(["--config", str(config_file), "--gestures", str(from_cli)]) == 0
    config = received["config"]
    assert config.gesture_config == from_cli  # type: ignore[attr-defined]


def test_missing_config_file_returns_one(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main(["--config", str(tmp_path / "missing.json")])

    assert code == 1
    assert "config file not found" in caplog.text


def test_invalid_config_file_returns_one(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    config_file = tmp_path / "bad.json"
    config_file.write_text('{"version": 1, "camera": {"width": "wide"}}', encoding="utf-8")
    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main(["--config", str(config_file)])

    assert code == 1
    assert "camera.width must be an integer" in caplog.text


def test_interrupt_returns_130(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(config: object) -> None:
        raise KeyboardInterrupt

    _install_fake_app(monkeypatch, fake_run)

    assert cli.main([]) == 130


def test_runtime_error_returns_one(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fake_run(config: object) -> None:
        raise RuntimeError("could not open camera 0")

    _install_fake_app(monkeypatch, fake_run)

    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main([])

    assert code == 1
    assert "could not open camera 0" in caplog.text


def test_unexpected_exception_returns_one(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    class Boom(Exception):
        """Exception outside the usual OSError/RuntimeError/ValueError set."""

    def fake_run(config: object) -> None:
        raise Boom("unexpected boom")

    _install_fake_app(monkeypatch, fake_run)

    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main([])

    assert code == 1
    assert "Unexpected error: unexpected boom" in caplog.text


def test_invalid_configuration_returns_one(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main(["--width", "100"])

    assert code == 1
    assert "width must be at least 320" in caplog.text


def test_invalid_log_level_is_rejected() -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.build_parser().parse_args(["--log-level", "LOUD"])
    assert excinfo.value.code == 2


def test_negative_camera_index_returns_one(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR, logger="handtracking.cli"):
        code = cli.main(["--camera=-1"])

    assert code == 1
    assert "camera_index must be zero or greater" in caplog.text
