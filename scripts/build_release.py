#!/usr/bin/env python3
"""Sync assets and PyInstaller build (icon embedded during build only)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = "system_tool.spec"


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def exe_name() -> str:
    brand_path = ROOT / "branding" / "default.json"
    data = json.loads(brand_path.read_text(encoding="utf-8-sig"))
    return str(data.get("exe_name") or "YY-Toolkit")


def main() -> int:
    py = sys.executable
    run([py, "scripts/ensure_build_assets.py"])
    if (ROOT / "LOGO").is_dir():
        run([py, "scripts/sync_logo_assets.py"])
    else:
        print("LOGO/ not found — using existing or placeholder assets in assets/")
    run([py, "-m", "PyInstaller", SPEC, "-y", "--noconfirm"])
    print(f"Done. Output: dist/{exe_name()}.exe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
