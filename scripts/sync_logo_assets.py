#!/usr/bin/env python3
"""Copy LOGO/*.png into assets/ and build app.ico for PyInstaller."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
LOGO_DIR = ROOT / "LOGO"
ASSETS = ROOT / "assets"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def _build_multi_size_ico(src_png: Path, dst_ico: Path) -> list[int]:
    """產生含 16~256 多尺寸的 .ico，否則其他電腦常只顯示預設圖示。"""
    from PIL import Image

    base = Image.open(src_png).convert("RGBA")
    w, h = base.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    base = base.crop((left, top, left + side, top + side))

    # bitmap_format=bmp：相容舊版／部分 Windows 的檔案總管（PNG 內嵌 ICO 常顯示成預設圖示）
    px_sizes = [16, 32, 48, 256]
    master = base.resize((256, 256), Image.Resampling.LANCZOS)
    master.save(
        dst_ico,
        format="ICO",
        sizes=[(s, s) for s in px_sizes],
        bitmap_format="bmp",
    )
    return px_sizes


def _pick_logo_files() -> tuple[Path, Path]:
    if not LOGO_DIR.is_dir():
        raise FileNotFoundError(f"Missing folder: {LOGO_DIR}")
    header = icon = None
    for path in sorted(LOGO_DIR.iterdir()):
        if path.suffix.lower() != ".png":
            continue
        name = path.name
        if "圖標" in name or "icon" in name.lower():
            icon = path
        elif "LOGO" in name.upper() or "logo" in name.lower():
            if "圖標" not in name:
                header = path
    if header is None or icon is None:
        raise FileNotFoundError(
            "LOGO folder needs 系統小工具-LOGO.png and 系統小工具-圖標.png"
        )
    return header, icon


def main() -> int:
    try:
        from PIL import Image
    except ImportError:
        print("Install Pillow: pip install pillow", file=sys.stderr)
        return 1

    header, icon = _pick_logo_files()
    ASSETS.mkdir(exist_ok=True)

    from mask_logo_corners import (
        export_hero_bg_tile,
        mask_app_icon_corners,
        mask_left_rounded_icon,
        write_hero_theme,
    )

    mask_left_rounded_icon(header, ASSETS / "logo.png")
    hero_hex, hero_src_h = export_hero_bg_tile(header)
    write_hero_theme(hero_hex, hero_src_h)
    icon_radius = mask_app_icon_corners(icon, ASSETS / "app-icon.png")
    ico_sizes = _build_multi_size_ico(ASSETS / "app-icon.png", ASSETS / "app.ico")
    print(f"logo.png <= {header.name}")
    print(f"hero-bg-tile.png, suggested --hero-bg: {hero_hex}")
    print(f"app-icon.png / app.ico <= {icon.name} (corner radius {icon_radius}px, ico sizes {ico_sizes})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
