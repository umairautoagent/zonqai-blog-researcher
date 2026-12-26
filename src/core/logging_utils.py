"""Application logging with automatic API key redaction and rotating log files."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Iterable


class SecretRedactingFilter(logging.Filter):
    """Scrubs known API keys and common bearer/key patterns from all log records."""

    _TOKEN_PATTERNS = [
        re.compile(r"(AIza[0-9A-Za-z_\-]{20,})"),
        re.compile(r"(sk-[A-Za-z0-9_\-]{16,})"),
        re.compile(r"(sk-or-v1-[A-Za-z0-9_\-]{16,})"),
        re.compile(r"(Bearer\s+[A-Za-z0-9\-_\.=]{12,})", re.IGNORECASE),
        re.compile(r"([?&](?:api_key|key|token|apikey)=)([^&\s]+)", re.IGNORECASE),
    ]

    def __init__(self, secrets: Iterable[str] = ()) -> None:
        super().__init__()
        self._secrets: set[str] = {s for s in secrets if s and len(s) >= 6}

    def register_secret(self, value: str) -> None:
        if value and len(value) >= 6:
            self._secrets.add(value)

    def redact(self, text: str) -> str:
        if not text:
            return text
        redacted = text
        for secret in list(self._secrets):
            if secret in redacted:
                redacted = redacted.replace(secret, "[REDACTED]")
        for idx, pattern in enumerate(self._TOKEN_PATTERNS):
            if idx == 4:
                redacted = pattern.sub(r"\1[REDACTED]", redacted)
            else:
                redacted = pattern.sub("[REDACTED]", redacted)
        return redacted

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self.redact(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: self.redact(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self.redact(a) if isinstance(a, str) else a
                    for a in record.args
                )
        return True


_REDACT_FILTER = SecretRedactingFilter()


def register_secret_for_redaction(secret: str) -> None:
    """Register a runtime secret so it is never written to logs."""
    _REDACT_FILTER.register_secret(secret)


def setup_logging(log_dir: Path, level: int = logging.INFO) -> Path:
    """Configure rotating file + console logging with secret redaction."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "zonqai_researcher.log"

    root = logging.getLogger("zonqai")
    root.setLevel(level)
    root.propagate = False

    if not root.handlers:
        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=3 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(fmt)
        file_handler.addFilter(_REDACT_FILTER)

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(fmt)
        stream_handler.addFilter(_REDACT_FILTER)

        root.addHandler(file_handler)
        root.addHandler(stream_handler)

    return log_file


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"zonqai.{name}")
