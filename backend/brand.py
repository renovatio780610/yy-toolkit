"""Brand configuration loaded from JSON (supports white-label builds)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from i18n import app_base_dir

_DEFAULT_PATH = app_base_dir() / "branding" / "default.json"


@dataclass(frozen=True)
class BrandConfig:
    names: dict[str, str]
    exe_name: str = "YY-Toolkit"
    version: str = "1.0"

    def for_language(self, language: str | None = None) -> str:
        lang = language or "default"
        if lang in self.names:
            return self.names[lang]
        return self.names.get("default", "YYPC")


def load_brand_config(path: Path | None = None) -> BrandConfig:
    config_path = path or _DEFAULT_PATH
    with config_path.open(encoding="utf-8-sig") as handle:
        data = json.load(handle)
    names = data.get("names") or {}
    if "default" not in names:
        names["default"] = "YYPC"
    return BrandConfig(
        names=dict(names),
        exe_name=str(data.get("exe_name") or "YY-Toolkit"),
        version=str(data.get("version") or "1.0"),
    )
