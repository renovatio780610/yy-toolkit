#!/usr/bin/env python3
"""Lightweight JSON-based internationalization for the system tool."""

from __future__ import annotations

import json
import locale
import os
import sys
from pathlib import Path
from typing import Any

SUPPORTED_LANGUAGES = (
    "cs",
    "de",
    "en",
    "es",
    "fi",
    "fr",
    "it",
    "ja",
    "ko",
    "nl",
    "pl",
    "pt-BR",
    "ro",
    "ru",
    "sv",
    "zh-CN",
    "zh-TW",
)
DEFAULT_LANGUAGE = "en"

_LOCALE_PRIMARY_MAP = {
    "cs": "cs",
    "de": "de",
    "en": "en",
    "es": "es",
    "fi": "fi",
    "fr": "fr",
    "it": "it",
    "ja": "ja",
    "ko": "ko",
    "nl": "nl",
    "pl": "pl",
    "ro": "ro",
    "ru": "ru",
    "sv": "sv",
}
SETTINGS_DIR_NAME = "SystemToolManager"
SETTINGS_FILE = "settings.json"

_brand_config: "BrandConfig | None" = None


def app_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def asset_path(*parts: str) -> Path:
    return app_base_dir().joinpath("assets", *parts)


def settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return Path.home() / SETTINGS_DIR_NAME / SETTINGS_FILE
    return Path(appdata) / SETTINGS_DIR_NAME / SETTINGS_FILE


def _normalize_locale_tag(tag: str) -> str | None:
    tag = tag.replace("_", "-").strip()
    if not tag:
        return None
    lower = tag.lower()
    if lower.startswith("zh"):
        if "cn" in lower or lower in {"zh", "zh-hans", "zh-sg"}:
            return "zh-CN"
        return "zh-TW"
    if lower.startswith("pt"):
        return "pt-BR"
    primary = lower.split("-")[0]
    return _LOCALE_PRIMARY_MAP.get(primary)


def detect_system_language() -> str:
    candidates: list[str] = []
    for getter in (locale.getlocale, locale.getdefaultlocale):
        try:
            raw = getter()
        except (locale.Error, ValueError, AttributeError):
            continue
        if not raw:
            continue
        tag = (raw[0] if isinstance(raw, tuple) else raw) or ""
        candidates.append(tag)
    for env_key in ("LANG", "LC_ALL", "LC_MESSAGES"):
        value = os.environ.get(env_key)
        if value:
            candidates.append(value.split(".")[0])
    for tag in candidates:
        code = _normalize_locale_tag(tag)
        if code in SUPPORTED_LANGUAGES:
            return code
    return DEFAULT_LANGUAGE


def configure_brand(config: "BrandConfig | None" = None) -> None:
    """Set brand names used by brand_for_language (call once at startup)."""
    global _brand_config
    if config is not None:
        _brand_config = config
        return
    from backend.brand import load_brand_config

    _brand_config = load_brand_config()


class I18n:
    def __init__(self) -> None:
        self.language = DEFAULT_LANGUAGE
        self._strings: dict[str, Any] = {}

    def load(self, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            language = DEFAULT_LANGUAGE
        path = app_base_dir() / "locales" / f"{language}.json"
        if not path.is_file():
            path = app_base_dir() / "locales" / f"{DEFAULT_LANGUAGE}.json"
        with path.open(encoding="utf-8-sig") as handle:
            self._strings = json.load(handle)
        self.language = language

    def load_saved_or_default(self) -> None:
        saved = self.read_saved_language()
        self.load(saved or detect_system_language())

    def read_saved_language(self) -> str | None:
        path = settings_path()
        if not path.is_file():
            return None
        try:
            with path.open(encoding="utf-8-sig") as handle:
                data = json.load(handle)
            lang = data.get("language")
            if lang in SUPPORTED_LANGUAGES:
                return lang
        except (OSError, json.JSONDecodeError, TypeError):
            pass
        return None

    def save_language(self, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            return
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"language": language}
        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        self.load(language)

    def brand_for_language(self, language: str | None = None) -> str:
        global _brand_config
        if _brand_config is None:
            configure_brand()
        assert _brand_config is not None
        return _brand_config.for_language(language or self.language)

    def t(self, key: str, **kwargs: Any) -> str:
        node: Any = self._strings
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return key
            node = node[part]
        if not isinstance(node, str):
            return key
        if kwargs:
            try:
                return node.format(**kwargs)
            except (KeyError, ValueError):
                return node
        return node

    def export_strings(self, brand: str | None = None) -> dict[str, Any]:
        brand = brand if brand is not None else self.brand_for_language()

        def walk(node: Any) -> Any:
            if isinstance(node, dict):
                return {key: walk(value) for key, value in node.items()}
            if isinstance(node, str):
                try:
                    return node.format(brand=brand)
                except (KeyError, ValueError):
                    return node
            return node

        result = walk(self._strings)
        marketing = result.get("marketing")
        if isinstance(marketing, dict):
            from backend.marketing import product_page_url, section_urls_for_language

            marketing = dict(marketing)
            marketing["website_url"] = product_page_url(self.language)
            marketing["section_urls"] = section_urls_for_language(self.language)
            result["marketing"] = marketing
        return result


def web_path(*parts: str) -> Path:
    return app_base_dir().joinpath("web", *parts)


i18n = I18n()
