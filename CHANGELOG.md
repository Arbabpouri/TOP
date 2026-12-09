# Changelog

All notable changes to **TOP** are documented here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- Phase 3: pure-Python UNIDO COMFAR III financial & economic engine — `src/core/math/solvers.py` (`npv`, `pmt`, `brentq`, `irr`, `mirr`), `src/core/engine/` stages (`escalation`, `drivers`, `depreciation`, `operations`, `working_capital`, `debt`, `overdraft`, `tax`, `statements`, `dcf`, `economic`, `sensitivity`, `pipeline`, `errors`), all 11 output schedules + Balance Sheet invariant enforcement (`< 1e-4`), expansion incremental analysis, complete `docs/unido_financial_methodology.md`, and 6 engine/solver test suites.
- Phase 2: headless Pydantic v2 domain models (`src/core/domain/`), 4 leaf driver modes (`direct`, `unit`, `percent`, `formula`), New vs Expansion project support, 8 bilingual sector templates + JSON schema + `TemplateRegistry` (`src/core/templates/`), `ProjectRepository` storage abstraction with `MemoryRepository`, `SQLiteRepository`, lazy-`js` Pyodide `IndexedDBRepository`, `.cmf.json` / `.cmftemplate.json` serializer with `schema_version` migration hooks (`src/core/storage/`), updated docs, and `tests/test_custom_templates.py` + `tests/test_storage_and_exports.py`.
- Phase 1: Flet web shell (`src/main.py`), COMFAR Light/Dark theme tokens (`src/ui/theme.py`), observable `AppState`, top bar / mode switcher / collapsible 280 px navigation tree with status dots / status bar / responsive drawer (`< 1024 px`), EN/FA i18n manager (`src/i18n/`) with live `page.rtl` mirroring, bundled `Vazirmatn` fonts (`assets/fonts/` + OFL license), Persian/Arabic digit normalizer & formatter, Jalali helpers (`jdatetime`), preference persistence (`page.shared_preferences`), and `tests/test_i18n_and_jalali.py`.
- Phase 0: project bootstrap — `.agents/` rules/skills/workflows, `phases/` specs and tracker, `docs/` skeleton with ADR-001..003, GitHub governance (PR/issue templates, CODEOWNERS), CI workflow, web-only GitHub Pages deploy workflow, `pyproject.toml` with Pyodide-safe dependencies.
