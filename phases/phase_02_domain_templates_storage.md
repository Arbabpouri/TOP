# Phase 2 — Domain Models, Templates, Storage

**Branch:** `feat/phase-02-domain-storage` · **Commit:** `feat(core): add domain models, sector templates and storage`

## Objective & prerequisites
Headless data layer. Prereq: Phase 0.

## Files
`src/core/domain/*` (Horizon, Currency/FX, Node tree, CapEx, OpEx, Revenue, WorkingCapital, Loan, Tax, Discounting, Scenario, Project, Results), `src/core/templates/{industrial,agriculture,tech_saas,real_estate,tourism,services_medical,energy_infra,blank_custom}.json` + `registry.py` + JSON schema, `src/core/storage/{base,memory,web_indexeddb,desktop_sqlite,serializer}.py`, `docs/browser_storage_and_pyodide.md` and `docs/custom_templates_guide.md` updates.

## Requirements
- Pydantic v2 models with validation (horizon n,m ≥ 1, m ≤ 40; rates; MDC ≥ 0; v ∈ [0,1]).
- 4 driver modes per leaf: direct, unit-based, percentage-linked, 4-factor formula.
- 8 bilingual templates (spec in blueprint §3.1); Project mode New vs Expansion.
- Repository interface + adapters (web IndexedDB via lazy `js` import; SQLite; memory); factory.
- `.cmf.json` / `.cmftemplate.json` with `schema_version` and migration hook.
- Custom template save/load.

## Tests
`test_custom_templates.py` (all templates load/validate), `test_storage_and_exports.py` (storage part, parametrized adapters, round-trip serializer, invalid files).

## DoD
- [ ] All 8 templates validate; round-trip lossless
- [ ] IndexedDB adapter isolated (importable without browser)
- [ ] Rule 05 checks pass; docs/CHANGELOG/tracker updated; STOP
