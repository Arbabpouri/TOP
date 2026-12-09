# Workflow — Release the Online Web Version (GitHub Pages)

Scope: **web only** (Flet web + Pyodide, static hosting). No desktop/mobile artifacts.

## Local verification
```bash
uv sync
uv run ruff check . && uv run mypy src/core && uv run pytest
uv run flet build web --base-url "/TOP/"     # output in build/web
python -m http.server -d build/web 8000       # smoke-test in a browser
```
Check: app loads, EN/FA toggle, create/save project (IndexedDB), reload persists, no console errors, works with network throttled/offline after first load (from Phase 8).

## Release steps
1. All phase/update branches merged into `develop` through PRs (CI green).
2. Open PR `develop → main` titled `release: vX.Y.Z`; update `CHANGELOG.md`.
3. After merge, `deploy-pages.yml` builds and publishes to GitHub Pages automatically.
4. Verify the live URL: `https://arbabpouri.github.io/TOP/`.
5. Tag `vX.Y.Z` (only when the user asks).

## One-time repo setup (user action)
GitHub → Settings → Pages → Source: **GitHub Actions**. Protect `main` (require PR + CI).

## Test-before-main option
Manual run of `Deploy Web (GitHub Pages)` via *Actions → Run workflow* on any branch deploys that branch for online testing (note: Pages hosts one site at a time; the next deploy overwrites it).
