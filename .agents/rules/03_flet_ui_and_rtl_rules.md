# Rule 03 — Flet UI & RTL

## Design tokens (TOP brand mark palette)
| Token | Light | Dark |
|---|---|---|
| App background | `#F2F5F8` | `#07111F` |
| Surface/cards | `#FFFFFF` | `#0E1B2E` |
| Primary (Brand Navy / Sky) | `#0F2D59` | `#38BDF8` |
| Action accent (Brand Emerald-Teal) | `#0A7E73` | `#14B8A6` |
| Brand Gold | `#D97706` | `#FBBF24` |
| Brand Emerald | `#059669` | `#34D399` |
| Grid border | `#D4DDE6` | `#1E324D` |
| Table header | `#E6EEF2` | `#13253D` |
| Total row | `#EBF2F4` bold `#0B1F3A` | `#102036` bold `#EBF3F9` |
| Negative | `#B91C1C` | `#F87171` |
| Status dots | empty `#94A3B8`, populated `#0284C7`, valid `#059669`, warning `#D97706`, error `#B91C1C` | |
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
