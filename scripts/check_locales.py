#!/usr/bin/env python3
"""Verify locale JSON files have the same keys as zh-TW."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from locale_utils import LOCALES_DIR, flatten, load_locale


def main() -> int:
    ref = flatten(load_locale("zh-TW"))
    issues = 0

    ref_en = flatten(load_locale("en"))
    en_access_denied = ref_en.get("errors.details.access_denied")

    print(f"Reference keys: {len(ref)}")
    for path in sorted(LOCALES_DIR.glob("*.json")):
        code = path.stem
        data = flatten(load_locale(code))
        miss = sorted(set(ref) - set(data))
        ext = sorted(set(data) - set(ref))
        empty = [k for k, v in data.items() if isinstance(v, str) and not v.strip()]
        body = load_locale(code).get("about", {}).get("body", "")
        paras = len([p for p in body.split("\n\n") if p.strip()])
        stale_en = (
            code != "en"
            and data.get("errors.details.access_denied") == en_access_denied
        )
        marketing = load_locale(code).get("marketing", {})
        stale_url = isinstance(marketing, dict) and "website_url" in marketing

        if miss or ext or empty or paras < 5 or stale_en or stale_url:
            issues += 1
            print(f"\n[{code}]")
            if miss:
                print(f"  missing ({len(miss)}):", ", ".join(miss[:8]), "..." if len(miss) > 8 else "")
            if ext:
                print(f"  extra ({len(ext)}):", ", ".join(ext[:8]), "..." if len(ext) > 8 else "")
            if empty:
                print(f"  empty: {empty}")
            if paras < 5:
                print(f"  about paragraphs: {paras} (expected 5)")
            if stale_en:
                print("  errors.details.access_denied still English")
            if stale_url:
                print("  marketing.website_url should be removed (runtime-injected)")
        else:
            print(f"  OK {code} (about paras={paras})")

    if issues:
        print(f"\nFound issues in {issues} locale(s).")
        return 1
    print("\nAll locales complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
