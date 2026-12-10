🌐 **English** · [فارسی (Persian)](../fa/04-data-input-and-grid.md)

[← Previous: Setup & Currency](03-project-setup-and-currency.md) · [🏠 Guide Index](README.md) · **Page 4 of 7** · [Next: Results & Schedules →](05-calculation-and-results.md)

---

# Page 4 · Data Entry Grid, 4 Drivers, Operations, Loans & Taxes

All time-series modules share TOP's **Spreadsheet Grid** paired with the contextual **Item Inspector**, giving you spreadsheet speed without formula fragility.

---

## 1. Spreadsheet Grid & Productivity Tools

<p align="center">
  <img src="../../images/page_03_capex_grid_en.png" alt="Fixed Investment CapEx spreadsheet grid with row transformation toolbar and Item Inspector" width="880">
</p>

Every editable grid provides:
- **Sticky Line Item column** + horizontally scrollable period columns (`C1 .. Pm`) + live **Resolved Total** row.
- **Row Transformation Toolbar** (operates on the currently selected row):
  - **Fill Right:** Copies the first non-zero value across subsequent periods.
  - **Prod Fill:** Fills production periods (`P1 .. Pm`) while keeping construction periods untouched.
  - **Growth %:** Compounds a starting value by the specified annual percentage.
  - **Interpolate:** Linearly fills empty gaps between entered anchor periods.
  - **Scale:** Multiplies the entire row by a custom factor (e.g., `1.1`).
  - **Clear:** Resets the row's series to zero.
- **Excel / Google Sheets Interoperability (`Paste TSV` / `Copy TSV`):** Copy columns/rows straight from Excel and click **Paste TSV** — input parsers automatically normalize **Persian (`۰-۹`), Arabic-Indic, and Latin digits** and strip thousand separators (`,`, `،`).
- **Undo / Redo:** Every grid edit and toolbar action is recorded in the bounded Undo stack (`Ctrl+Z` / `Ctrl+Y`).

---

## 2. Four Leaf Driver Modes (`Item Inspector`)

Select any row in **CapEx**, **Production & Sales**, or **OpEx** to configure its calculation logic in the **Item Inspector**:

<p align="center">
  <img src="../../images/page_03_sales_grid_en.png" alt="Production and Sales grid showing Unit-Based driver configuration in the Item Inspector" width="880">
</p>

| Driver Mode | How It Computes Values | Best For |
|---|---|---|
| **Direct** | Explicit period-by-period monetary amounts. | Land, civil works, fixed lump-sum expenses. |
| **Unit-Based** | `Quantity[t] × Unit Price` (with optional `Item Escalation %` and `Scale with Capacity Utilization` toggle). | Product lines, SaaS subscriptions, raw material tons, kWh energy. |
| **Percentage-Linked** | `Ratio % × Base Reference` (links dynamically to `revenue.total`, another node ID, or category aggregate). | Sales commissions, royalties, maintenance as % of machinery. |
| **4-Factor Formula** | `Factor A × Factor B × Factor C × Multiplier` with custom bilingual factor labels. | Headcount (`Staff × Months × Salary × Burden`), acreage yield models. |

In addition:
- **CapEx items** define **Category** (`Land`, `Civil Works`, `Machinery & Equipment`, `Pre-Production`, `Intangibles`, `Other`), **Depreciation Method** (`Straight Line`, `Declining Balance`, `DDB to Straight Line`, `Sum of Years Digits`, `Custom %`, `None`), **Useful Life**, **Salvage Value %**, and **Shadow Price Factor** (for Economic analysis).
- **OpEx items** define **Variable Share `v` (%)** (`Cost_t = FullCapacityCost × ((1 − v) + v · u_t)`) and **Shadow Price Factor**.

---

## 3. Working Capital, Financing & Loan Wizard

- **Working Capital (`working_capital`):** Define Current Assets (`Accounts Receivable`, `Inventory`, `Minimum Cash`) and Current Liabilities (`Accounts Payable`) using **Minimum Days of Coverage (`MDC`)**. The engine derives `CoT = 360 / MDC`, annual balances, `ΔNWC`, and optionally recovers NWC at horizon end.
- **Financing & Loans (`financing`):** Set **Initial Paid-In Cash**, **Overdraft Interest %**, **Minimum Cash Balance**, per-period **Equity Contributions**, and add multiple **Loan Facilities** via the **Loan Wizard**:

<p align="center">
  <img src="../../images/page_03_financing_loan_en.png" alt="Edit Loan Facility Wizard dialog inside Financing and Loans module" width="880">
</p>

The Loan Wizard configures principal, currency, interest rate, upfront/commitment fees, grace periods, repayment periods, repayment schedule (`Equal Principal`, `Annuity (PMT)`, `Bullet`, `Custom`), **Construction Interest (`IDC`)** treatment (`Capitalize` vs. `Expense`), and period-by-period disbursements (`1:950000, 2:1.25e+06`).

---

## 4. Taxes & Discounting (`WACC Helper`)

<p align="center">
  <img src="../../images/page_04_discounting_wacc_en.png" alt="Discounting and WACC Helper module" width="880">
</p>

- **Taxes & Incentives (`taxes`):** Configure corporate flat tax rate or optional progressive **Tax Brackets**, **Tax Holiday** periods, **Loss Carry-Forward** horizon, **Investment Tax Credit %**, **Legal Reserve Rate & Cap**, and **Dividend Payout Ratio %**.
- **Discounting & WACC (`discounting`):** Set **Total Investment Discount Rate (`i_inv`)**, **Equity Discount Rate (`i_eq`)**, **Economic Discount Rate**, and **MIRR Reinvestment Rate**, or compute **WACC** directly from `k_e`, `k_d`, and `E/(E+D)` and apply it with one click.

---

[← Previous: Setup & Currency](03-project-setup-and-currency.md) · [🏠 Guide Index](README.md) · **Page 4 of 7** · [Next: Results & Schedules →](05-calculation-and-results.md)
