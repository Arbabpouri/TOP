<div align="center">

🌐 **English** · [فارسی (Persian)](README.fa.md)

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/logo_mark_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/logo/logo_mark_light.png">
  <img alt="TOP — Project Economic Feasibility Logo" src="docs/images/logo/logo_mark_light.png" width="124">
</picture>

# TOP — Project Economic Feasibility

**Client-side UNIDO COMFAR III feasibility study & financial modeling web app in Python + Flet (Pyodide WebAssembly)**

[![Version](https://img.shields.io/badge/version-1.0.0-1E3A5F?style=flat-square)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat-square)](pyproject.toml)
[![Flet](https://img.shields.io/badge/UI-Flet%20%2B%20Pyodide%20WASM-02569B?style=flat-square)](https://flet.dev)
[![Methodology](https://img.shields.io/badge/methodology-UNIDO%20COMFAR%20III-0F62FE?style=flat-square)](docs/unido_financial_methodology.md)
[![License](https://img.shields.io/badge/license-MIT-16A34A?style=flat-square)](LICENSE)
[![CI](https://github.com/Arbabpouri/TOP/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbabpouri/TOP/actions/workflows/ci.yml)

[**Launch Online App**](https://arbabpouri.github.io/TOP/) · [**Visual User Guide (Page-by-Page)**](docs/guide/en/README.md) · [**راهنمای تصویری فارسی**](docs/guide/fa/README.md) · [**Architecture**](docs/architecture.md) · [**Methodology**](docs/unido_financial_methodology.md)

<br>

<img src="docs/images/hero_results_en.png" alt="TOP Results Workspace — KPI Ribbon and UNIDO Financial Schedules" width="900">

</div>

---

## Overview

**TOP** (*توجیه اقتصادی پروژه* — Project Economic Feasibility) is a **100% client-side** feasibility-study and financial-modeling application built around the **UNIDO COMFAR III** methodology.

Everything runs directly inside your browser via **Python 3.12 + Flet + Pyodide WebAssembly** with zero backend servers:
- **Privacy by design:** Your financial models never leave your browser and are persisted locally in **IndexedDB**.
- **Installable Offline PWA:** After the first load, a Cache-First Service Worker caches the WASM runtime, CanvasKit renderer, icons, and `Vazirmatn` fonts so you can install and run TOP offline.
- **Mathematically strict:** Pure-Python UNIDO engine enforcing the Balance Sheet identity (`|Assets − (Liabilities + Equity)| < 1e-4`) in every single period.

<details>
<summary><b>Preview: Native Bilingual Persian (RTL, Jalali, Dark Theme)</b></summary>
<br>
<p align="center">
  <img src="docs/images/results_dark_fa.png" alt="TOP Dark Theme in Persian RTL with Jalali Calendar" width="860">
</p>
</details>

---

## Live Online App

- **Web App (GitHub Pages):** <https://arbabpouri.github.io/TOP/>
- **Delivery Scope:** Currently focused on the **online web / PWA** build for public testing and zero-install usage. Native desktop/mobile installers are deferred while keeping the codebase cross-platform.

---

## Key Capabilities

| Area | Highlights |
|---|---|
| **UNIDO Calculation Engine** | Pure-Python pipeline (zero SciPy/NumPy) covering **11 standard financial schedules + Economic Cost-Benefit Analysis (`ENPV`, `EIRR`, `B/C Ratio`)**, Constant vs. Current prices, New vs. Expansion (incremental) studies, and strict Balance Sheet verification in every period. |
| **10 Input Modules & 4 Drivers** | Setup & Horizon (`C + P`), Currency/FX/Escalation, Fixed Investment (`CapEx` with 6 depreciation methods), Production & Sales, Operating Costs (`OpEx` fixed/variable split), Working Capital (`MDC` days), Financing & **Loan Wizard** (IDC capitalization, overdraft solver), Taxes & Incentives (brackets, holidays, loss carry-forward, legal reserve), Discounting & **WACC Helper**, and Scenarios. Supports **Direct**, **Unit-Based**, **Percentage-Linked**, and **4-Factor Formula** drivers. |
| **Spreadsheet & Model Explorer** | Sticky-column grids, row tools (`Fill Right`, `Prod Fill`, `Growth %`, `Interpolate`, `Scale`, `Clear`), **TSV Copy/Paste** directly with Excel/Sheets (accepting Latin, Persian, and Arabic digits), `Ctrl+Z` / `Ctrl+Y` Undo/Redo, and customizable analytical tree CRUD. |
| **Charts, Sensitivity & Risk** | **Spider Sensitivity** (`-30%..+30%` + custom node sweep), exact Brent root-finding **Switching Values** (`NPV = 0`), **2D NPV/IRR Heatmap**, **Break-Even Utilization**, **Cash Flow & Cumulative Payback** curves, Cost Breakdown, **Scenario Manager** (`Base`, `Optimistic`, `Pessimistic`, `High Inflation`, custom), and vector **SVG** export. |
| **Exports & Portability** | 100% browser-side downloads: multi-sheet **Excel (`.xlsx`)** with RTL worksheet mirroring in Persian, self-contained **HTML5 Print-to-PDF Report (`.html`)** with embedded SVG charts, **Executive PDF Summary (`.pdf`)**, `.cmf.json` project backups, and `.cmftemplate.json` custom templates. |
| **Demos & Sector Templates** | **3 balance-verified demo studies** (`demo_industrial`, `demo_tech_saas`, `demo_agriculture`) and **8 bilingual sector templates** (`industrial`, `agriculture`, `tech_saas`, `real_estate`, `tourism`, `services_medical`, `energy_infra`, `blank_custom`). |
| **Bilingual EN/FA & Themes** | Instant **English (LTR) ↔ فارسی (RTL)** switching, **Gregorian ↔ Jalali** (`jdatetime`) calendars, **Latin (`123`) ↔ Persian (`۱۲۳`)** numerals, bundled `Vazirmatn` fonts, and **Light / Dark** COMFAR themes. |

---

## Visual User Documentation (Page-by-Page)

Follow the illustrated step-by-step manual with real application screenshots (available in **English** and **Persian**):

| Page | Topic | English | فارسی |
|---|---|---|---|
| **Index** | Guide Overview & Navigation | [Guide Index](docs/guide/en/README.md) | [فهرست راهنما](docs/guide/fa/README.md) |
| **Page 1** | Getting Started, Demos, Sector Templates & Offline PWA | [01 · Getting Started](docs/guide/en/01-getting-started.md) | [۰۱ · شروع سریع و قالب‌ها](docs/guide/fa/01-getting-started.md) |
| **Page 2** | Interface Layout, Bilingual RTL, Themes & Model Explorer | [02 · Interface & RTL](docs/guide/en/02-interface-and-localization.md) | [۰۲ · محیط کاربری و بومی‌سازی](docs/guide/fa/02-interface-and-localization.md) |
| **Page 3** | Project Setup, Horizon (`C+P`), Capacity & Multi-Currency | [03 · Setup & Currency](docs/guide/en/03-project-setup-and-currency.md) | [۰۳ · تنظیمات طرح و ارز](docs/guide/fa/03-project-setup-and-currency.md) |
| **Page 4** | Data Entry Grid, 4 Drivers, CapEx/OpEx, Loans & Taxes | [04 · Data Input & Grid](docs/guide/en/04-data-input-and-grid.md) | [۰۴ · ورود داده، وام و مالیات](docs/guide/fa/04-data-input-and-grid.md) |
| **Page 5** | Running Calculations, KPI Ribbon & 11+1 UNIDO Schedules | [05 · Results & Schedules](docs/guide/en/05-calculation-and-results.md) | [۰۵ · محاسبه، KPI و جداول](docs/guide/fa/05-calculation-and-results.md) |
| **Page 6** | Spider Diagrams, Switching Values, Heatmaps & Scenarios | [06 · Charts & Risk](docs/guide/en/06-charts-sensitivity-scenarios.md) | [۰۶ · نمودارها و تحلیل ریسک](docs/guide/fa/06-charts-sensitivity-scenarios.md) |
| **Page 7** | Excel, HTML/PDF Reports, `.cmf.json` Backups & Privacy | [07 · Exports & Backups](docs/guide/en/07-exports-and-backups.md) | [۰۷ · خروجی‌ها و پشتیبان‌گیری](docs/guide/fa/07-exports-and-backups.md) |

> Quick single-page summaries are also available in [docs/user_guide_en.md](docs/user_guide_en.md) and [docs/user_guide_fa.md](docs/user_guide_fa.md).

---

## Architecture & Tech Stack

TOP uses **Clean Architecture + MVVM** with strict isolation between headless financial logic and the Flet UI:

```text
ui/ (Flet views, components, dialogs) ──► ui/state/ (AppState, Undo) ──► core/ (100% headless pure Python)
                                                                            ├── domain/     (Pydantic v2 models)
                                                                            ├── math/       (npv, pmt, brentq, irr, mirr)
                                                                            ├── engine/     (11+1 UNIDO pipeline)
                                                                            ├── templates/  (8 sector JSON templates)
                                                                            ├── demo/       (3 verified demo studies)
                                                                            ├── storage/    (IndexedDB, SQLite, Memory)
                                                                            └── export/     (Excel, HTML, PDF, SVG)
```

- **Runtime dependencies (Pyodide-safe):** `flet`, `pydantic`, `openpyxl`, `fpdf2`, `jdatetime` — zero `scipy`, `numpy`, `pandas`, `matplotlib`, or `weasyprint`.
- **Technical docs:** [Architecture](docs/architecture.md) · [UNIDO Methodology](docs/unido_financial_methodology.md) · [Browser Storage & Pyodide](docs/browser_storage_and_pyodide.md) · [Custom Templates](docs/custom_templates_guide.md) · [ADRs](docs/adr/)

---

## Quick Start (Developers)

**Prerequisites:** Python 3.12+, [`uv`](https://docs.astral.sh/uv/), Git.

```bash
# 1. Clone & install dependencies
git clone https://github.com/Arbabpouri/TOP.git && cd TOP
uv sync

# 2. Run quality checks (lint, format, type-check, unit & engine tests)
uv run ruff check .
uv run ruff format --check .
uv run mypy src/core
uv run pytest --cov=src/core --cov-report=term-missing

# 3. Run the web app locally
uv run --with "flet-cli>=0.86,<1.0" --with "flet-web>=0.86,<1.0" flet run --web src/main.py

# 4. Build the self-hosted offline PWA web bundle (output -> build/web)
uv run --with "flet-cli>=0.86,<1.0" --with "flet-web>=0.86,<1.0" python scripts/build_web.py --base-url "/TOP/"
```

Full developer instructions: [docs/developer_setup.md](docs/developer_setup.md).

---

## Project Roadmap (v1.0.0)

All 8 planned delivery phases are complete — see [phases/README.md](phases/README.md) and [CHANGELOG.md](CHANGELOG.md):

| Phase | Deliverable | Status |
|---|---|---|
| **0** | Bootstrap, governance, CI & Pages pipeline | ✅ Completed |
| **1** | Flet shell, Light/Dark themes, EN/FA RTL, Jalali & `Vazirmatn` | ✅ Completed |
| **2** | Domain models, 8 sector templates, IndexedDB / SQLite storage | ✅ Completed |
| **3** | Pure-Python UNIDO COMFAR III financial & economic engine | ✅ Completed |
| **4** | Spreadsheet grid, Undo/Redo, TSV paste & 10 input modules | ✅ Completed |
| **5** | Calculation execution, KPI ribbon & 11+1 UNIDO schedules | ✅ Completed |
| **6** | Interactive charts, Spider/Brent switching, 2D heatmap & scenarios | ✅ Completed |
| **7** | Excel (`.xlsx`), HTML/PDF reports, Blob download & 3 demo studies | ✅ Completed |
| **8** | Self-hosted Pyodide PWA, Service Worker, CI/CD & **v1.0.0** release | ✅ Completed |

---

## Repository Layout

```text
.agents/     AI engineering rules, skills & SOP workflows
assets/      Bundled Vazirmatn fonts, PWA manifest & generated icons
docs/        Architecture, UNIDO formulas, ADRs & illustrated page-by-page user guides
phases/      Phase specifications and completion tracker
scripts/     Web PWA build (build_web.py) & deterministic icon generator
src/         Application source (core/, i18n/, ui/, main.py)
tests/       Automated pytest suite (math, engine, storage, i18n, UI, PWA)
```

---

## Brand Marks

Adaptive light/dark transparent brand marks used across the PWA shell, splash screens, and Persian/English documentation:

| App Icon Mark | Persian Wordmark («تاپ · توجیه طرح اقتصادی») |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/logo_mark_dark.png"><source media="(prefers-color-scheme: light)" srcset="docs/images/logo/logo_mark_light.png"><img alt="TOP Icon Mark" src="docs/images/logo/logo_mark_light.png" width="120"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/logo_wordmark_dark.png"><source media="(prefers-color-scheme: light)" srcset="docs/images/logo/logo_wordmark_light.png"><img alt="TOP Persian Wordmark" src="docs/images/logo/logo_wordmark_light.png" width="110"></picture> |

---

## Contributing & License

- Branching model: `main` ← `develop` ← `<type>/<topic>` (Conventional Commits). See [CONTRIBUTING.md](CONTRIBUTING.md).
- Licensed under the **MIT License** — see [LICENSE](LICENSE).
