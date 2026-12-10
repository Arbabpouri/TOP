# TOP — Agent Index

**TOP** = "توجیه اقتصادی پروژه" (Project Economic Feasibility). A 100% client-side feasibility-study / financial-modeling app (UNIDO COMFAR III methodology) built with Python 3.12+ and Flet. **Current delivery target: online web version only (Flet web / Pyodide WASM, static hosting) for public online testing.** Desktop/mobile builds are deferred.

## Read order for every session
1. `phases/README.md` — find the phase the user asked for and its status.
2. `phases/phase_XX_*.md` — the self-contained spec for that phase.
3. `.agents/rules/*` — mandatory, always applicable.
4. `.agents/workflows/execute_phase.md` — the SOP to follow.
5. `.agents/skills/*` — only the ones relevant to the phase.

## Hard rules (summary)
- **Implement ONLY the phase the user names.** Never start the next phase on your own. Stop and report after finishing.
- Every phase/update lives on its **own branch** from `develop`; never commit directly to `main` or `develop`.
- `src/core/` never imports `flet`; no SciPy/NumPy/Matplotlib/WeasyPrint at runtime (Pyodide-safe only).
- Balance sheet must balance every period (`AccountingImbalanceError`).
- Conventional Commits; PR checklist; update `phases/README.md`, `CHANGELOG.md`, `docs/` (including EN/FA feature docs and screenshots when UI changes), and `README.md` / `README.fa.md` when a new feature warrants mentioning.
- Deployment: only the static **web** build to GitHub Pages. No native builds yet.

## Map
| Path | Purpose |
|---|---|
| `.agents/rules/` | Non-negotiable engineering rules |
| `.agents/skills/` | How-to patterns |
| `.agents/workflows/` | Step-by-step SOPs |
| `phases/` | Phase specs + tracker |
| `docs/` | Living documentation + ADRs |
| `src/` | Application code (`core/`, `i18n/`, `ui/`, `main.py`) |
| `tests/` | pytest suite |
