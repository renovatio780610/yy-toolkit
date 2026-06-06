"""Pytest configuration."""

from __future__ import annotations

import pytest

from backend import initialize_app


@pytest.fixture(scope="session", autouse=True)
def _initialize_app() -> None:
    initialize_app()
