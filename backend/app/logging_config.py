"""Structured stdout logging configuration (never writes local log files, secrets, or PHI)."""

from datetime import UTC, datetime
import json
import logging
import re
import sys
from typing import Any

from app.config import Settings

_APP_LOGGER_NAME = "thrombosis_copilot"
_URL_CREDENTIAL_PATTERN = re.compile(r"([a-zA-Z][a-zA-Z0-9+.-]*://[^:\s/@]+:)([^@\s]+)(@)")


def sanitize_log_text(text: str) -> str:
    """Redact credentials embedded inside connection URLs before writing to stdout."""
    return _URL_CREDENTIAL_PATTERN.sub(r"\1***\3", text)


class JsonLogFormatter(logging.Formatter):
    """Format log records as single-line JSON for stdout collection."""

    def __init__(self, *, environment: str) -> None:
        super().__init__()
        self._environment = environment

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "environment": self._environment,
            "message": sanitize_log_text(record.getMessage()),
        }
        if record.exc_info and record.exc_info[0] is not None:
            # Emit exception class name only; never serialize raw tracebacks or connection args.
            payload["exception_type"] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=True)


class SafeTextLogFormatter(logging.Formatter):
    """Single-line text formatter that redacts URL credentials and suppresses raw tracebacks."""

    def format(self, record: logging.LogRecord) -> str:
        rendered = (
            f"{datetime.fromtimestamp(record.created, tz=UTC).isoformat()} "
            f"{record.levelname} [{record.name}] {sanitize_log_text(record.getMessage())}"
        )
        if record.exc_info and record.exc_info[0] is not None:
            rendered = f"{rendered} exception_type={record.exc_info[0].__name__}"
        return rendered


def configure_logging(settings: Settings) -> logging.Logger:
    """Configure application logging exclusively to stdout without file dependencies."""
    logger = logging.getLogger(_APP_LOGGER_NAME)
    level = getattr(logging, settings.log_level, logging.INFO)
    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    if settings.log_format == "json":
        handler.setFormatter(JsonLogFormatter(environment=settings.environment))
    else:
        handler.setFormatter(SafeTextLogFormatter())

    logger.handlers.clear()
    logger.addHandler(handler)
    logger.propagate = False
    return logger
