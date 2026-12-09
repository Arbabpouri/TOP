# Browser Storage & Pyodide

- **Web:** user data in browser IndexedDB (db `top`: stores `projects`, `templates`, `snapshots`) via Pyodide `js` bridge; small prefs in `localStorage` (`page.client_storage`).
- **Desktop/mobile (deferred):** SQLite in the OS app-data directory.
- **Portable files:** `.cmf.json` (project), `.cmftemplate.json` (template), user-initiated import/export.
- **Privacy:** data never leaves the browser. Clearing site data deletes projects — users should export backups.
- **Offline:** PWA caching arrives in Phase 8.
- **WASM constraints:** pure-Python or Pyodide-wheel dependencies only; no threads/sockets assumptions.

_Implementation details added in Phases 2 and 8._
