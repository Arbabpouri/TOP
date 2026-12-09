# Rule 01 — Architecture & WASM Safety

## Layering (Clean Architecture + MVVM)
```
ui/  ──►  core/        (ui may import core; core NEVER imports ui, flet, or i18n-UI code)
ui/state (ViewModel) ──► core services
```
- `src/core/` is 100% headless: runs under plain `pytest` with no Flet installed.
- UI components are dumb views; logic lives in `ui/state/` or `core/`.
- Storage is accessed only through the `ProjectRepository` interface (`core/storage/base.py`).

## Pyodide / WebAssembly dependency law
Runtime dependencies MUST be pure Python or have an official Pyodide wheel.
**Forbidden at runtime:** `scipy`, `numpy` (unless Pyodide-proven and approved by ADR), `pandas`, `matplotlib`, `weasyprint`, `PySide6`, anything with un-wheeled C extensions, `requests`-style blocking sockets, threads that assume OS processes.
**Allowed:** stdlib (`math`, `decimal`, `dataclasses`, `json`, `sqlite3` desktop only), `pydantic` v2 (Pyodide wheel), `openpyxl`, `fpdf2`, `jdatetime`, `flet`.
- Dev-only tools (pytest, ruff, mypy) live in the `dev` dependency group, never in runtime deps.
- Adding any runtime dependency requires: Pyodide compatibility check + note in `docs/architecture.md` + ADR if non-trivial.

## Platform detection
- Web detection via `page.web` / `sys.platform == "emscripten"` only inside `core/storage` factory and `ui` bootstrap.
- Code must behave identically on web and desktop (same float math, same results).

## Performance
- Full engine run < 50 ms for a 40-year horizon on desktop; must not block the UI thread noticeably in-browser.
- No network calls at runtime (offline-first). Fonts/assets are bundled.

## Current delivery scope
Only the **web** target is built/deployed for now. Keep code cross-platform-compatible, but do not add native build jobs or native-only features until the user requests it.
