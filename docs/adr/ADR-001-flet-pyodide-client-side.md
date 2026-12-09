# ADR-001 — Client-side Flet + Pyodide web app

**Status:** Accepted

**Context:** The app must be testable online by many people with no server cost.
**Decision:** Build with Flet; ship `flet build web` (Pyodide WASM) as static files on GitHub Pages. All compute and storage run in the browser.
**Consequences:** Zero backend; larger first-load download; dependency restrictions (ADR-002); native targets deferred but kept possible.
