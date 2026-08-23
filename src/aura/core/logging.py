"""Sanitized production file logging and technical audit logging for AURA."""

import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import re
import sys
from typing import Optional

from aura.core.paths import get_logs_dir

# Patterns to mask in logs for privacy and secret isolation
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}", re.IGNORECASE),  # Google API key / Gemini token
    re.compile(r"(api[-_]?key|secret|token|password|bearer|auth|otp|cvv)\s*[:=]\s*['\"]?([A-Za-z0-9_\-\.\~]{4,})['\"]?", re.IGNORECASE),
    re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"),  # JWT
]


class SecretMaskingFilter(logging.Filter):
    """Filter that masks API keys, secrets, credentials, and tokens from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self.sanitize(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(self.sanitize(str(a)) if isinstance(a, str) else a for a in record.args)
            elif isinstance(record.args, dict):
                record.args = {k: (self.sanitize(str(v)) if isinstance(v, str) else v) for k, v in record.args.items()}
        return True

    @staticmethod
    def sanitize(text: str) -> str:
        """Replace detected secrets with [REDACTED_SECRET]."""
        sanitized = text
        for pattern in SECRET_PATTERNS:
            sanitized = pattern.sub("[REDACTED_SECRET]", sanitized)
        return sanitized


def setup_logging(dev_mode: Optional[bool] = None) -> Path:
    """Configure sanitized rotating file logging for AURA production and development."""
    if dev_mode is None:
        dev_mode = not getattr(sys, "frozen", False)

    logs_dir = get_logs_dir()
    log_file = logs_dir / "aura.log"

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Avoid duplicate handlers if setup_logging is called multiple times
    for h in list(root_logger.handlers):
        root_logger.removeHandler(h)

    mask_filter = SecretMaskingFilter()
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 1. Rotating File Handler (Max 5MB x 3 backups)
    file_handler = RotatingFileHandler(
        str(log_file),
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(mask_filter)
    root_logger.addHandler(file_handler)

    # 2. Console Handler in Development Mode
    if dev_mode:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        console_handler.addFilter(mask_filter)
        root_logger.addHandler(console_handler)

    # Lower noisy third-party loggers
    for noisy in ("urllib3", "google_genai", "PIL", "playwright", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    logging.info("[Logging] Initialized AURA logging -> %s (dev_mode=%s)", log_file, dev_mode)
    return log_file
