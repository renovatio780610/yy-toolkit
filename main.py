#!/usr/bin/env python3
"""Application entry point for development and PyInstaller builds."""

from __future__ import annotations

from backend.brand import load_brand_config
from webview_app import launch_app

if __name__ == "__main__":
    launch_app(load_brand_config())
