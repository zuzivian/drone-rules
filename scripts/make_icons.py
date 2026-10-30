"""Write app/icon-180.png and app/icon-512.png (no image libraries needed). Usage: python3 -I scripts/make_icons.py"""
import math
import pathlib
import struct
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BG, RING, DOT = (16, 24, 40), (18, 183, 106), (255, 255, 255)


def pixel(x, y, n):
    # Same design as icon.svg, scaled to n px: dark tile, green ring, white center dot.
    u, v = x / n * 64, y / n * 64
    d = math.hypot(u - 32, v - 34)
    if d <= 5:
        return DOT
    if 14.5 <= d <= 19.5:
        return RING
    return BG


def png(n, path):
    raw = b"".join(b"\x00" + bytes(c for x in range(n) for c in pixel(x, y, n)) for y in range(n))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


for n in (180, 512):
    png(n, ROOT / "app" / f"icon-{n}.png")
print("ok")
