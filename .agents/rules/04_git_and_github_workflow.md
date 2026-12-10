# Rule 04 — Git & GitHub Workflow

## Branches
- `main` — production; auto-deploys the web build to GitHub Pages. Protected. Only receives merges from `develop` (release) via PR.
- `develop` — integration branch; receives completed phases/updates via PR.
- Work branches (always created from latest `develop`):
  - `feat/phase-XX-<short-name>` — one branch per phase (e.g. `feat/phase-03-unido-engine`)
  - `feat/<topic>` — new functionality outside a phase
  - `fix/<topic>`, `docs/<topic>`, `chore/<topic>`, `ci/<topic>`, `refactor/<topic>`, `test/<topic>`

**Every phase AND every later update/fix gets a NEW branch. Never commit directly to `main` or `develop`.**

## Commits — Conventional Commits
`<type>(<scope>): <imperative summary>` — types: `feat fix docs test ci chore refactor perf build revert`.
Scopes: `engine ui core storage i18n export templates docs ci agents deps`.
Examples: `feat(engine): add Brent solver`, `docs(adr): add ADR-003`, `ci(pages): deploy web build`.
Small, logical commits; body explains *why* when non-obvious.

## Pull requests
- Target `develop` (never `main` directly, except release PR `develop → main`).
- Use `.github/PULL_REQUEST_TEMPLATE.md`; all checklist items must be honest.
- CI (`ruff`, `mypy core`, `pytest`) must be green.
- Squash or merge-commit is chosen by the user; the agent does not merge unless told.

## Per-phase & per-feature bookkeeping (required in the work branch)
1. Update status in `phases/README.md` (when completing or updating a phase).
2. Add entry under `[Unreleased]` in `CHANGELOG.md`.
3. **Feature & User Documentation (`docs/`):** Whenever any new feature, workflow, UI screen, module, or export is added, add or update its documentation in `docs/` if needed (including bilingual `docs/guide/en/` + `docs/guide/fa/` pages and `docs/user_guide_{en,fa}.md`, plus updated screenshots in `docs/images/` whenever UI or user-facing workflows change).
4. **Bilingual README (`README.md` & `README.fa.md`):** Whenever a user-facing feature, capability, supported template/export, architecture change, or milestone is added, mention/update it in `README.md` (English default) and `README.fa.md` (Persian) if necessary so the repository landing pages stay accurate and synchronized.

## Agent conduct
- Do not push, open PRs, merge, or tag unless the user asks. Commit locally on the phase branch and report.
- Never force-push shared branches. Never rewrite history on `main`/`develop`.
- Never commit secrets, `.env`, build outputs, or `*.db`.
