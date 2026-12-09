# Phase 8 — PWA, WASM, CI/CD Polish, v1.0.0

**Branch:** `feat/phase-08-pwa-release` · **Commit:** `feat(web): finalize PWA, offline support and release pipeline`

## Prereq
Phases 0–7.

## Files
`assets/manifest.json`, icons, service-worker/offline config, `deploy-pages.yml` hardening, `docs/user_guide_en.md`, `docs/user_guide_fa.md`, `docs/browser_storage_and_pyodide.md` final, `CHANGELOG.md` v1.0.0.

## Requirements
- `flet build web` verified (Pyodide), bundle size recorded; PWA installable, offline after first load.
- IndexedDB stress test (large projects, quota errors).
- Pages deployment verified on live URL; Lighthouse PWA check noted.
- Full EN/FA user guides; final QA checklist; release PR `develop → main`, tag `v1.0.0` (when user approves).

## DoD
- [ ] Live online test version works end-to-end; all checks green; STOP
