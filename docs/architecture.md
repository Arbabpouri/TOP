# Architecture

## Layers
```mermaid
flowchart TD
  UI["ui/ (Flet views, components, dialogs)"] --> VM["ui/state (AppState, Undo)"]
  VM --> CORE
  subgraph CORE["core/ (headless, pure Python)"]
    D[domain] --> E[engine]
    M[math/solvers] --> E
    T[templates] --> D
    S[storage] --> D
    X[export] --> E
  end
  I18N["i18n/"] --> UI
```
`core/` never imports `flet`.

## Deployment topology (current scope: web only)
```mermaid
flowchart LR
  Dev[push to main] --> GHA[GitHub Actions: flet build web]
  GHA --> Pages[GitHub Pages static hosting]
  Pages --> Browser["User browser: Flet + Pyodide WASM\nIndexedDB local data"]
```
No backend; all computation and storage happen in the user's browser. Desktop/mobile are deferred but the codebase stays platform-neutral.

## Directory layout
See repository `README.md` and `.agents/AGENT_INDEX.md`. Source lives in `src/` (`core/`, `i18n/`, `ui/`, `main.py`), assets in `assets/`.

## Dependency policy
Pyodide-safe runtime dependencies only (see `.agents/rules/01_architecture_and_wasm.md`). Approved: `flet`, `pydantic`, `openpyxl`, `fpdf2`, `jdatetime`.

_Updated per phase._
