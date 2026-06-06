"""Localized product page URLs for website traffic."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

from i18n import SUPPORTED_LANGUAGES, app_base_dir

_CONFIG_PATH = app_base_dir() / "branding" / "website_urls.json"


@lru_cache(maxsize=1)
def _load_website_config() -> dict:
    with _CONFIG_PATH.open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def product_page_url(language: str | None = None) -> str:
    """Return the official YY Toolkit product page for a UI language code."""
    config = _load_website_config()
    base = str(config.get("base_url") or "https://yypcapp.com").rstrip("/")
    product_path = str(config.get("product_path") or "/products/yy-toolkit/")
    if not product_path.startswith("/"):
        product_path = f"/{product_path}"
    if not product_path.endswith("/"):
        product_path = f"{product_path}/"

    prefixes: dict[str, str] = dict(config.get("locale_path_prefix") or {})
    default_locale = str(config.get("default_locale") or "en")
    lang = language if language in SUPPORTED_LANGUAGES else default_locale
    prefix = prefixes.get(lang, prefixes.get(default_locale, "")).strip("/")

    if prefix:
        return urljoin(f"{base}/", f"{prefix}{product_path}")
    return urljoin(f"{base}/", product_path.lstrip("/"))


def product_section_url(language: str | None, section: str) -> str:
    """Product page URL with a section anchor (e.g. #windows-update)."""
    config = _load_website_config()
    sections: dict[str, str] = dict(config.get("sections") or {})
    anchor = sections.get(section, section).strip("#")
    return f"{product_page_url(language)}#{anchor}"


def section_urls_for_language(language: str | None = None) -> dict[str, str]:
    """All known guide section URLs for the app (tab keys -> full URL)."""
    tab_sections = {
        "updates": "windows-update",
        "defender": "antivirus",
        "cloud": "network-cloud",
        "user": "users",
        "tools": "repair-tools",
        "overview": "overview",
    }
    return {
        tab: product_section_url(language, section)
        for tab, section in tab_sections.items()
    }


def all_product_page_urls() -> dict[str, str]:
    return {code: product_page_url(code) for code in SUPPORTED_LANGUAGES}


def config_path() -> Path:
    return _CONFIG_PATH
