"""System tool backend — split modules with explicit initialization."""

from __future__ import annotations

_initialized = False


def initialize_app() -> None:
    """Load saved language, logging, and other startup state (call from main, not at import)."""
    global _initialized
    if _initialized:
        return
    from backend.logging_config import setup_logging

    setup_logging()
    from i18n import i18n

    i18n.load_saved_or_default()
    _initialized = True


__all__ = ["initialize_app"]
