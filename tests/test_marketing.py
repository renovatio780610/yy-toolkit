"""Tests for localized marketing URLs."""

from backend.marketing import (
    all_product_page_urls,
    product_page_url,
    product_section_url,
    section_urls_for_language,
)


def test_english_product_url_has_no_locale_prefix():
    assert product_page_url("en") == "https://yypcapp.com/products/yy-toolkit/"


def test_traditional_chinese_product_url():
    assert product_page_url("zh-TW") == "https://yypcapp.com/zh-TW/products/yy-toolkit/"


def test_all_supported_languages_have_urls():
    urls = all_product_page_urls()
    assert len(urls) == 17
    assert all(url.startswith("https://yypcapp.com/") for url in urls.values())
    assert all("/products/yy-toolkit/" in url for url in urls.values())


def test_product_section_url_uses_config_anchor():
    url = product_section_url("en", "windows-update")
    assert url == "https://yypcapp.com/products/yy-toolkit/#windows-update"


def test_product_section_url_localized():
    url = product_section_url("zh-TW", "antivirus")
    assert url == "https://yypcapp.com/zh-TW/products/yy-toolkit/#antivirus"


def test_section_urls_for_language_maps_tabs():
    urls = section_urls_for_language("en")
    assert urls["updates"].endswith("#windows-update")
    assert urls["defender"].endswith("#antivirus")
    assert urls["cloud"].endswith("#network-cloud")
    assert urls["user"].endswith("#users")
    assert urls["tools"].endswith("#repair-tools")
    assert urls["overview"].endswith("#overview")
    assert len(urls) == 6
