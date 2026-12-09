# Skill — Authoring Sector Templates

Templates live in `src/core/templates/<id>.json` and are loaded by `TemplateRegistry`.

## Structure
```json
{
  "schema_version": 1,
  "id": "tech_saas",
  "name": {"en": "IT, SaaS & Tech Startup", "fa": "فناوری، نرم‌افزار و استارتاپ"},
  "defaults": {"horizon": {"construction": 1, "production": 10}, "currency": "USD"},
  "tree": [ { "id": "...", "label": {"en": "", "fa": ""}, "group": "capex|opex|revenue|...",
              "driver": "direct|unit|percent|formula", "children": [] } ]
}
```
## Rules
1. Bilingual labels (en + fa) on every node.
2. Node ids unique, stable, snake_case; never reuse for different meaning.
3. Choose the right driver mode per leaf (direct / unit-based / percentage-linked / 4-factor formula with labelled factors).
4. Sensible but clearly-illustrative defaults; zero out inapplicable modules (e.g. no inventory for SaaS).
5. Validate through the JSON schema + `tests/test_custom_templates.py`: loads, engine runs, balance sheet balances.
6. Document in `docs/custom_templates_guide.md`; follow workflow `add_custom_template.md`.
