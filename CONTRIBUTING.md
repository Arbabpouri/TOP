# Contributing to TOP

## Setup
See [docs/developer_setup.md](docs/developer_setup.md).

## Branching
- `main` — production (auto-deploys web to GitHub Pages), protected.
- `develop` — integration.
- Every phase or update gets a **new branch from `develop`**: `feat/phase-XX-<name>`, `feat/<topic>`, `fix/<topic>`, `docs/<topic>`, `chore/<topic>`.
- Never commit directly to `main` or `develop`. Open a PR into `develop`; release via PR `develop → main`.

## Commits
[Conventional Commits](https://www.conventionalcommits.org/): `feat(engine): ...`, `fix(ui): ...`, `docs(adr): ...`, `test(balance): ...`, `ci(pages): ...`.

## Before opening a PR
```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy src/core
uv run pytest --cov=src/core
```
Update `CHANGELOG.md`, relevant `docs/` pages (including EN/FA user guides and screenshots if UI changed), `README.md` / `README.fa.md` (when new user-facing features require it), and `phases/README.md`.

## Hard rules
- `src/core/` must not import `flet`.
- Runtime dependencies must be Pyodide-safe (no SciPy/NumPy/Matplotlib/WeasyPrint).
- The balance sheet must balance in every period.
- All UI strings go through i18n (EN + FA key parity).

AI agents: read [.agents/AGENT_INDEX.md](.agents/AGENT_INDEX.md) first.
