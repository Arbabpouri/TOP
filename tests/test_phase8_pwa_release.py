"""Phase 8 release readiness, IndexedDB stress, and PWA packaging tests."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import struct
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from core import __version__
from core.demo import load_demo_project
from core.domain import BilingualText, Horizon
from core.storage import IndexedDBRepository, StorageError
from core.templates import TemplateRegistry

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _load_build_web_module() -> Any:
    script_path = ROOT / "scripts" / "build_web.py"
    spec = importlib.util.spec_from_file_location("top_build_web", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class _BudgetEvent:
    def __init__(self, target: Any) -> None:
        self.target = target


class _BudgetRequest:
    def __init__(self, runner: Callable[[], Any]) -> None:
        self._runner = runner
        self.onsuccess: Callable[[Any], None] | None = None
        self.onerror: Callable[[Any], None] | None = None
        self.onupgradeneeded: Callable[[Any], None] | None = None
        self.result: Any = None
        self.error: Any = None
        asyncio.get_running_loop().call_soon(self._execute)

    def _execute(self) -> None:
        try:
            res = self._runner()
            self.result = res
            if self.onupgradeneeded is not None:
                self.onupgradeneeded(_BudgetEvent(self))
            if self.onsuccess is not None:
                self.onsuccess(_BudgetEvent(self))
        except Exception as exc:
            self.error = exc
            if self.onerror is not None:
                self.onerror(_BudgetEvent(self))


class _BudgetError(Exception):
    def __init__(self, name: str, message: str) -> None:
        super().__init__(message)
        self.name = name
        self.message = message


class _BudgetStoreNames:
    def __init__(self, stores: dict[str, dict[str, dict[str, Any]]]) -> None:
        self._stores = stores

    def contains(self, name: str) -> bool:
        return name in self._stores


class _BudgetObjectStore:
    def __init__(self, db: _BudgetDB, name: str) -> None:
        self._db = db
        self._store = db.stores[name]

    def getAll(self) -> _BudgetRequest:
        return _BudgetRequest(lambda: list(self._store.values()))

    def get(self, key: str) -> _BudgetRequest:
        return _BudgetRequest(lambda: self._store.get(key))

    def put(self, record: dict[str, Any]) -> _BudgetRequest:
        def _do() -> str:
            serialized_size = len(json.dumps(record, ensure_ascii=False).encode("utf-8"))
            key = str(record["id"])
            old = self._store.get(key)
            old_size = len(json.dumps(old, ensure_ascii=False).encode("utf-8")) if old else 0
            projected = self._db.used_bytes - old_size + serialized_size
            if projected > self._db.byte_limit:
                raise _BudgetError(
                    "QuotaExceededError",
                    f"Quota exceeded: {projected} > {self._db.byte_limit}",
                )
            self._store[key] = dict(record)
            self._db.used_bytes = projected
            return key

        return _BudgetRequest(_do)

    def delete(self, key: str) -> _BudgetRequest:
        def _do() -> None:
            old = self._store.pop(key, None)
            if old is not None:
                old_size = len(json.dumps(old, ensure_ascii=False).encode("utf-8"))
                self._db.used_bytes = max(0, self._db.used_bytes - old_size)

        return _BudgetRequest(_do)


class _BudgetTransaction:
    def __init__(self, db: _BudgetDB) -> None:
        self._db = db

    def objectStore(self, name: str) -> _BudgetObjectStore:
        return _BudgetObjectStore(self._db, name)


class _BudgetDB:
    def __init__(self, byte_limit: int) -> None:
        self.stores: dict[str, dict[str, dict[str, Any]]] = {}
        self.objectStoreNames = _BudgetStoreNames(self.stores)
        self.byte_limit = byte_limit
        self.used_bytes = 0

    def createObjectStore(self, name: str, **_kwargs: Any) -> None:
        self.stores.setdefault(name, {})

    def transaction(self, _store_name: str, _mode: str) -> _BudgetTransaction:
        return _BudgetTransaction(self)

    def close(self) -> None:
        pass


class _BudgetJS:
    def __init__(self, byte_limit: int = 10_000_000) -> None:
        self.db = _BudgetDB(byte_limit=byte_limit)

    @property
    def indexedDB(self) -> _BudgetJS:
        return self

    def open(self, _name: str, _version: int) -> _BudgetRequest:
        return _BudgetRequest(lambda: self.db)


def test_indexeddb_large_batch_stress() -> None:
    """Stress IndexedDBRepository with 20 multi-year projects, snapshots, and templates."""

    async def _run() -> None:
        js = _BudgetJS(byte_limit=5_000_000)
        repo = IndexedDBRepository(js_module=js)
        registry = TemplateRegistry()

        base = load_demo_project("demo_industrial")
        for idx in range(20):
            proj = base.model_copy(deep=True)
            proj.id = f"stress-{idx:02d}"
            proj.name = BilingualText(en=f"Stress Project {idx}", fa=f"طرح استرس {idx}")
            proj.horizon = Horizon(
                start_year=2026,
                construction_periods=2,
                production_periods=25,
                capacity_utilization=[1.0] * 25,
            )
            await repo.save(proj)
            if idx < 10:
                await repo.save_snapshot(proj, label=f"stress-snap-{idx}")

        templates = registry.list_templates()
        for tmpl in templates:
            await repo.save_template(tmpl)

        listed = await repo.list_projects()
        assert len(listed) == 20
        loaded_19 = await repo.get("stress-19")
        assert loaded_19 is not None
        assert loaded_19.horizon.production_periods == 25
        snaps_0 = await repo.list_snapshots("stress-00")
        assert len(snaps_0) == 1
        assert len(await repo.list_templates()) == len(templates)

        for idx in range(10):
            await repo.delete(f"stress-{idx:02d}")
        assert len(await repo.list_projects()) == 10

    asyncio.run(_run())


def test_indexeddb_quota_exceeded_recovery() -> None:
    """Confirm QuotaExceededError raises StorageError without corrupting existing data."""

    async def _run() -> None:
        proj_a = load_demo_project("demo_industrial")
        proj_b = load_demo_project("demo_tech_saas")
        proj_b.id = "second"
        size_a = len(proj_a.model_dump_json().encode("utf-8"))
        size_b = len(proj_b.model_dump_json().encode("utf-8"))
        # Allow either single study cleanly, reject holding both simultaneously.
        js = _BudgetJS(byte_limit=max(size_a, size_b) + 4096)
        repo = IndexedDBRepository(js_module=js)

        await repo.save(proj_a)
        with pytest.raises(StorageError, match="Quota"):
            await repo.save(proj_b)

        # Existing record must stay intact.
        reloaded = await repo.get(proj_a.id)
        assert reloaded is not None
        assert reloaded.name.en == proj_a.name.en

        # Deleting proj_a frees quota so proj_b succeeds.
        await repo.delete(proj_a.id)
        await repo.save(proj_b)
        assert [p.id for p in await repo.list_projects()] == ["second"]

    asyncio.run(_run())


def _read_png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data.startswith(PNG_SIG), f"{path} is not a valid PNG"
    assert data[12:16] == b"IHDR"
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def test_pwa_manifest_and_icons_valid() -> None:
    """Validate `assets/manifest.json` schema and all generated PWA PNG icons."""
    manifest_path = ASSETS_DIR / "manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert manifest["short_name"] == "TOP"
    assert manifest["display"] == "standalone"
    assert manifest["start_url"] == "."
    assert manifest["scope"] == "."
    assert manifest["theme_color"] == "#0B1A33"
    assert manifest["background_color"] == "#F6F5F0"

    purposes = {entry["purpose"] for entry in manifest["icons"]}
    assert {"any", "maskable"}.issubset(purposes)

    for entry in manifest["icons"]:
        icon_file = ASSETS_DIR / entry["src"]
        assert icon_file.is_file(), f"Missing manifest icon: {icon_file}"
        expected = int(entry["sizes"].split("x")[0])
        assert _read_png_dimensions(icon_file) == (expected, expected)

    assert _read_png_dimensions(ASSETS_DIR / "favicon.png") == (64, 64)
    assert _read_png_dimensions(ASSETS_DIR / "icon.png") == (512, 512)
    assert _read_png_dimensions(ASSETS_DIR / "icon_web.png") == (512, 512)


def test_web_build_postprocess_generates_offline_sw_and_patches_html(tmp_path: Path) -> None:
    """Verify `postprocess_web_build` patches index.html, worker, manifest, and offline SW."""
    build_web_mod = _load_build_web_module()
    web_dir = tmp_path / "web"
    for rel_dir in ("assets/app", "pyodide", "canvaskit/chromium", "fonts", "icons"):
        (web_dir / rel_dir).mkdir(parents=True, exist_ok=True)

    (web_dir / "index.html").write_text(
        "<!DOCTYPE html><html><head>\n"
        '  <base href="/TOP/">\n'
        '  <meta charset="UTF-8">\n'
        '  <meta name="description" content="">\n'
        "  <title>TOP</title>\n"
        '  <script>var flet = { canvasKitBaseUrl: "/canvaskit/", '
        'pyodideUrl: "https://cdn.jsdelivr.net/pyodide/v314.0.3/full/pyodide.mjs" };'
        "</script>\n"
        "</head><body>\n"
        '  <script src="flutter_bootstrap.js" async=""></script>\n'
        "</body></html>\n",
        encoding="utf-8",
    )
    (web_dir / "main.dart.js").write_bytes(b"x" * 1000)
    (web_dir / "python-worker.js").write_text(
        "self.initPyodide = async function () {};", encoding="utf-8"
    )
    (web_dir / "assets/app/app.zip").write_bytes(b"PK\x03\x04dummy")
    (web_dir / "pyodide/pyodide.mjs").write_text("export {};", encoding="utf-8")
    (web_dir / "canvaskit/chromium/canvaskit.js").write_bytes(b"c" * 200)
    (web_dir / "canvaskit/chromium/canvaskit.wasm").write_bytes(b"\x00asm\x01\x00\x00\x00")
    (web_dir / "canvaskit/canvaskit.js").write_bytes(b"f" * 300)
    (web_dir / "canvaskit/canvaskit.wasm").write_bytes(b"\x00asm" + b"a" * 500)
    (web_dir / "fonts/Vazirmatn-Regular.ttf").write_bytes(b"\x00\x01\x00\x00")
    (web_dir / "icons/Icon-192.png").write_bytes(PNG_SIG)

    # Chromium CanvasKit only should be counted in baseline; extra delta tracked separately.
    expected = build_web_mod._estimate_startup_bytes(web_dir)
    delta = build_web_mod._estimate_canvaskit_delta(web_dir)
    assert delta == (300 + 504) - (200 + 8)
    assert expected < expected + delta

    metrics = build_web_mod.postprocess_web_build(web_dir, app_version="1.0.0")
    assert metrics["total_bytes"] > 0
    assert metrics["file_count"] >= 9

    html = (web_dir / "index.html").read_text(encoding="utf-8")
    assert 'canvasKitBaseUrl: "canvaskit/"' in html
    assert 'pyodideUrl: "./pyodide/pyodide.mjs"' in html
    assert '<meta name="theme-color" content="#0B1A33">' in html
    assert "<title>TOP — توجیه اقتصادی پروژه</title>" in html
    assert 'id="top-loader-style"' in html
    assert 'id="top-loader"' in html
    assert 'id="top-loader-panel"' in html
    assert 'id="top-loader-fill"' in html
    assert "top-loader-ready" in html
    assert "@keyframes topPulse" in html
    assert 'id="top-pwa-loader-script"' in html
    assert 'id="top-pwa-sw-register"' in html
    assert 'register("flutter_service_worker.js")' in html
    assert 'indexOf("COMFAR III")' in html

    # Loader must not display any status/title/stats text during startup.
    assert "top-loader-stats" not in html
    assert "top-loader-status" not in html
    assert "top-loader-title" not in html
    assert "top-loader-sub" not in html
    assert "پایتون" not in html
    assert "در حال بارگذاری" not in html
    assert "مگابایت" not in html

    worker = (web_dir / "python-worker.js").read_text(encoding="utf-8")
    assert "/* top-pwa-worker-progress */" in worker
    assert 'BroadcastChannel("top-pwa-progress")' in worker
    assert build_web_mod.patch_python_worker_js(worker) == worker

    sw = (web_dir / "flutter_service_worker.js").read_text(encoding="utf-8")
    assert "top-pwa-v1.0.0-" in sw
    assert "req.mode === 'navigate'" in sw
    assert "assets/app/app.zip" in sw
    assert "pyodide/pyodide.mjs" in sw
    assert "canvaskit/canvaskit.wasm" in sw
    assert "fonts/Vazirmatn-Regular.ttf" in sw
    assert "caches.match(" in sw


def test_worker_blob_download_returns_false_without_document() -> None:
    """Confirm Web Worker environments without `document` fall back cleanly to FilePicker."""
    from ui.utils.download import trigger_browser_blob_download

    class _WorkerJS:
        pass

    assert (
        trigger_browser_blob_download(
            "out.html", b"<h1>ok</h1>", "text/html", js_module=_WorkerJS()
        )
        is False
    )


def test_pdf_and_html_export_persian_and_helvetica_fallback() -> None:
    """Verify PDF summary never crashes without TTF or with Persian text."""
    from core.export import html_pdf_reporter

    proj = load_demo_project("demo_industrial")
    proj.name = BilingualText(en="طرح صنعتی آزمایشی — تست", fa="طرح صنعتی آزمایشی")

    orig_bundled = html_pdf_reporter._BUNDLED_FONT
    orig_assets = html_pdf_reporter._ASSETS_FONT
    try:
        html_pdf_reporter._BUNDLED_FONT = Path("/nonexistent/font.ttf")
        html_pdf_reporter._ASSETS_FONT = Path("/nonexistent/font.ttf")
        pdf_fallback = html_pdf_reporter.generate_summary_pdf_bytes(proj, language="fa")
        assert pdf_fallback.startswith(b"%PDF")
    finally:
        html_pdf_reporter._BUNDLED_FONT = orig_bundled
        html_pdf_reporter._ASSETS_FONT = orig_assets

    pdf_ttf = html_pdf_reporter.generate_summary_pdf_bytes(proj, language="fa")
    html_bytes = html_pdf_reporter.generate_html_report_bytes(
        proj, language="fa", persian_digits=True
    )
    assert pdf_ttf.startswith(b"%PDF")
    assert b"@font-face" in html_bytes
    assert b"window.print()" in html_bytes
    assert b'dir="ltr" style="direction:ltr"' in html_bytes
    assert b"<colgroup>" in html_bytes
    assert b'class="cover-logo"' in html_bytes


def test_release_version_consistency() -> None:
    """Verify v1.0.0 version sync and required Phase 8 release documentation."""
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "1.0.0"
    assert __version__ == "1.0.0"
    for rel in (
        "docs/user_guide_en.md",
        "docs/user_guide_fa.md",
        "docs/browser_storage_and_pyodide.md",
        "CHANGELOG.md",
    ):
        assert (ROOT / rel).is_file(), f"Missing release artifact: {rel}"
