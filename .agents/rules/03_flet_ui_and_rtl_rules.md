# Rule 03 — Flet UI & RTL

## Design tokens (TOP brand mark — Sovereign Wealth palette)
| Token | Light | Dark |
|---|---|---|
| App background | `#F6F5F0` | `#060E1B` |
| Surface/cards | `#FFFFFF` | `#0C1A2E` |
| Primary (Sovereign Navy / Sky Blue) | `#0C1C3C` | `#54C4FC` |
| Action accent (Wealth Emerald) | `#0A7A65` | `#1CB494` |
| Brand Gold (Apex Gold) | `#D4930A` | `#FCC42C` |
| Brand Emerald | `#0C8C74` | `#24E49C` |
| Grid border | `#DDD7C9` | `#1F324D` |
| Table header | `#0C1C3C` text `#F8F5EC` | `#0F2342` text `#EEF4FA` |
| Total row | `#F3EFE4` bold `#0C1C3C` | `#142640` bold `#F8F5EC` |
| Selected tint | `#FDF5E0` (Gold bar) | `#231D0B` (Gold bar) |
| Negative | `#B91C1C` | `#F87171` |
| Status dots | empty `#94A3B8`, populated `#0284C7`, valid `#0C8C74`, warning `#D4930A`, error `#B91C1C` | |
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
