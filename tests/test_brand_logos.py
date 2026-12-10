"""Tests for TOP brand logo assets (light/dark, mark/wordmark) and UI/export wiring."""

from __future__ import annotations

import importlib.util
import struct
from pathlib import Path

from core.demo import load_demo_project
from core.export.html_pdf_reporter import generate_html_report_bytes
from ui.components import NavTree, TopBar
from ui.state.app_state import AppState
from ui.theme import get_logo_asset

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _read_png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data.startswith(PNG_SIG), f"{path} is not a valid PNG"
    assert data[12:16] == b"IHDR"
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def test_logo_assets_exist_and_are_valid_pngs() -> None:
    """Verify light/dark raw mark and full wordmark PNG assets exist and load cleanly."""
    for variant in ("mark", "wordmark"):
        for theme in ("light", "dark"):
            rel = get_logo_asset(variant, theme)
            path = ASSETS_DIR / rel
            assert path.is_file(), f"Missing logo asset: {path}"
            w, h = _read_png_dimensions(path)
            assert w > 100 and h > 100
            if variant == "mark":
                assert w == h == 512
            else:
                assert h > w

    assert _read_png_dimensions(ASSETS_DIR / "splash_web.png") == (512, 512)
    assert _read_png_dimensions(ASSETS_DIR / "splash_dark_web.png") == (512, 512)


def test_topbar_and_nav_drawer_include_brand_logos() -> None:
    """Verify TopBar uses dark mark and NavTree drawer header adapts to light/dark themes."""
    state = AppState()
    topbar = TopBar(
        state,
        on_open_drawer=lambda _e: None,
        on_open_about=lambda _e: None,
        on_toggle_language=lambda _e: None,
        on_toggle_theme=lambda _e: None,
        on_toggle_calendar=lambda _e: None,
        on_toggle_digits=lambda _e: None,
    )
    assert topbar._brand_logo.src == "logo/top_mark_dark.png"

    nav = NavTree(state)
    drawer_row = nav.drawer.controls[0].content
    assert drawer_row.controls[0].src == "logo/top_mark.png"

    state.set_theme_mode("dark")
    nav.update_state()
    drawer_row_dark = nav.drawer.controls[0].content
    assert drawer_row_dark.controls[0].src == "logo/top_mark_dark.png"


def test_html_report_embeds_brand_logo() -> None:
    """Verify standalone HTML reports embed the TOP logo inline as a PNG data URI."""
    proj = load_demo_project("demo_industrial")
    html_fa = generate_html_report_bytes(proj, language="fa").decode("utf-8")
    html_en = generate_html_report_bytes(proj, language="en").decode("utf-8")
    assert 'class="cover-logo" src="data:image/png;base64,' in html_fa
    assert 'class="cover-logo" src="data:image/png;base64,' in html_en


def test_web_build_precaches_logo_dir_and_uses_wordmark_loader(tmp_path: Path) -> None:
    """Verify PWA service worker precaches `logo/` and loader references light/dark wordmarks."""
    spec = importlib.util.spec_from_file_location("top_build_web", ROOT / "scripts/build_web.py")
    assert spec is not None and spec.loader is not None
    build_web = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_web)

    web_dir = tmp_path / "web"
    for d in ("assets/app", "pyodide", "canvaskit", "fonts", "icons", "logo"):
        (web_dir / d).mkdir(parents=True, exist_ok=True)
    (web_dir / "index.html").write_text(
        "<!DOCTYPE html><html><head><title>TOP</title></head><body></body></html>",
        encoding="utf-8",
    )
    (web_dir / "logo/top_wordmark_light.png").write_bytes(PNG_SIG)
    (web_dir / "logo/top_wordmark_dark.png").write_bytes(PNG_SIG)

    build_web.postprocess_web_build(web_dir, app_version="1.0.0")
    html = (web_dir / "index.html").read_text(encoding="utf-8")
    sw = (web_dir / "flutter_service_worker.js").read_text(encoding="utf-8")

    assert "logo/top_wordmark_light.png" in html
    assert "logo/top_wordmark_dark.png" in html
    assert "logo/top_wordmark_light.png" in sw
    assert "logo/top_wordmark_dark.png" in sw
