"""Deterministic generator for TOP PWA, desktop, favicon, and splash icons.

Builds all required PNG icons under ``assets/`` from the official TOP logo
marks in ``assets/logo/`` (light and dark variants).
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
LOGO_DIR = ASSETS_DIR / "logo"
ICONS_DIR = ASSETS_DIR / "icons"

LIGHT_BG = (0xFF, 0xFF, 0xFF, 255)
BORDER_SUBTLE = (0xE2, 0xE8, 0xF0, 255)
TRANSPARENT = (0, 0, 0, 0)


def _compose_square_icon(
    mark: Image.Image,
    size: int,
    *,
    scale: float = 0.78,
    rounded: bool = False,
    border: bool = False,
) -> Image.Image:
    """Compose a square RGBA app icon with `mark` centered on a crisp light badge."""
    canvas = Image.new("RGBA", (size, size), TRANSPARENT if rounded else LIGHT_BG)
    if rounded:
        mask = Image.new("L", (size * 4, size * 4), 0)
        draw = ImageDraw.Draw(mask)
        radius = round(size * 4 * 0.22)
        draw.rounded_rectangle([0, 0, size * 4 - 1, size * 4 - 1], radius=radius, fill=255)
        mask_aa = mask.resize((size, size), Image.Resampling.LANCZOS)

        bg_layer = Image.new("RGBA", (size, size), LIGHT_BG)
        canvas.paste(bg_layer, (0, 0), mask_aa)

        if border:
            border_layer = Image.new("RGBA", (size * 4, size * 4), TRANSPARENT)
            bdraw = ImageDraw.Draw(border_layer)
            bdraw.rounded_rectangle(
                [2, 2, size * 4 - 3, size * 4 - 3],
                radius=radius,
                outline=BORDER_SUBTLE,
                width=max(4, round(size * 4 * 0.025)),
            )
            border_aa = border_layer.resize((size, size), Image.Resampling.LANCZOS)
            canvas = Image.alpha_composite(canvas, border_aa)

    target_dim = max(1, round(size * scale))
    fitted = mark.copy()
    fitted.thumbnail((target_dim, target_dim), Image.Resampling.LANCZOS)
    ox = (size - fitted.width) // 2
    oy = (size - fitted.height) // 2
    canvas.paste(fitted, (ox, oy), fitted)
    return canvas


def _compose_splash(wordmark: Image.Image, size: int = 512, *, scale: float = 0.78) -> Image.Image:
    """Center the full TOP wordmark transparently inside a square splash canvas."""
    canvas = Image.new("RGBA", (size, size), TRANSPARENT)
    target_dim = max(1, round(size * scale))
    fitted = wordmark.copy()
    fitted.thumbnail((target_dim, target_dim), Image.Resampling.LANCZOS)
    ox = (size - fitted.width) // 2
    oy = (size - fitted.height) // 2
    canvas.paste(fitted, (ox, oy), fitted)
    return canvas


def generate_all() -> list[Path]:
    """Generate all TOP PWA, favicon, and splash PNG files under ``assets/``."""
    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    mark_light = Image.open(LOGO_DIR / "top_mark.png").convert("RGBA")
    wordmark_light = Image.open(LOGO_DIR / "top_wordmark_light.png").convert("RGBA")
    wordmark_dark = Image.open(LOGO_DIR / "top_wordmark_dark.png").convert("RGBA")

    targets: list[tuple[Path, Image.Image]] = [
        (ASSETS_DIR / "icon.png", _compose_square_icon(mark_light, 512, scale=0.80)),
        (ASSETS_DIR / "icon_web.png", _compose_square_icon(mark_light, 512, scale=0.80)),
        (
            ASSETS_DIR / "favicon.png",
            _compose_square_icon(mark_light, 64, scale=0.82, rounded=True, border=True),
        ),
        (ASSETS_DIR / "splash_web.png", _compose_splash(wordmark_light, 512, scale=0.80)),
        (ASSETS_DIR / "splash_dark_web.png", _compose_splash(wordmark_dark, 512, scale=0.80)),
        (ICONS_DIR / "Icon-192.png", _compose_square_icon(mark_light, 192, scale=0.80)),
        (ICONS_DIR / "Icon-512.png", _compose_square_icon(mark_light, 512, scale=0.80)),
        (ICONS_DIR / "Icon-maskable-192.png", _compose_square_icon(mark_light, 192, scale=0.66)),
        (ICONS_DIR / "Icon-maskable-512.png", _compose_square_icon(mark_light, 512, scale=0.66)),
        (
            ICONS_DIR / "apple-touch-icon-192.png",
            _compose_square_icon(mark_light, 192, scale=0.78),
        ),
    ]

    written: list[Path] = []
    for path, img in targets:
        img.save(path, format="PNG", optimize=True)
        written.append(path)
    return written


if __name__ == "__main__":
    for p in generate_all():
        print(f"Generated {p.relative_to(ROOT)} ({p.stat().st_size} bytes)")
