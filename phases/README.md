# TOP — Phase Tracker

Project: **TOP** (توجیه اقتصادی پروژه). Delivery target now: **online web version** (GitHub Pages) for public testing.

Rule: implement **only** the phase the user requests; each phase = its own branch from `develop`; PR into `develop`.

| Phase | Spec | Branch | Status | Depends on |
|---|---|---|---|---|
| 0 | [Bootstrap & governance](phase_00_bootstrap_governance.md) | `feat/phase-00-bootstrap` | ✅ Completed (pending PR merge) | — |
| 1 | [Flet shell, theme, i18n](phase_01_flet_shell_theme_i18n.md) | `feat/phase-01-flet-shell` | ⬜ Not started | 0 |
| 2 | [Domain, templates, storage](phase_02_domain_templates_storage.md) | `feat/phase-02-domain-storage` | ⬜ Not started | 0 |
| 3 | [UNIDO financial engine](phase_03_unido_financial_engine.md) | `feat/phase-03-unido-engine` | ⬜ Not started | 2 |
| 4 | [Spreadsheet grid & inputs](phase_04_spreadsheet_grid_inputs.md) | `feat/phase-04-grid-inputs` | ⬜ Not started | 1, 2, 3 |
| 5 | [Results, KPIs, schedules](phase_05_results_kpi_schedules.md) | `feat/phase-05-results` | ⬜ Not started | 3, 4 |
| 6 | [Charts, sensitivity, risk](phase_06_charts_sensitivity_risk.md) | `feat/phase-06-charts-risk` | ⬜ Not started | 3, 5 |
| 7 | [Exports & demo projects](phase_07_exports_excel_pdf_demo.md) | `feat/phase-07-exports-demo` | ⬜ Not started | 5, 6 |
| 8 | [PWA/WASM, CI/CD polish, v1.0.0](phase_08_pwa_wasm_cicd_polish.md) | `feat/phase-08-pwa-release` | ⬜ Not started | all |

Status legend: ⬜ Not started · 🟦 In progress · ✅ Completed

> Note: Phase 1 only needs Phase 0 and may be run before 2/3. The web deploy pipeline exists from Phase 0, so every merged phase becomes testable online after release to `main`.

## Deferred (not in current scope)
Desktop (Linux/Windows/macOS) and mobile (Android/iOS) builds; native installers.
