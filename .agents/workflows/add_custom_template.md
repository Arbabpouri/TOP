# Workflow — Add a Sector Template

1. Branch: `feat/template-<id>` from `develop`.
2. Read `.agents/skills/template_authoring_skill.md`.
3. Create `src/core/templates/<id>.json` (bilingual labels, drivers, defaults).
4. Register in `TemplateRegistry` (if not auto-discovered).
5. Add test cases in `tests/test_custom_templates.py`: schema valid, engine runs, balance sheet balances.
6. Add EN/FA display strings to `i18n/*.json` if needed (keys must stay in parity).
7. Document in `docs/custom_templates_guide.md` (and `docs/guide/{en,fa}/` if user-facing), update `README.md` / `README.fa.md` template lists if necessary, and add a `CHANGELOG.md` entry.
8. Commit: `feat(templates): add <id> template`. Open PR to `develop`.
