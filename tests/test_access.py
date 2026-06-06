"""Unit tests for access-denied message detection."""

from __future__ import annotations

from backend.access import is_access_denied_message


def test_access_denied_english() -> None:
    assert is_access_denied_message("Access is denied.")
    assert is_access_denied_message("Access denied while opening key")
    assert is_access_denied_message("Permission denied")


def test_access_denied_chinese() -> None:
    assert is_access_denied_message("拒絕存取。")
    assert is_access_denied_message("存取被拒")


def test_access_denied_negative() -> None:
    assert not is_access_denied_message("Service started successfully")
    assert not is_access_denied_message("")
