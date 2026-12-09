# TOP — توجیه اقتصادی پروژه

![Status](https://img.shields.io/badge/status-bootstrap-blue)
![Python](https://img.shields.io/badge/python-3.12%2B-3776AB)
![Flet](https://img.shields.io/badge/UI-Flet-02569B)
![License](https://img.shields.io/badge/license-MIT-green)
![CI](https://github.com/Arbabpouri/TOP/actions/workflows/ci.yml/badge.svg)

**TOP** (Project Economic Feasibility — «توجیه اقتصادی پروژه») is a 100% client-side feasibility-study and financial-modeling application following the **UNIDO COMFAR III** methodology. Built with Python 3.12 and [Flet](https://flet.dev); runs fully in the browser (Pyodide/WebAssembly) — no server, and your data stays in your browser.

**نسخه آنلاین (تست):** <https://arbabpouri.github.io/TOP/> *(پس از فعال‌سازی GitHub Pages و اولین دیپلوی روی `main`)*

> **Current status:** Phase 0 (bootstrap & governance) complete. No application features yet — see the [phase tracker](phases/README.md).

## Highlights (planned)
- 8 sector templates + fully custom tree, 4 driver modes
- 10 input modules, 11 UNIDO output schedules, balance-sheet proof every period
- Pure-Python engine (IRR/MIRR/switching values, sensitivity, scenarios)
- Spreadsheet-style entry, English/Persian (RTL, Jalali), light/dark themes
- Excel and printable HTML/PDF reports
- Offline-first storage in browser IndexedDB

## Delivery scope
Right now only the **online web version** is built and deployed (GitHub Pages) for public testing. Desktop and mobile builds are deferred.

## Quick start (developers)
```bash
git clone https://github.com/Arbabpouri/TOP && cd TOP
uv sync
uv run pytest
# from Phase 1:
uv run flet run --web src/main.py
```
Details: [docs/developer_setup.md](docs/developer_setup.md).

## Roadmap
| Phase | Deliverable | Status |
|---|---|---|
| 0 | Bootstrap & governance | ✅ |
| 1 | Flet shell, theme, EN/FA | ⬜ |
| 2 | Domain, templates, storage | ⬜ |
| 3 | UNIDO financial engine | ⬜ |
| 4 | Spreadsheet grid & inputs | ⬜ |
| 5 | Results & KPIs | ⬜ |
| 6 | Charts & sensitivity | ⬜ |
| 7 | Exports & demos | ⬜ |
| 8 | PWA, polish, v1.0.0 | ⬜ |

## Repository layout
```
.agents/   AI agent rules, skills, workflows     phases/  phase specs + tracker
docs/      documentation + ADRs                  src/     core/, i18n/, ui/, main.py
tests/     pytest suite                          .github/ CI, deploy, templates
```

## Workflow
`main` ← `develop` ← `feat/phase-XX-*` (one branch per phase/update), Conventional Commits. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Screenshots
_Added from Phase 1 onward._

## License
MIT — see [LICENSE](LICENSE).
