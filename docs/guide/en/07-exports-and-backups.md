🌐 **English** · [فارسی (Persian)](../fa/07-exports-and-backups.md)

[← Previous: Charts & Risk](06-charts-sensitivity-scenarios.md) · [🏠 Guide Index](README.md) · **Page 7 of 7**

---

# Page 7 · Exporting Reports & Local Data Backups

Click **Export** in the Top Bar at any time to generate downloadable deliverables directly inside your browser (via client-side Pyodide Blob downloads — zero data is ever sent to a server).

<p align="center">
  <img src="../../images/page_07_export_dialog_en.png" alt="Export Report and Workbook modal dialog showing Excel, HTML5, PDF, and .cmf.json options" width="880">
</p>

---

## 1. Available Export Formats

| Format | Contents & Highlights |
|---|---|
| **Excel Workbook (`.xlsx`)** | Multi-sheet `openpyxl` workbook containing **Summary & KPIs**, **Scenario Comparison**, **Assumptions & Inputs**, and all **11+1 UNIDO Schedules**. Automatically sets `rightToLeft` worksheet mirroring when exported in Persian (`FA`) and applies accounting/percentage/ratio Excel number formats. |
| **HTML5 / Print-to-PDF Report (`.html`)** | Self-contained, offline-ready single-file report with bundled `Vazirmatn` typography, executive KPI cards, Brent switching values, scenario comparison, **embedded vector SVG charts**, all 12 schedules, and `@media print` page breaks (open in any browser and press `Ctrl+P` → **Save as PDF**). |
| **Executive PDF Summary (`.pdf`)** | Compact, instant-download PDF executive indicator brief generated with `fpdf2`. |
| **Project Backup (`.cmf.json`)** | Full portable JSON snapshot of the project definition, analytical tree, inputs, scenarios, and `schema_version` metadata. Can be re-imported anytime from **Projects → Import `.cmf.json`**. |

---

## 2. Local Storage & Backup Best Practices

- **IndexedDB Persistence:** TOP automatically saves your active studies inside your browser's `top_db` IndexedDB database (`projects`, `templates`, and `snapshots` stores).
- **Important Privacy Reminder:** Because TOP has no remote cloud server, **clearing your browser's site data or using private/incognito sessions will remove local IndexedDB records**. Always export a **`.cmf.json` backup** after completing important feasibility studies.

---

[← Previous: Charts & Risk](06-charts-sensitivity-scenarios.md) · [🏠 Guide Index](README.md) · **Page 7 of 7**
