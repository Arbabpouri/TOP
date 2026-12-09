# Phase 0 — Bootstrap & Governance

**Branch:** `feat/phase-00-bootstrap` · **Commit:** `chore: bootstrap project governance, docs, phases and CI`

## Objective & prerequisites
Prepare the repo: agent rules, phase specs, docs skeleton, GitHub standards, CI and web-only deploy pipeline. **No application code.** Prerequisite: empty repo with `LICENSE`/`.gitignore`.

## Files created
`.agents/**`, `phases/**`, `docs/**` (+3 ADRs), `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `pyproject.toml`, `.gitignore` (extended), `.python-version`, `.github/workflows/{ci,deploy-pages}.yml`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/*`, `.github/CODEOWNERS`, placeholder `src/` and `tests/` package skeletons with a smoke test.

## Requirements
- Branching: `main` ← `develop` ← `feat/phase-XX-*`.
- CI: ruff, ruff format, mypy (core), pytest.
- Deploy: `flet build web` → GitHub Pages on push to `main` or manual dispatch; web only.
- Runtime deps Pyodide-safe only.

## Tests
`tests/test_smoke.py` imports the package and checks version.

## DoD
- [x] Everything above exists and is consistent
- [x] `uv run ruff check`, `ruff format --check`, `mypy src/core`, `pytest` pass
- [x] Phase 0 marked Completed in tracker
- [x] STOP and wait for next instruction

## Git
Work on `feat/phase-00-bootstrap`; PR → `develop`.
