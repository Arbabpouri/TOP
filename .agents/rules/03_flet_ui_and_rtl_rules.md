# Rule 03 — Flet UI & RTL

## Design tokens (COMFAR-style)
| Token | Light | Dark |
|---|---|---|
| App background | `#F4F6F9` | `#0F172A` |
| Surface/cards | `#FFFFFF` | `#1E293B` |
| Primary (UNIDO Steel Blue) | `#1E3A5F` | `#38BDF8` |
| Action accent | `#0F62FE` | `#38BDF8` |
| Grid border | `#D5DCE6` | — |
| Table header | `#E8EEF5` | — |
| Total row | `#EEF3F8` bold `#0F172A` | — |
| Negative | `#C62828` | `#F87171` |
| Status dots | empty `#94A3B8`, populated `#0284C7`, valid `#16A34A`, warning `#D97706`, error `#DC2626` | |
All tokens are defined once in `ui/theme.py`; never hard-code colors elsewhere.

## Bilingual (EN LTR / فارسی RTL)
- Toggle sets `page.rtl`, theme font (`Vazirmatn` bundled in `assets/fonts/`), and reloads strings from `i18n/{en,fa}.json`.
- Every user-visible string goes through the translator; `en.json` and `fa.json` must have **identical key sets** (test enforced).
- Mirror layouts (tree, splitters, tables) in RTL; use logical alignment, not left/right literals.
- Numbers: optional Persian-digit display; **input parsers always accept Persian (۰-۹), Arabic-Indic and Latin digits and strip `,` `،` separators.**
- Calendar: Gregorian or Jalali (`jdatetime`) labels for periods.

## Tables & numerics
- Right-aligned tabular numerals; accounting negatives in red `(1,250.00)`.
- Sticky item column and sticky total row.
- Responsive: 3-zone layout > 1024 px; drawer + stacked inspector below.

## Flet web specifics
- Avoid APIs unavailable in web (native file dialogs); use `FilePicker` + Blob download paths designed for web.
- No blocking calls in event handlers; keep heavy work chunked/async-friendly.
- Pin the Flet version in `pyproject.toml`; check release notes before upgrading.
