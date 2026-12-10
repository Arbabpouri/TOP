# Rule 05 — Testing & Definition of Done

## Mandatory checks before declaring a phase done
```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src/core
uv run pytest --cov=src/core --cov-report=term-missing
```
All must pass. From Phase 8 (and whenever UI/deploy changes): `uv run flet build web` must succeed.

## Test policy
- Every engine formula has a hand-verified expected value (cite source/derivation in the test docstring).
- Property/edge tests: zero MDC, zero-length grace, single-period horizon, 40-year horizon, negative cash flows, no-solution IRR.
- `core/` coverage target ≥ 90 %.
- i18n parity test: `en.json` keys == `fa.json` keys.
- Tests never touch the network or real user data directories (use `tmp_path`).

## Definition of Done (generic; each phase file adds specifics)
- [ ] Scope limited to the requested phase
- [ ] Work on dedicated `feat/phase-XX-*` branch from `develop`
- [ ] Lint, format, type-check, tests all green
- [ ] No forbidden dependency introduced; `core/` has zero `flet` imports
- [ ] Docs (`docs/`, EN & FA user guides + screenshots if UI changed) + `CHANGELOG.md` + `phases/README.md` updated
- [ ] `README.md` and `README.fa.md` updated if the new feature or change affects user-facing capabilities, setup, or project overview
- [ ] Conventional Commits used
- [ ] Web build still succeeds (when app code exists)
- [ ] Summary reported to user; agent STOPS and waits for next instruction
