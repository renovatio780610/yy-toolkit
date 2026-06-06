"""Unit tests for brand configuration."""

from __future__ import annotations

import json
from pathlib import Path

from backend.brand import BrandConfig, load_brand_config


def test_brand_for_language() -> None:
    config = BrandConfig(names={"zh-TW": "佑岳科技", "default": "YYPC"})
    assert config.for_language("zh-TW") == "佑岳科技"
    assert config.for_language("en") == "YYPC"
    assert config.for_language(None) == "YYPC"


def test_load_default_brand_config() -> None:
    config = load_brand_config()
    assert config.exe_name
    assert config.version == "1.0"
    assert config.for_language("zh-TW")


def test_brand_config_from_file(tmp_path: Path) -> None:
    path = tmp_path / "brand.json"
    path.write_text(
        json.dumps({"names": {"default": "TestBrand"}, "exe_name": "TestExe", "version": "1.0"}),
        encoding="utf-8",
    )
    config = load_brand_config(path)
    assert config.for_language("en") == "TestBrand"
    assert config.exe_name == "TestExe"
    assert config.version == "1.0"
