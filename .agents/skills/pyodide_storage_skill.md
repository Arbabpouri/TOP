# Skill — Browser/Desktop Storage Parity

## Interface
`ProjectRepository` (`core/storage/base.py`): `list_projects`, `get`, `save`, `delete`, `list_templates`, `save_template`, `delete_template`, plus snapshot helpers. All methods return plain domain objects/dicts; errors are typed (`StorageError`).

## Adapters
- `web_indexeddb.py` — Pyodide `js` bridge to IndexedDB (database `top`, stores `projects`, `templates`, `snapshots`); `localStorage`/`page.client_storage` only for small prefs (theme, language, last project id).
- `desktop_sqlite.py` — `sqlite3` in the OS app-data dir (deferred target but kept at parity; testable on Linux).
- `memory.py` — in-memory adapter for tests.
- Factory `get_repository()` picks by platform.

## Parity rules
1. Same contract tests run against every adapter (`tests/test_storage_and_exports.py`, parametrized).
2. Browser-only code is isolated; import `js` lazily so desktop/tests never fail on import.
3. Serialize via `serializer.py` (`.cmf.json`, `.cmftemplate.json`) with `schema_version` and migrations.
4. Never send user data over the network. Export/import is user-initiated (FilePicker / Blob download).
5. Handle quota errors and private-mode failures gracefully with a visible status-bar message.
