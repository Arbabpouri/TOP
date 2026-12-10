# Architecture

## Layers
```mermaid
flowchart TD
  UI["ui/ (Flet views, components, dialogs)"] --> VM["ui/state (AppState, Undo)"]
  VM --> CORE
  subgraph CORE["core/ (headless, pure Python)"]
    D[domain] --> E[engine]
    M[math/solvers] --> E
    T[templates] --> D
    S[storage] --> D
    X[export] --> E
  end
  I18N["i18n/"] --> UI
```
`core/` never imports `flet`.

## Deployment topology (current scope: web only)
```mermaid
flowchart LR
  Dev[push to main] --> GHA[GitHub Actions: flet build web]
  GHA --> Pages[GitHub Pages static hosting]
  Pages --> Browser["User browser: Flet + Pyodide WASM\nIndexedDB local data"]
```
No backend; all computation and storage happen in the user's browser. Desktop/mobile are deferred but the codebase stays platform-neutral.

## Directory layout
See repository `README.md` and `.agents/AGENT_INDEX.md`. Source lives in `src/` (`core/`, `i18n/`, `ui/`, `main.py`), assets in `assets/`.

### Phase 1 UI shell & localization modules
- `src/main.py`: async Flet entrypoint (`ft.run`), preference persistence via `page.shared_preferences`, responsive layout (`>= 1024 px` docked tree / `< 1024 px` `NavigationDrawer`), and live theme/RTL switching.
- `src/ui/theme.py`: COMFAR Light/Dark `ThemeTokens`, semantic `StatusDotColors`, bundled `Vazirmatn` font registration (`assets/fonts/`), and Material 3 `build_flet_theme`.
- `src/ui/state/app_state.py`: observable `AppState` ViewModel holding active language, theme mode, calendar (`gregorian`/`jalali`), numeral mode, workspace mode (`data_input`/`calculate`/`results`/`charts`), selected navigation node, and responsive breakpoint state.
- `src/ui/components/`: pure view components (`TopBar`, `ModeSwitcher`, `NavTree`, `StatusBar`) reading from `AppState` and `I18nManager` without hard-coded strings or colors.
- `src/i18n/`: `I18nManager` with EN/FA catalogs (`en.json`, `fa.json`), English fallback, Persian/Arabic digit normalization (`normalize_digits`, `parse_localized_number`), display formatting (`format_number`, `to_persian_digits`), and Jalali calendar helpers via `jdatetime`.

### Phase 2 headless domain, templates & storage (`src/core/`)
- `src/core/domain/`: Pydantic v2 strict models (`Horizon`, `CurrencyConfig`, 4-mode `DriverSpec`, `TreeNode`, `CapExItem`, `OpExItem`, `RevenueItem`, `WorkingCapitalConfig`, `FinancingConfig`/`LoanFacility`, `TaxConfig`, `DiscountingConfig`, `ScenarioConfig`, `Project` supporting `new` and `expansion` modes, and `CalculationResults`).
- `src/core/templates/`: JSON schema (`schema.json`), 8 built-in bilingual sector templates, and `TemplateRegistry` with custom template creation (`TemplateDefinition.from_project`) and project instantiation.
- `src/core/storage/`: `ProjectRepository` interface (`base.py`), portable `.cmf.json` / `.cmftemplate.json` serializer with `schema_version` migration hooks (`serializer.py`), `MemoryRepository`, `SQLiteRepository`, lazy-`js` `IndexedDBRepository`, and `get_repository()` factory.

### Phase 3 pure-Python math & UNIDO engine (`src/core/math/`, `src/core/engine/`)
- `src/core/math/solvers.py`: `npv`, `pmt`, `brentq`, `irr`, `mirr` returning typed `SolverResult` (zero SciPy/NumPy).
- `src/core/engine/`: modular pipeline (`escalation` -> `drivers` -> `depreciation` -> `operations` -> `working_capital` -> `debt` -> `overdraft` -> `statements` -> `dcf` -> `economic` -> `sensitivity`) orchestrated by `pipeline.py` (`run_financial_engine`, `run_incremental_analysis`), enforcing `AccountingImbalanceError` on every period.

### Phase 4 spreadsheet grid, undo stack & interactive inputs (`src/ui/`)
- `src/ui/state/undo.py`: bounded `UndoManager` snapshot stack, pure row transformation helpers (`fill_right`, `fill_production_only`, `apply_growth`, `interpolate_series`, `scale_series`, `clear_series`), TSV parser/formatter (EN/FA digits), and pure recursive tree CRUD functions.
- `src/ui/state/app_state.py`: binds active `Project`, `TemplateRegistry`, `UndoManager`, synced tree CRUD, autosave triggers, and status computation (`compute_module_statuses`).
- `src/ui/components/`: `SpreadsheetGrid` (sticky item column, right-aligned localized numerals, row tools, TSV paste/copy), `NodeInspector` (driver modes, currency, depreciation, useful life, variable share), `NavTree` (10 modules + analytical tree CRUD toolbar), `TopBar` (Projects dialog, Undo/Redo, dirty flag), and `StatusBar` (save state / storage error surface).
- `src/ui/views/` & `src/ui/dialogs/`: `ProjectSetupView`, `DataInputView`, `TaxesDiscountView` (with WACC helper), `open_project_manager_dialog`, `open_custom_node_dialog`, `open_loan_wizard_dialog`, and `open_paste_tsv_dialog`.

### Phase 5 results workspace, KPI ribbon & schedule viewer (`src/ui/`)
- `src/ui/state/app_state.py`: Calculate-mode wiring (`run_calculation`, `calc_state` stale/error tracking, Constant/Current price basis re-calculation, Financial/Economic toggle).
- `src/ui/components/kpi_ribbon.py`: responsive KPI summary cards (`build_kpi_card_specs`, `format_scaled_money`, `scale_divisor`) supporting `unit_scale` and EN/FA formatting.
- `src/ui/views/results_view.py`: read-only sticky-column viewer for all 11 UNIDO schedules plus `economic_analysis`, stale/imbalance/liquidity banners, schedule TSV export (`schedule_to_tsv`), Gregorian/Jalali period headers, and `unit_scale` formatting.
- `src/ui/components/status_bar.py`: calc-state (`up_to_date` / `stale` / `error` / `idle`) and balance verification indicators alongside storage state.

### Phase 6 charts, sensitivity & scenario analysis (`src/core/export/`, `src/ui/views/`)
- `src/core/export/svg_charts.py`: deterministic, Pyodide-safe pure-Python SVG generators (`render_spider_svg`, `render_breakeven_svg`, `render_cashflow_payback_svg`, `render_cost_breakdown_svg`) with `Vazirmatn` font support and zero Matplotlib/NumPy.
- `src/ui/views/charts_view.py`: Flet `ChartsView` using native `flet.canvas.Canvas` vector rendering + SVG copy across 4 sub-tabs: Spider diagram & `brentq` switching-values table (`discount_rate` clamped to `ScenarioConfig` bounds in `src/core/engine/sensitivity.py`), 2D sensitivity heatmap (`NPV`/`IRR`), Break-Even / Cash Flow & Cumulative Payback / CapEx-OpEx breakdown curves, and Scenario Manager (presets + custom side-by-side comparison).

### Phase 7 exports, reports & demo catalog (`src/core/export/`, `src/core/demo/`, `src/ui/`)
- `src/core/export/excel_exporter.py`: `export_project_to_excel_bytes(...)` generating an in-memory multi-sheet `openpyxl` workbook (Summary & KPIs, Scenario comparison, Assumptions & Inputs, and all 11+1 UNIDO schedules) with `rightToLeft` worksheet mirroring for Persian and accounting/percentage/ratio Excel number formats.
- `src/core/export/html_pdf_reporter.py`: `generate_html_report(...)` / `generate_html_report_bytes(...)` (self-contained HTML5/CSS3 print-to-PDF report with Vazirmatn, `@media print` pagination, switching values, scenario table, embedded SVG charts, and all 12 schedules) plus `generate_summary_pdf_bytes(...)` via `fpdf2`.
- `src/core/demo/`: 3 balance-verified demo studies (`demo_industrial`, `demo_tech_saas`, `demo_agriculture`) exposed through `ProjectManagerDialog`.
- `src/ui/utils/download.py` & `src/ui/dialogs/export_dialog.py`: client-side Pyodide Blob downloader (DOM `<a download>` with zero server) with `ft.FilePicker` fallback, wired via TopBar's Export button.

### Phase 8 PWA, WASM, CI/CD & v1.0.0 release (`assets/`, `scripts/`, `.github/workflows/`)
- `scripts/generate_pwa_icons.py` & `assets/manifest.json`: deterministic PNG icons (`192x192`, `512x512` `any`/`maskable`, Apple touch icon, favicon, light/dark splash) and standalone PWA manifest (`#1E3A5F` / `#F4F6F9`).
- `scripts/build_web.py`: self-hosted `--no-cdn` Flet + Pyodide WASM release build orchestrator that stages `assets/` cleanly, fixes relative `canvasKitBaseUrl` and `pyodideUrl` for subpath hosting (`/TOP/`), generates a Cache-First offline `flutter_service_worker.js`, and reports bundle size metrics (`79.47 MiB` across `103` files).
- `.github/workflows/ci.yml` & `.github/workflows/deploy-pages.yml`: full lint, format, `mypy src/core`, `mypy src`, `mypy scripts`, `pytest --cov`, PWA manifest integrity check, cached Flutter SDK, and automated GitHub Pages WASM deployment.
- `docs/user_guide_en.md`, `docs/user_guide_fa.md`, `docs/browser_storage_and_pyodide.md`, `CHANGELOG.md`: complete bilingual user documentation and `v1.0.0` release notes.

## Dependency policy
Pyodide-safe runtime dependencies only (see `.agents/rules/01_architecture_and_wasm.md`). Approved: `flet`, `pydantic`, `openpyxl`, `fpdf2`, `jdatetime`.

_Updated through Phase 8 (v1.0.0)._
