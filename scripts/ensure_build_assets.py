#!/usr/bin/env python3
"""Create minimal branding assets when LOGO/ is absent (CI smoke builds)."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def _write_minimal_png(path: Path, size: int = 32) -> None:
    width = height = size
    raw = b""
    row = b"\x00" + bytes([59, 130, 246, 255]) * width
    for _ in range(height):
        raw += row
    compressed = zlib.compress(raw, 9)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    path.write_bytes(png)


def _write_minimal_ico(path: Path) -> None:
    png_path = ASSETS / "_ci_icon.png"
    _write_minimal_png(png_path, 16)
    png = png_path.read_bytes()
    png_path.unlink(missing_ok=True)

    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 16, 16, 0, 0, 1, 32, len(png), 6 + 16)
    path.write_bytes(header + entry + png)


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    logo = ASSETS / "logo.png"
    icon = ASSETS / "app.ico"
    if not logo.is_file():
        _write_minimal_png(logo)
        print(f"created {logo}")
    if not icon.is_file():
        _write_minimal_ico(icon)
        print(f"created {icon}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
