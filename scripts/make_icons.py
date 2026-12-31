"""Generate SENZO desktop icons (PNG + Windows .ico) with the stdlib only.

The Tauri bundler (NSIS/MSI) fails with "Couldn't find a .ico icon" when
desktop/src-tauri/icons/icon.ico is missing. Binary icons cannot be pushed
through every GitHub upload path, so this script regenerates them locally
before each build. No Pillow or other dependency is required.

Usage:  py -3 scripts/make_icons.py
Output: desktop/src-tauri/icons/{32x32.png,128x128.png,128x128@2x.png,icon.ico}
"""
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "desktop" / "src-tauri" / "icons"

BG = (4, 18, 36)        # deep navy
ORB = (0, 190, 255)     # cyan
CORE = (190, 245, 255)  # pale cyan


def pixel(x, y, size):
    """Cyan orb with a pale core on a navy background (Design 1)."""
    cx = cy = (size - 1) / 2.0
    r = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / (size / 2.0)
    if r <= 0.44:
        return CORE
    if r <= 0.88:
        # Soft edge so small sizes do not look jagged.
        t = max(0.0, min(1.0, (0.88 - r) / 0.06))
        return tuple(int(BG[i] + (ORB[i] - BG[i]) * t) for i in range(3))
    return BG


def png_bytes(size):
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # filter: none
        for x in range(size):
            raw.extend(pixel(x, y, size))
            raw.append(255)  # alpha

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # RGBA
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def ico_bytes(sizes=(16, 32, 48, 256)):
    """Multi-size .ico with PNG-compressed entries (valid on Windows)."""
    images = [(s, png_bytes(s)) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    entries, blobs = b"", b""
    for size, data in images:
        entries += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    return header + entries + blobs


def main():
    ICONS.mkdir(parents=True, exist_ok=True)
    written = []
    for name, size in (("32x32.png", 32), ("128x128.png", 128),
                       ("128x128@2x.png", 256)):
        path = ICONS / name
        path.write_bytes(png_bytes(size))
        written.append(path)
    ico = ICONS / "icon.ico"
    ico.write_bytes(ico_bytes())
    written.append(ico)
    for path in written:
        if not path.exists() or path.stat().st_size == 0:
            print(f"[ERROR] Icon nahi bana: {path}", file=sys.stderr)
            return 1
        print(f"Icon tayyar: {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
