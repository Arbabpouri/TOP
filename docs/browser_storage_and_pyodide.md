# Browser Storage & Pyodide

## Architecture & Repository Contract
All persistence flows through `ProjectRepository` (`src/core/storage/base.py`), exposing async CRUD for projects, custom templates, and point-in-time snapshots, with typed `StorageError(code=...)` failures (`not_found`, `invalid_data`, `quota_exceeded`, `private_mode`, `unavailable`, `io_error`).

`get_repository()` (`src/core/storage/__init__.py`) selects the adapter by platform (`sys.platform == "emscripten"` or explicit `is_web`):
- **Web (`IndexedDBRepository`, `src/core/storage/web_indexeddb.py`):** stores data in browser IndexedDB database `top` (`version = 1`) across object stores `projects`, `templates`, and `snapshots`. Imports Pyodide `js` and `pyodide.ffi` lazily inside runtime helpers so non-browser environments and tests import the module cleanly. Classifies browser `QuotaExceededError` and `SecurityError`/private-browsing failures into typed `StorageError` codes.
- **Desktop/Linux (`SQLiteRepository`, `src/core/storage/desktop_sqlite.py`):** uses stdlib `sqlite3` (default `~/.local/share/top/top.db`, configurable `db_path`) with identical serialization and parity tests.
- **Tests (`MemoryRepository`, `src/core/storage/memory.py`):** deterministic in-memory store.
- **UI preferences:** lightweight preferences (`language`, `theme`, `calendar`, `persian_digits`) are persisted via Flet's `page.shared_preferences` (`localStorage` on web).

## Portable File Formats & Schema Migrations
- **Projects:** `.cmf.json` (`serialize_project`, `deserialize_project` in `src/core/storage/serializer.py`).
- **Templates:** `.cmftemplate.json` (`serialize_template`, `deserialize_template`).
- **Versioning:** every payload carries `schema_version` (currently `1`). `migrate_project_payload` and `migrate_template_payload` run registered `from_version -> from_version + 1` migration hooks (`register_project_migration`, `register_template_migration`), rejecting unknown future versions with `SerializationError`.

## Privacy, Offline & WASM Constraints
- **Privacy:** data never leaves the browser. Clearing site data deletes IndexedDB stores — export `.cmf.json` backups regularly.
- **Offline:** PWA caching arrives in Phase 8.
- **WASM constraints:** `src/core/` uses only stdlib and `pydantic` v2; no `flet`, `scipy`, `numpy`, `pandas`, or blocking network calls.

_Updated through Phase 2._
