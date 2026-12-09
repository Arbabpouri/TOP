# Developer Setup

## Requirements
Python 3.12+, [uv](https://docs.astral.sh/uv/), git.

## Install & check
```bash
uv sync
uv run ruff check . && uv run ruff format --check .
uv run mypy src/core
uv run pytest --cov=src/core
```

## Run / build (from Phase 1)
```bash
uv run flet run --web src/main.py          # dev server in browser
uv run flet build web --base-url "/TOP/"   # static bundle -> build/web
```

## Workflow
1. `git checkout develop && git checkout -b feat/phase-XX-name`
2. Commit with Conventional Commits.
3. PR into `develop`; CI must pass.
4. Release: PR `develop → main` → auto-deploy to GitHub Pages (`https://arbabpouri.github.io/TOP/`).

## One-time GitHub setup
Settings → Pages → Source: **GitHub Actions**. Protect `main` and `develop` (PR + CI required).
