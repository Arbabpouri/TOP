# Custom Templates Guide

Templates are bilingual JSON files validated by `TemplateDefinition` (`src/core/templates/registry.py`) and documented by [schema.json](file:///home/arbabpouri/Projects/TOP/src/core/templates/schema.json).

## Built-in Sector Templates (`src/core/templates/*.json`)
1. `industrial` — Industrial Manufacturing Plant (کارخانه تولیدی و صنعتی)
2. `agriculture` — Agro-Industrial & Greenhouse (کشاورزی، گلخانه و صنایع تبدیلی)
3. `tech_saas` — IT, SaaS & Tech Startup (فناوری، نرم‌افزار ابری و استارتاپ — zero physical inventory)
4. `real_estate` — Real Estate & Commercial Development (ساختمان، مسکن و توسعه املاک)
5. `tourism` — Tourism, Eco-Lodge & Hospitality (گردشگری، اقامتگاه بوم‌گردی و هتلداری)
6. `services_medical` — Healthcare Clinic & Medical Services (خدمات درمانی، کلینیک و سلامت)
7. `energy_infra` — Renewable Energy & Infrastructure (انرژی تجدیدپذیر و زیرساخت)
8. `blank_custom` — Blank Custom Study (طرح سفارشی خالی)

## Four Leaf Driver Modes (`src/core/domain/drivers.py`)
- **`direct`**: explicit per-period values (`values: {period: amount}`).
- **`unit`**: `quantities[period] × unit_price` with bilingual `unit_label` and optional `price_escalation`.
- **`percent`**: `ratio` (or `ratio_by_period[period]`) applied to a `base_ref` node or aggregate.
- **`formula`**: 4-factor product `factor_a × factor_b × factor_c × multiplier`, each factor carrying bilingual `label`, `default_value`, and optional per-period overrides.

## Authoring & Custom Templates API
- Instantiate a project in `"new"` or `"expansion"` mode via `TemplateRegistry().instantiate_project(template_id, mode=..., baseline_project=...)`.
- Save any configured `Project` as a reusable custom template via `TemplateDefinition.from_project(project, template_id=..., name=...)` and export/import as `.cmftemplate.json` via `serialize_template` / `deserialize_template`.
- Every node must have unique `snake_case` `id`s and non-empty `en` + `fa` labels; see `.agents/skills/template_authoring_skill.md` and `tests/test_custom_templates.py`.

_Updated through Phase 2._
