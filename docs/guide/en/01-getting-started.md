🌐 **English** · [فارسی (Persian)](../fa/01-getting-started.md)

[🏠 Guide Index](README.md) · **Page 1 of 7** · [Next: Interface & RTL →](02-interface-and-localization.md)

---

# Page 1 · Getting Started, Demos, Templates & Offline PWA

**TOP** runs 100% inside your web browser using Python/Pyodide WebAssembly and stores every study locally in **IndexedDB** — no account, no server upload, and no installation required.

---

## 1. Opening TOP & Project Manager

Open the live application at **<https://arbabpouri.github.io/TOP/>** in any modern desktop or mobile browser (Chrome, Edge, Firefox, or Safari).

Click **Projects** in the top bar to open the **Project Manager & Templates** dialog:

<p align="center">
  <img src="../../images/page_01_projects_dialog_en.png" alt="Project Manager and Templates dialog showing sector templates, 3 verified demos, saved studies, and .cmf.json import/export" width="880">
</p>

From this screen you can:
1. **Create a new study** from one of **8 built-in bilingual sector templates** (in either `New Project` or `Expansion (Incremental)` mode):
   - `industrial` — Industrial Manufacturing Plant
   - `agriculture` — Agro-Industrial & Greenhouse
   - `tech_saas` — IT, SaaS & Tech Startup *(zero physical inventory)*
   - `real_estate` — Real Estate & Commercial Development
   - `tourism` — Tourism, Eco-Lodge & Hospitality
   - `services_medical` — Healthcare Clinic & Medical Services
   - `energy_infra` — Renewable Energy & Infrastructure
   - `blank_custom` — Blank Custom Study
2. **Load one of 3 balance-verified demo studies** (`Load Demo`):
   - **Precision Auto-Parts Plant** (`demo_industrial`, `2C + 10P`, `$4.1M` CapEx, CNC replacement cycle & senior debt)
   - **B2B Cloud SaaS Platform** (`demo_tech_saas`, `1C + 6P`, current prices, 2-year ICT tax holiday & recurring ARR)
   - **Hydroponic Greenhouse Complex** (`demo_agriculture`, `1C + 8P`, multi-currency EUR exports, cold chain & agri-credit)
3. **Reopen or delete saved studies** persisted automatically in your browser's local IndexedDB storage.
4. **Import / Export `.cmf.json` files** or save any customized project as a reusable `.cmftemplate.json` template.

---

## 2. Installing TOP as an Offline App (PWA)

After the first full page load finishes, TOP's Cache-First **Service Worker** caches the entire runtime locally (application bundle, Pyodide WebAssembly, CanvasKit renderer, `Vazirmatn` fonts, and icons).

- **Desktop (Chrome / Edge):** Click the **Install** icon in the browser's address bar (or **Menu → Apps → Install TOP**) to launch TOP in its own standalone window — even without an internet connection.
- **Mobile (Android / iOS Safari):** Use **Add to Home Screen** to pin TOP as an offline-capable app.

> [!TIP]
> New to UNIDO COMFAR III? Start by clicking **Load Demo** on **Precision Auto-Parts Plant**, then switch to **Results** and **Charts** to see a complete, balanced feasibility study in action.

---

[🏠 Guide Index](README.md) · **Page 1 of 7** · [Next: Interface & RTL →](02-interface-and-localization.md)
