"""Shared helpers for locale maintenance scripts."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCALES_DIR = ROOT / "locales"


def flatten(obj: object, prefix: str = "") -> dict[str, object]:
    out: dict[str, object] = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            path = f"{prefix}.{key}" if prefix else key
            out.update(flatten(value, path))
    else:
        out[prefix] = obj
    return out


def load_locale(code: str) -> dict[str, object]:
    path = LOCALES_DIR / f"{code}.json"
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle)
