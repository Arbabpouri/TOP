🌐 **English** · [فارسی (Persian)](../fa/03-project-setup-and-currency.md)

[← Previous: Interface & RTL](02-interface-and-localization.md) · [🏠 Guide Index](README.md) · **Page 3 of 7** · [Next: Data Input & Grid →](04-data-input-and-grid.md)

---

# Page 3 · Project Setup, Horizon & Multi-Currency

Start every feasibility study in the **Project & Parameters** group of the Model Explorer.

---

## 1. Project Setup & Horizon (`setup`)

<p align="center">
  <img src="../../images/page_02_setup_en.png" alt="Project Setup and Horizon module showing bilingual names, study mode, unit scale, construction/production periods, and capacity utilization grid" width="880">
</p>

Configure the core structural parameters of your study:
- **Project Name (EN / FA):** Bilingual study titles used in headers, Excel workbooks, and printable HTML/PDF reports.
- **Study Mode:**
  - **New Project:** Standard greenfield feasibility study.
  - **Expansion (Incremental):** Evaluates incremental cash flows (`With Project − Without Baseline`).
- **Display Unit Scale:** Format monetary displays and exports in `Ones (1)`, `Thousands (1,000)`, `Millions (1,000,000)`, or `Billions (1,000,000,000)`.
- **Planning Horizon (`C + P`):**
  - **Construction Periods (`n`):** Pre-operational investment periods labeled `C1 .. Cn`.
  - **Production Periods (`m`):** Operational periods labeled `P1 .. Pm` (supports from 1-period up to 40-year horizons).
  - **Start Year:** Initial calendar year (displayed in Gregorian or Jalali according to your Top Bar toggle).
- **Capacity Utilization Schedule (%):** Set planned utilization (`0% .. 100%`) per production period. Variable operating costs and capacity-linked revenues automatically scale with this schedule.

---

## 2. Currency, FX & Escalation (`currency`)

<p align="center">
  <img src="../../images/page_02_currency_en.png" alt="Currency, FX and Escalation module with reference currency, price basis, secondary currencies, and per-period escalation grid" width="880">
</p>

Configure multi-currency modeling and inflation behavior:
- **Reference Currency:** Primary reporting currency (e.g., `USD`, `IRR`, `EUR`).
- **Price Basis:**
  - **Constant Prices:** Evaluates the study in real terms with zero price escalation.
  - **Current (Escalated) Prices:** Applies compound escalation factors (`Π (1 + e_k)`) across periods, affecting nominal cash flows, working capital needs, and taxes.
- **Default Escalation % & Per-Period Escalation (%):** Set a uniform default rate or enter period-by-period escalation percentages in the grid below.
- **Secondary Currencies & FX Rates:** Add foreign currencies (e.g., `1 EUR = 1.1 USD`) so individual CapEx, OpEx, Sales, or Loan items can be denominated in foreign currency and converted automatically to the reference currency.

---

[← Previous: Interface & RTL](02-interface-and-localization.md) · [🏠 Guide Index](README.md) · **Page 3 of 7** · [Next: Data Input & Grid →](04-data-input-and-grid.md)
