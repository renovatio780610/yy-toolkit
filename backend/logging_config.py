"""Application-wide logging setup."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_configured = False


def log_file_path() -> Path:
    from i18n import settings_path

    return settings_path().parent / "app.log"


def setup_logging(level: int | None = None) -> None:
    global _configured
    if _configured:
        return

    from backend.admin import is_debug_mode

    if level is None:
        level = logging.DEBUG if is_debug_mode() else logging.INFO

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    root = logging.getLogger()
    root.setLevel(level)

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(formatter)
    root.addHandler(stderr_handler)

    try:
        path = log_file_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        logging.getLogger(__name__).warning("Could not open log file", exc_info=True)

    _configured = True
