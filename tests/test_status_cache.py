"""Unit tests for status parsing helpers."""

from __future__ import annotations

from backend.status_cache import parse_password_expiry


def test_password_unlimited() -> None:
    state, detail_key = parse_password_expiry("0")
    assert state == "on"


def test_password_days() -> None:
    state, _ = parse_password_expiry("42")
    assert state == "off"


def test_password_unknown() -> None:
    state, _ = parse_password_expiry("")
    assert state == "unknown"
