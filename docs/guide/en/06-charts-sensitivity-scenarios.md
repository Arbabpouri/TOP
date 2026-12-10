🌐 **English** · [فارسی (Persian)](../fa/06-charts-sensitivity-scenarios.md)

[← Previous: Results & Schedules](05-calculation-and-results.md) · [🏠 Guide Index](README.md) · **Page 6 of 7** · [Next: Exports & Backups →](07-exports-and-backups.md)

---

# Page 6 · Charts, Sensitivity, Switching Values & Scenarios

Switch to **Charts** in the Mode Switcher for interactive risk analysis and vector graphics across 4 dedicated sub-tabs. Every chart includes a **Copy SVG** button for crisp vector pasting into presentations or documents.

---

## 1. Spider Sensitivity & Brent Switching Values

<p align="center">
  <img src="../../images/page_06_charts_spider_en.png" alt="Spider Sensitivity Diagram (-30% to +30%) and Switching Values table" width="880">
</p>

- **Spider Sensitivity Diagram (`-30% .. +30%`):** Sweeps 6 core drivers (**Sales Price**, **Sales Volume**, **Total CapEx**, **Operating Costs**, **Discount Rate**, **Foreign Exchange Rate**) plus any **Optional Node** you select from the dropdown, plotting the impact on **NPV** or **IRR (%)**.
- **Switching Values Analysis (`NPV = 0` via Brent):** Uses TOP's pure-Python `brentq` solver to calculate the exact relative percentage change at which Total Investment `NPV` crosses zero — telling you immediately which assumptions carry the tightest margin of safety.

---

## 2. 2D Sensitivity Matrix Heatmap

<p align="center">
  <img src="../../images/page_06_charts_heatmap_en.png" alt="2D Sensitivity Matrix Heatmap comparing Sales Price vs Total CapEx" width="880">
</p>

Select any two variables for **Columns (X)** and **Rows (Y)** and toggle **NPV** or **IRR (%)** to inspect a 5×5 joint stress matrix across `-20%` to `+20%` simultaneous shocks, with color-coded feasibility regions around the `0% × 0%` Base Case.

---

## 3. Break-Even, Payback & Cost Breakdown Curves

<p align="center">
  <img src="../../images/page_06_charts_curves_en.png" alt="Break-Even Utilization Chart and Cash Flow / Cumulative Payback Curve" width="880">
</p>

This tab combines three executive charts:
1. **Break-Even Utilization Chart (`0% .. 120%`):** Plots Sales Revenue vs. Total Cost and Fixed Cost to highlight the exact operational Break-Even Point (`BEP %`).
2. **Cash Flow & Cumulative Payback Curve:** Visualizes Annual Net Cash Flow bars alongside Cumulative Undiscounted (Static) and Cumulative Discounted (Dynamic) payback trajectories.
3. **CapEx & OpEx Cost Breakdown:** Summarizes investment and operating cost structure by item/category.

---

## 4. Scenario Manager & Side-by-Side Comparison

<p align="center">
  <img src="../../images/page_06_charts_scenarios_en.png" alt="Scenario Manager and Side-by-Side Risk Comparison table" width="880">
</p>

Add built-in **Quick Presets** (**Base Case**, **Optimistic**, **Pessimistic**, **High Inflation**) or define custom scenarios with bespoke **Price**, **Volume**, **CapEx**, **OpEx**, and **Discount Δ %** multipliers, then compare `NPV`, `IRR`, `Equity NPV`, `Equity IRR`, `Dynamic Payback`, `Min DSCR`, `Avg BEP`, and `ENPV` side-by-side.

---

[← Previous: Results & Schedules](05-calculation-and-results.md) · [🏠 Guide Index](README.md) · **Page 6 of 7** · [Next: Exports & Backups →](07-exports-and-backups.md)
