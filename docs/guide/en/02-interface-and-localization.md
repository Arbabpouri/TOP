🌐 **English** · [فارسی (Persian)](../fa/02-interface-and-localization.md)

[← Previous: Getting Started](01-getting-started.md) · [🏠 Guide Index](README.md) · **Page 2 of 7** · [Next: Setup & Currency →](03-project-setup-and-currency.md)

---

# Page 2 · Interface Layout, Bilingual RTL, Themes & Model Explorer

TOP uses a structured 4-zone workspace designed around classic UNIDO COMFAR workflows with instant bilingual switching and responsive layout adaptation.

<p align="center">
  <img src="../../images/hero_results_fa.png" alt="TOP interface mirrored in Persian RTL with Jalali calendar and Persian numerals" width="880">
</p>

---

## 1. Top Bar Controls

The persistent top bar gives you single-click access to global actions and localization toggles:

| Control | Function |
|---|---|
| **Projects** | Open the Project Manager (sector templates, 3 demos, local saved studies, `.cmf.json` import/export). |
| **Export** | Download Excel (`.xlsx`), HTML Print-to-PDF (`.html`), PDF Summary (`.pdf`), or `.cmf.json` backup. |
| **Undo / Redo** | Step backward/forward through edits (`Ctrl+Z` / `Ctrl+Y`). |
| **`123` / `۱۲۳`** | Toggle **Latin** (`123`) vs. **Persian** (`۱۲۳`) numeral formatting across tables, KPIs, and charts. |
| **Gregorian / Jalali** | Switch period year labels between **Gregorian** (`2026..`) and **Jalali / Solar Hijri** (`۱۴۰۵..`). |
| **فا / EN** | Switch UI language between **English (LTR)** and **Persian (RTL)** with full layout mirroring and `Vazirmatn` typography. |
| **Light / Dark** | Toggle between **COMFAR Light** and **COMFAR Dark** themes. |

<details>
<summary><b>Preview: Dark Theme in Persian RTL</b></summary>
<br>
<p align="center">
  <img src="../../images/results_dark_fa.png" alt="TOP Dark Theme in Persian RTL mode" width="860">
</p>
</details>

---

## 2. Sequential 4-Mode Switcher

Directly beneath the top bar, the **Mode Switcher** guides your feasibility study workflow from left to right (right to left in Persian):

1. **Data Input** — Configure project parameters, timelines, investments, revenues, costs, financing, taxes, and discount rates.
2. **Calculate** — Execute the pure-Python UNIDO engine across all periods and verify Balance Sheet equilibrium.
3. **Results** — Inspect the KPI Ribbon and all 11+1 UNIDO financial & economic schedules.
4. **Charts** — Analyze sensitivity (Spider & Brent switching values), 2D heatmaps, break-even/payback curves, and scenarios.

---

## 3. Model Explorer & Semantic Status Dots

On viewports `≥ 1024 px`, the collapsible **Model Explorer** panel stays docked on the side (`280 px`); on smaller screens or tablets (`< 1024 px`), it adapts into a slide-out **Navigation Drawer** accessible from the menu icon.

Each of the **10 input modules** carries a live semantic status dot:
- **Gray (`Empty`)** — No active items yet
- **Blue (`Populated`)** — Active line items or schedules entered
- **Green (`Valid`)** — Required module parameters configured
- **Amber (`Warning`)** — Recommended data missing (e.g., no revenue lines or financing yet)
- **Red (`Error`)** — Validation or balance issue detected

### Analytical Tree Toolbar
At the bottom of the Model Explorer, the **Analytical Tree** toolbar lets you **Add item/child (`+`)**, **Add root group**, **Rename**, **Duplicate**, **Move Up / Down**, **Enable / Disable**, or **Delete** custom hierarchical cost/revenue branches.

---

## 4. Bottom Status Bar

The status bar continuously surfaces model health:
- **Calculation state:** `Not calculated`, `Up to date`, `Stale — recalculate`, or `Calc error`
- **Balance Sheet check:** `Balance ✓ (<variance>)` confirming `Assets = Liabilities + Equity` in every period
- **Local persistence:** `Saving...` / `Saved locally` in IndexedDB
- **Active locale & version:** Calendar mode, language/direction (`EN · LTR` / `FA · RTL`), and app version (`v1.0.0`)

---

[← Previous: Getting Started](01-getting-started.md) · [🏠 Guide Index](README.md) · **Page 2 of 7** · [Next: Setup & Currency →](03-project-setup-and-currency.md)
