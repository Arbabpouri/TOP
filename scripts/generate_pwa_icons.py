"""Deterministic pure-Python generator for TOP PWA and web icons.

Generates crisp RGBA PNG icons using Python stdlib (`struct` + `zlib`)
matching TOP's navy (`#1E3A5F`) + teal (`#14B8A6`) + slate (`#F4F6F9`) palette.
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
ICONS_DIR = ASSETS_DIR / "icons"

NAVY = (0x1E, 0x3A, 0x5F, 255)
NAVY_DARK = (0x0F, 0x17, 0x2A, 255)
SLATE = (0xF4, 0xF6, 0xF9, 255)
WHITE = (255, 255, 255, 255)
TEAL = (0x14, 0xB8, 0xA6, 255)
AMBER = (0xF5, 0x9E, 0x0B, 255)
TRANSPARENT = (0, 0, 0, 0)


def _encode_png(width: int, height: int, pixels: bytearray) -> bytes:
    """Encode an RGBA bytearray (len == width * height * 4) as a valid PNG."""

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        raw_rows.extend(pixels[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _blend(
    dst: tuple[int, int, int, int],
    src: tuple[int, int, int, int],
    coverage: float = 1.0,
) -> tuple[int, int, int, int]:
    """Alpha-blend ``src`` over ``dst`` with scalar edge coverage in [0, 1]."""
    sa = (src[3] / 255.0) * max(0.0, min(1.0, coverage))
    if sa <= 0.0:
        return dst
    da = dst[3] / 255.0
    out_a = sa + da * (1.0 - sa)
    if out_a <= 1e-6:
        return TRANSPARENT
    r = round((src[0] * sa + dst[0] * da * (1.0 - sa)) / out_a)
    g = round((src[1] * sa + dst[1] * da * (1.0 - sa)) / out_a)
    b = round((src[2] * sa + dst[2] * da * (1.0 - sa)) / out_a)
    return (
        max(0, min(255, r)),
        max(0, min(255, g)),
        max(0, min(255, b)),
        max(0, min(255, round(out_a * 255))),
    )


def _dist_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    """Euclidean distance from point ``(px, py)`` to segment ``(x1, y1)-(x2, y2)``."""
    dx = x2 - x1
    dy = y2 - y1
    denom = dx * dx + dy * dy
    if denom <= 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / denom))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _rounded_rect_sdf(
    px: float, py: float, x0: float, y0: float, x1: float, y1: float, radius: float
) -> float:
    """Signed distance to an axis-aligned rounded rectangle."""
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    hx = (x1 - x0) * 0.5 - radius
    hy = (y1 - y0) * 0.5 - radius
    qx = max(abs(px - cx) - hx, 0.0)
    qy = max(abs(py - cy) - hy, 0.0)
    return math.hypot(qx, qy) - radius


def render_top_icon(
    size: int,
    *,
    maskable: bool = False,
    opaque: bool = True,
    dark_splash: bool = False,
) -> bytes:
    """Render the TOP economic feasibility icon (bars + NPV upward curve)."""
    pixels = bytearray(size * size * 4)
    aa = 1.25 / max(size, 1)

    bg_color = NAVY_DARK if dark_splash else NAVY
    pad = 0.0 if maskable else 0.06
    scale = 0.72 if maskable else 0.86
    origin = (1.0 - scale) * 0.5

    def to_norm(v: float) -> float:
        return origin + v * scale

    bars = [
        (0.18, 0.58, 0.31, 0.80, WHITE),
        (0.38, 0.44, 0.51, 0.80, WHITE),
        (0.58, 0.30, 0.71, 0.80, TEAL),
    ]
    line_pts = [
        (to_norm(0.18), to_norm(0.46)),
        (to_norm(0.44), to_norm(0.33)),
        (to_norm(0.76), to_norm(0.18)),
    ]

    for py in range(size):
        ny = (py + 0.5) / size
        for px in range(size):
            nx = (px + 0.5) / size
            color = bg_color if (maskable or opaque) else TRANSPARENT

            if not maskable:
                card_d = _rounded_rect_sdf(nx, ny, pad, pad, 1.0 - pad, 1.0 - pad, 0.20)
                if opaque:
                    # Subtle inner slate frame accent
                    color = _blend(color, NAVY if not dark_splash else NAVY_DARK, 1.0)
                else:
                    cov = max(0.0, min(1.0, 0.5 - card_d / aa))
                    color = _blend(color, bg_color, cov)

            # Subtle horizon baseline below bars
            base_d = _dist_segment(
                nx, ny, to_norm(0.14), to_norm(0.82), to_norm(0.86), to_norm(0.82)
            )
            if base_d < 0.018:
                cov = max(0.0, min(1.0, (0.014 - base_d) / aa + 0.5))
                color = _blend(color, SLATE, cov * 0.45)

            # Three financial cash-flow bars
            for bx0, by0, bx1, by1, bcol in bars:
                bd = _rounded_rect_sdf(
                    nx,
                    ny,
                    to_norm(bx0),
                    to_norm(by0),
                    to_norm(bx1),
                    to_norm(by1),
                    0.025 * scale,
                )
                if bd < aa:
                    cov = max(0.0, min(1.0, 0.5 - bd / aa))
                    color = _blend(color, bcol, cov)

            # Amber NPV trend line + arrow tip
            stroke = 0.024 * scale
            d1 = _dist_segment(nx, ny, *line_pts[0], *line_pts[1])
            d2 = _dist_segment(nx, ny, *line_pts[1], *line_pts[2])
            d_tip_a = _dist_segment(
                nx, ny, line_pts[2][0], line_pts[2][1], to_norm(0.67), to_norm(0.18)
            )
            d_tip_b = _dist_segment(
                nx, ny, line_pts[2][0], line_pts[2][1], to_norm(0.76), to_norm(0.28)
            )
            d_trend = min(d1, d2, d_tip_a, d_tip_b)
            if d_trend < stroke + aa:
                cov = max(0.0, min(1.0, (stroke - d_trend) / aa + 0.5))
                color = _blend(color, AMBER, cov)

            # Data point nodes
            for cx, cy in line_pts:
                cd = math.hypot(nx - cx, ny - cy)
                r = 0.032 * scale
                if cd < r + aa:
                    cov = max(0.0, min(1.0, (r - cd) / aa + 0.5))
                    color = _blend(color, AMBER, cov)

            idx = (py * size + px) * 4
            pixels[idx : idx + 4] = bytes(color)

    return _encode_png(size, size, pixels)


def generate_all() -> list[Path]:
    """Generate all TOP PWA, favicon, and splash PNG files under ``assets/``."""
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    targets: list[tuple[Path, bytes]] = [
        (ASSETS_DIR / "icon.png", render_top_icon(512, maskable=False, opaque=True)),
        (ASSETS_DIR / "icon_web.png", render_top_icon(512, maskable=False, opaque=True)),
        (ASSETS_DIR / "favicon.png", render_top_icon(64, maskable=False, opaque=False)),
        (ASSETS_DIR / "splash_web.png", render_top_icon(512, maskable=False, opaque=False)),
        (
            ASSETS_DIR / "splash_dark_web.png",
            render_top_icon(512, maskable=False, opaque=False, dark_splash=True),
        ),
        (ICONS_DIR / "Icon-192.png", render_top_icon(192, maskable=False, opaque=True)),
        (ICONS_DIR / "Icon-512.png", render_top_icon(512, maskable=False, opaque=True)),
        (ICONS_DIR / "Icon-maskable-192.png", render_top_icon(192, maskable=True, opaque=True)),
        (ICONS_DIR / "Icon-maskable-512.png", render_top_icon(512, maskable=True, opaque=True)),
        (ICONS_DIR / "apple-touch-icon-192.png", render_top_icon(192, maskable=False, opaque=True)),
    ]
    written: list[Path] = []
    for path, data in targets:
        path.write_bytes(data)
        written.append(path)
    return written


if __name__ == "__main__":
    for p in generate_all():
        print(f"Generated {p.relative_to(ROOT)} ({p.stat().st_size} bytes)")
