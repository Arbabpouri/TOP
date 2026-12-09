# Changelog

All notable changes to **TOP** are documented here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- Phase 1: Flet web shell (`src/main.py`), COMFAR Light/Dark theme tokens (`src/ui/theme.py`), observable `AppState`, top bar / mode switcher / collapsible 280 px navigation tree with status dots / status bar / responsive drawer (`< 1024 px`), EN/FA i18n manager (`src/i18n/`) with live `page.rtl` mirroring, bundled `Vazirmatn` fonts (`assets/fonts/` + OFL license), Persian/Arabic digit normalizer & formatter, Jalali helpers (`jdatetime`), preference persistence (`page.shared_preferences`), and `tests/test_i18n_and_jalali.py`.
- Phase 0: project bootstrap — `.agents/` rules/skills/workflows, `phases/` specs and tracker, `docs/` skeleton with ADR-001..003, GitHub governance (PR/issue templates, CODEOWNERS), CI workflow, web-only GitHub Pages deploy workflow, `pyproject.toml` with Pyodide-safe dependencies.
