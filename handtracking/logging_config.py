"""Structured logging configuration for the HandTrack application.

The CLI configures the root logger once via :func:`setup_logging`. Handlers that are
already attached (for example pytest's ``caplog`` handler) are never removed, so
configuring logging can not swallow records captured by test infrastructure.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import TextIO

DEFAULT_FORMAT = "%(levelname)s %(name)s: %(message)s"
_LEVEL_NAMES: frozenset[str] = frozenset(
    {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL", "NOTSET"}
)


class StructuredFormatter(logging.Formatter):
    """Render log records as single-line JSON objects with stable keys."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def resolve_level(level: str) -> int:
    """Return the numeric logging level for a level name such as ``"INFO"``."""
    name = level.upper()
    if name not in _LEVEL_NAMES:
        raise ValueError(f"unknown log level: {level}")
    return int(getattr(logging, name))


def set_log_level(level: str) -> None:
    """Set the root logger level from a level name such as ``"INFO"``."""
    logging.getLogger().setLevel(resolve_level(level))


def setup_logging(
    level: str = "INFO",
    *,
    json_output: bool = False,
    stream: TextIO | None = None,
) -> None:
    """Configure the root logger once, mirroring ``logging.basicConfig`` semantics.

    The root level is always updated. A stream handler is only attached when the root
    logger has no handlers yet, so pre-existing handlers (``caplog``, libraries) stay
    intact and records are never duplicated.
    """
    root = logging.getLogger()
    root.setLevel(resolve_level(level))
    if root.handlers:
        return
    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    formatter: logging.Formatter = (
        StructuredFormatter() if json_output else logging.Formatter(DEFAULT_FORMAT)
    )
    handler.setFormatter(formatter)
    root.addHandler(handler)
