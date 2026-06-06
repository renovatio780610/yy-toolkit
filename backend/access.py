"""Shared error-message pattern matching (no i18n dependencies)."""

from __future__ import annotations


def is_access_denied_message(detail: str) -> bool:
    text = (detail or "").lower()
    return (
        "access is denied" in text
        or "access denied" in text
        or "permission denied" in text
        or "拒絕存取" in detail
        or "存取被拒" in detail
    )
