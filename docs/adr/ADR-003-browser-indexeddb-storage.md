# ADR-003 — Browser IndexedDB storage

**Status:** Accepted

**Context:** Projects can be megabytes; privacy requires no server storage.
**Decision:** Repository pattern; web adapter uses IndexedDB (Pyodide `js` bridge), `localStorage` for preferences; SQLite adapter for future native targets; portable `.cmf.json` / `.cmftemplate.json` export/import.
**Consequences:** Data is per-browser; clearing site data loses it, so export/backup is promoted in the UI.
