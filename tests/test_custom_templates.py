"""Tests for domain validation, all 8 built-in sector templates, and custom templates."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from core.domain import (
    BilingualText,
    CapExItem,
    DiscountingConfig,
    Horizon,
    OpExItem,
    Project,
    TaxBracket,
    TaxConfig,
    TreeNode,
    WorkingCapitalItem,
)
from core.templates import (
    BUILTIN_TEMPLATE_IDS,
    TemplateDefinition,
    TemplateRegistry,
    load_template_schema,
)


def _assert_bilingual_tree(nodes: list[TreeNode]) -> None:
    for node in nodes:
        assert node.label.en.strip() != ""
        assert node.label.fa.strip() != ""
        if node.children:
            assert node.driver is None
            _assert_bilingual_tree(node.children)


def test_template_schema_loads() -> None:
    schema = load_template_schema()
    assert schema["title"] == "TOP Sector Template"
    assert "tree" in schema["required"]


def test_all_eight_builtin_templates_load_and_instantiate() -> None:
    registry = TemplateRegistry()
    templates = registry.list_templates()
    assert tuple(tpl.id for tpl in templates) == BUILTIN_TEMPLATE_IDS
    assert len(templates) == 8

    for tpl in templates:
        assert tpl.is_builtin is True
        assert tpl.name.en.strip() != ""
        assert tpl.name.fa.strip() != ""
        assert tpl.description.en.strip() != ""
        assert tpl.description.fa.strip() != ""
        _assert_bilingual_tree(tpl.tree)

        project_new = registry.instantiate_project(tpl.id, mode="new")
        assert isinstance(project_new, Project)
        assert project_new.mode == "new"
        assert project_new.sector_id == tpl.id

        project_exp = registry.instantiate_project(
            tpl.id,
            mode="expansion",
            name=BilingualText(en=f"{tpl.name.en} Expansion", fa=f"توسعه {tpl.name.fa}"),
            baseline_project=project_new,
        )
        assert project_exp.mode == "expansion"
        assert project_exp.baseline_project is not None


def test_sector_specific_template_properties() -> None:
    registry = TemplateRegistry()

    industrial = registry.get("industrial")
    driver_modes = {
        *(item.driver.mode for item in industrial.defaults.capex),
        *(item.driver.mode for item in industrial.defaults.opex),
        *(item.driver.mode for item in industrial.defaults.revenues),
    }
    assert driver_modes == {"direct", "unit", "percent", "formula"}

    tech_saas = registry.get("tech_saas")
    assert tech_saas.defaults.working_capital.items == []

    energy = registry.get("energy_infra")
    assert energy.defaults.horizon.production_periods == 20


def test_custom_template_from_project_and_registry_lifecycle() -> None:
    registry = TemplateRegistry()
    base_project = registry.instantiate_project("industrial")
    custom_tpl = TemplateDefinition.from_project(
        base_project,
        template_id="custom_petrochem",
        name=BilingualText(en="Custom Petrochem", fa="پتروشیمی سفارشی"),
    )
    assert custom_tpl.is_builtin is False

    registered = registry.register_custom(custom_tpl)
    assert registry.get("custom_petrochem").name.en == "Custom Petrochem"
    assert len(registry.list_templates(include_custom=True)) == 9
    assert len(registry.list_templates(include_custom=False)) == 8
    assert registered.is_builtin is False

    with pytest.raises(ValueError, match="built-in"):
        registry.register_custom(custom_tpl.model_copy(update={"id": "industrial"}))

    with pytest.raises(ValueError, match="built-in"):
        registry.unregister_custom("industrial")

    registry.unregister_custom("custom_petrochem")
    with pytest.raises(KeyError):
        registry.get("custom_petrochem")


def test_domain_validation_invariants() -> None:
    with pytest.raises(ValidationError):
        Horizon(construction_periods=0, production_periods=10)

    with pytest.raises(ValidationError):
        Horizon(construction_periods=1, production_periods=41)

    with pytest.raises(ValidationError):
        Horizon(construction_periods=1, production_periods=2, capacity_utilization=[1.2, 1.0])

    with pytest.raises(ValidationError):
        OpExItem(
            id="bad_opex",
            label=BilingualText(en="Bad", fa="نادرست"),
            variable_share=1.5,
        )

    with pytest.raises(ValidationError):
        WorkingCapitalItem(
            id="bad_wc",
            label=BilingualText(en="Bad WC", fa="نادرست"),
            side="asset",
            mdc=-5,
        )

    with pytest.raises(ValidationError):
        CapExItem(
            id="land_dep",
            label=BilingualText(en="Land", fa="زمین"),
            category="land",
            depreciation_method="straight_line",
        )

    with pytest.raises(ValidationError):
        Project(
            tree=[
                TreeNode(
                    id="dup_id",
                    label=BilingualText(en="A", fa="الف"),
                    group="capex",
                ),
                TreeNode(
                    id="dup_id",
                    label=BilingualText(en="B", fa="ب"),
                    group="opex",
                ),
            ]
        )

    with pytest.raises(ValidationError):
        TaxConfig(
            brackets=[
                TaxBracket(upper_bound=None, rate=0.2),
                TaxBracket(upper_bound=1000, rate=0.3),
            ]
        )

    disc = DiscountingConfig(
        cost_of_equity=0.18,
        cost_of_debt=0.10,
        equity_weight=0.6,
        debt_weight=0.4,
    )
    assert disc.compute_wacc(0.25) == pytest.approx(0.6 * 0.18 + 0.4 * 0.10 * 0.75)

    with pytest.raises(ValidationError):
        DiscountingConfig(equity_weight=0.6, debt_weight=0.5)
