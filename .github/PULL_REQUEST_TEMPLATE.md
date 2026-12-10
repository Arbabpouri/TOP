## Summary
<!-- What and why. Link the phase spec (phases/phase_XX_*.md). -->

## Type
- [ ] feat  - [ ] fix  - [ ] docs  - [ ] ci/chore  - [ ] refactor  - [ ] test

## Checklist
- [ ] Branch created from `develop`; PR targets `develop`
- [ ] Scope limited to the requested phase/update
- [ ] `ruff check`, `ruff format --check`, `mypy src/core`, `pytest` pass
- [ ] **Balance Sheet check:** equilibrium holds in every period (if engine touched)
- [ ] **WASM compatibility:** no forbidden dependency; `core/` has no `flet` import
- [ ] **RTL check:** verified in EN and FA (if UI touched)
- [ ] Web build (`flet build web`) succeeds (if app code exists)
- [ ] Feature docs (`docs/`, EN/FA guides + screenshots if UI changed), `README.md` / `README.fa.md` (if needed), `CHANGELOG.md`, and `phases/README.md` updated
- [ ] Conventional Commits used

## Screenshots / notes
