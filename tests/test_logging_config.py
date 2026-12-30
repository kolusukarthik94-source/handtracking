"""Tests for structured logging configuration."""

from __future__ import annotations

import io
import json
import logging
import sys

import pytest

from handtracking import logging_config


def _record(
    msg: str = "hello",
    *,
    level: int = logging.INFO,
    args: tuple[object, ...] = (),
    exc_info: tuple[type[BaseException], BaseException, object] | None = None,
    stack_info: str | None = None,
) -> logging.LogRecord:
    return logging.LogRecord(
        "handtracking.demo",
        level,
        __file__,
        1,
        msg,
        args,
        exc_info,
        "run",
        stack_info,
    )


def test_structured_formatter_emits_json_with_stable_keys() -> None:
    formatter = logging_config.StructuredFormatter()
    payload = json.loads(formatter.format(_record("hello %s", args=("world",))))
    assert payload["level"] == "INFO"
    assert payload["logger"] == "handtracking.demo"
    assert payload["message"] == "hello world"
    assert payload["time"].startswith("20")
    assert set(payload) == {"time", "level", "logger", "message"}


def test_structured_formatter_includes_exception_when_present() -> None:
    try:
        raise ValueError("kaboom")
    except ValueError:
        record = _record("failed", level=logging.ERROR, exc_info=sys.exc_info())
    payload = json.loads(logging_config.StructuredFormatter().format(record))
    assert "ValueError: kaboom" in payload["exception"]
    assert payload["level"] == "ERROR"


def test_structured_formatter_includes_stack_when_present() -> None:
    record = _record("here", stack_info="Stack (most recent call last): ...")
    payload = json.loads(logging_config.StructuredFormatter().format(record))
    assert payload["stack"].startswith("Stack")


def test_resolve_level_accepts_names_case_insensitively() -> None:
    assert logging_config.resolve_level("debug") == logging.DEBUG
    assert logging_config.resolve_level("INFO") == logging.INFO
    assert logging_config.resolve_level("warning") == logging.WARNING
    assert logging_config.resolve_level("ERROR") == logging.ERROR


def test_resolve_level_rejects_unknown_names() -> None:
    with pytest.raises(ValueError, match="unknown log level"):
        logging_config.resolve_level("LOUD")
    with pytest.raises(ValueError, match="unknown log level"):
        logging_config.resolve_level("")


def test_setup_logging_sets_level_and_attaches_single_handler() -> None:
    root = logging.getLogger()
    saved_handlers = list(root.handlers)
    saved_level = root.level
    try:
        root.handlers.clear()
        stream = io.StringIO()
        logging_config.setup_logging("WARNING", stream=stream)
        assert root.level == logging.WARNING
        assert len(root.handlers) == 1

        logging_config.setup_logging("ERROR", stream=io.StringIO())
        assert root.level == logging.ERROR
        assert len(root.handlers) == 1

        logging.getLogger("handtracking.demo").error("bang")
        assert "bang" in stream.getvalue()
    finally:
        root.handlers[:] = saved_handlers
        root.setLevel(saved_level)


def test_setup_logging_preserves_existing_handlers() -> None:
    root = logging.getLogger()
    saved_handlers = list(root.handlers)
    saved_level = root.level
    try:
        root.handlers.clear()
        existing = logging.StreamHandler(io.StringIO())
        root.addHandler(existing)
        logging_config.setup_logging("DEBUG", stream=io.StringIO())
        assert root.handlers == [existing]
        assert root.level == logging.DEBUG
    finally:
        root.handlers[:] = saved_handlers
        root.setLevel(saved_level)


def test_setup_logging_json_output_uses_structured_formatter() -> None:
    root = logging.getLogger()
    saved_handlers = list(root.handlers)
    saved_level = root.level
    try:
        root.handlers.clear()
        stream = io.StringIO()
        logging_config.setup_logging("INFO", json_output=True, stream=stream)
        logging.getLogger("handtracking.demo").info("structured")
        payload = json.loads(stream.getvalue())
        assert payload["message"] == "structured"
        assert payload["logger"] == "handtracking.demo"
    finally:
        root.handlers[:] = saved_handlers
        root.setLevel(saved_level)


def test_setup_logging_rejects_unknown_level_without_mutating_root() -> None:
    root = logging.getLogger()
    saved_handlers = list(root.handlers)
    saved_level = root.level
    try:
        root.handlers.clear()
        with pytest.raises(ValueError, match="unknown log level"):
            logging_config.setup_logging("NOPE")
        assert root.handlers == []
        assert root.level == saved_level
    finally:
        root.handlers[:] = saved_handlers
        root.setLevel(saved_level)


def test_set_log_level_updates_root_level() -> None:
    root = logging.getLogger()
    saved_level = root.level
    try:
        logging_config.set_log_level("ERROR")
        assert root.level == logging.ERROR
    finally:
        root.setLevel(saved_level)
