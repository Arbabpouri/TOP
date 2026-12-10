# TOP — User Guide (English)

> **Looking for the illustrated step-by-step manual?** See the **[Page-by-Page Visual User Guide (with screenshots)](guide/en/README.md)** · **[نسخه فارسی راهنما](guide/fa/README.md)**.

**TOP (توجیه اقتصادی پروژه)** is a 100% client-side project economic feasibility study web application implementing the **UNIDO COMFAR III** methodology. All calculations run locally in your browser inside Python/Pyodide WebAssembly, and all project data stays inside your browser's IndexedDB storage.

---

## 1. Quick Start & Demo Projects
1. Open the TOP web app in a modern desktop or mobile browser (Chromium/Chrome, Edge, Firefox, or Safari).
2. On first launch, choose **Projects** from the top bar to:
   - Load one of the **3 ready-to-explore demo studies**:
     - `demo_industrial` — Precision Auto-Parts Plant (`2C+10P`, CNC replacement & senior debt)
     - `demo_tech_saas` — B2B Cloud SaaS Platform (`1C+6P`, current prices, ICT tax holiday, recurring ARR)
     - `demo_agriculture` — Hydroponic Greenhouse Complex (`1C+8P`, multi-currency EUR exports, agri-credit)
   - Create a new project from one of **8 sector templates** (`industrial`, `agriculture`, `tech_saas`, `real_estate`, `tourism`, `services_medical`, `energy_infra`, `blank_custom`) or from a custom `.cmftemplate.json` template.
   - Import an existing `.cmf.json` project backup from disk.

### Installing as an Offline App (PWA)
- After the initial load finishes, TOP's Service Worker caches the application shell, Pyodide WebAssembly runtime, CanvasKit renderer, icons, and `Vazirmatn` fonts locally.
- In Chrome or Edge, click the **Install** icon in the address bar (or **Browser Menu → Install TOP**) to run TOP in a standalone desktop/mobile window even offline.

---

## 2. Interface Layout & Localization
- **Top Bar:** Project selector, Undo / Redo (`Ctrl+Z` / `Ctrl+Y`), dirty save indicator, Export dialog button, Theme toggle (Light / Dark), Calendar toggle (Gregorian / Jalali), Digit toggle (`123` / `۱۲۳`), and Language switch (`EN` / `FA` with live RTL layout mirroring).
- **Mode Switcher:** Move sequentially across the 4 workspaces:
  1. **Data Input** — Configure project parameters and period tables.
  2. **Calculate** — Run the UNIDO financial & economic engine on the current project.
  3. **Results** — Inspect KPIs and all 11+1 financial/economic schedules.
  4. **Charts & Analysis** — Explore Spider sensitivity diagrams, switching values, 2D heatmaps, break-even/payback curves, and scenarios.
- **Navigation Tree (Left in EN, Right in FA):** Collapsible 280 px panel (`NavigationDrawer` on viewports `< 1024 px`) showing module completion status dots (gray = empty, blue = populated, green = valid, amber = warning, red = error) and analytical sub-node controls.

---

## 3. Entering Project Data (10 Modules)
Navigate through the tree nodes to configure your study:
1. **Project Setup (`setup`):** Study name/description, Study Type (`New` vs `Expansion` incremental mode), Construction periods (`C`), Production periods (`P`), Start Year, Unit Scale (`1`, `1,000`, `1,000,000`), and Capacity Utilization % per production period.
2. **Currencies & Exchange (`currency`):** Reporting currency, foreign currencies, and exchange rates by period.
3. **Fixed Assets / CapEx (`capex`):** Analytical asset sub-nodes with cost periods, depreciation method (`straight_line`, `declining_balance`, `sum_of_years`, `none` for land), useful life, salvage rate, and economic conversion factor (Shadow Price Factor).
4. **Sales & Revenues (`sales`):** Product/service lines supporting 4 entry modes via the Item Inspector:
   - `direct`: direct annual value series
   - `unit`: Quantity × Unit Price (linked to capacity utilization or fixed)
   - `percent`: percentage of another node/base
   - `formula`: custom arithmetic expression referencing node codes
5. **Operating Costs / OpEx (`opex`):** Raw materials, utilities, labor, maintenance, and overhead with variable/fixed split (%) and economic conversion factors.
6. **Working Capital (`working_capital`):** Days-of-coverage (`AR`, `Inventory`, `Cash Minimum`, `AP`) used to derive annual Net Working Capital (NWC) changes automatically.
7. **Financing (`financing`):** Equity injections and multiple Debt Facilities (use the **Loan Wizard** for rapid grace period, amortization schedule, annuity/equal-principal repayment, commitment fee, and IDC capitalization setup).
8. **Taxes & Incentives (`taxes`):** Corporate income tax brackets/flat rates, VAT, tax holidays, and loss carry-forward rules.
9. **Discounting (`discounting`):** Equity hurdle rate (`Ke`), Debt cost (`Kd`), weighted WACC helper, and Reinvestment Rate for MIRR.
10. **Scenarios (`scenarios`):** Sensitivity bounds (`-30%..+30%`), stress variables, and preset/custom scenario definitions.

### Spreadsheet Productivity Tips
- **Row Tools:** Fill Right, Fill Production Only, Apply Annual Growth %, Interpolate empty gaps, Scale × factor, and Clear Row.
- **Excel/Calc Paste & Copy:** Paste tab-separated values (`TSV`) with English or Persian/Arabic digits directly via **Paste TSV**, or copy any row/schedule out to Excel or LibreOffice Calc.

---

## 4. Calculating & Reviewing UNIDO Schedules
- Click **Calculate** (or switch to the Calculate mode) to run the full pipeline:
  - Constant vs. Current Price basis toggle
  - Financial vs. Economic (Shadow Price) basis toggle
- The **KPI Ribbon** summarizes: `NPV / ENPV`, `IRR / EIRR`, `Equity IRR`, `MIRR`, `Dynamic & Static Payback`, `Break-Even Utilization %`, `Min DSCR`, and **Balance Sheet Check** (`Assets = Liabilities + Equity` across every period).
- The **Results Viewer** displays sticky-column tables for all **11 UNIDO Schedules** plus **Economic Analysis**:
  1. Investment Schedule
  2. Depreciation Schedule
  3. Operating Cost Schedule
  4. Working Capital Schedule
  5. Sources & Uses / Debt Service Schedule
  6. Projected Income Statement
  7. Cash Flow for Financial Planning
  8. Discounted Cash Flow — Total Investment (`FNPV / FIRR`)
  9. Discounted Cash Flow — Equity (`ENPV / EIRR_eq`)
  10. Projected Balance Sheet
  11. Financial Ratios & Break-Even
  12. Economic Cost-Benefit Analysis (`ENPV / EIRR / B-C Ratio`)
- Every schedule supports **Unit Scale switching**, **Gregorian / Jalali period headers**, and one-click **Copy TSV**.

---

## 5. Sensitivity, Risk & Scenarios (Charts View)
Switch to **Charts & Analysis** for interactive visual analytics across 4 sub-tabs:
1. **Spider & Switching Values:** Visualizes `NPV` sensitivity across `-30%..+30%` for key drivers (CapEx, Sales Price, OpEx, Working Capital, Discount Rate, plus optional analytical leaf node sweep) alongside exact Brent root-finding **Switching Values** (percentage change at which `NPV = 0`).
2. **2D Heatmap:** Evaluates `NPV` or `IRR` across simultaneous variations of any two selected parameters.
3. **Break-Even & Payback:** Break-even revenue/cost cross-over curves, Annual Net Cash Flow vs. Cumulative Discounted Payback curve, and CapEx/OpEx cost breakdown.
4. **Scenario Manager:** Compare `Base`, `Optimistic`, `Pessimistic`, `High Inflation`, and custom scenarios side-by-side; copy any chart cleanly as vector **SVG**.

---

## 6. Exporting & Data Backup
Open the **Export** dialog from the top bar to download directly in your browser (zero server upload):
- **Excel Workbook (`.xlsx`):** Multi-sheet report (`Summary & KPIs`, `Scenarios`, `Assumptions`, and all 12 schedules) with automatic RTL sheet direction in Persian and accounting number formats.
- **Full HTML Report (`.html`):** Self-contained print-ready report (`Ctrl+P` → Save as PDF in browser) including KPI cards, switching values, scenario comparison, embedded SVG charts, and all 12 schedules.
- **Executive PDF Summary (`.pdf`):** Compact downloadable PDF executive brief.
- **Project Backup (`.cmf.json`):** Portable JSON snapshot including all inputs, tree structure, scenarios, and version metadata. **Export `.cmf.json` backups regularly** because clearing browser site data removes IndexedDB stores.
