"""Sector template models and registry for built-in and custom templates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import Field, model_validator

from core.domain import (
    BilingualText,
    CapExItem,
    CurrencyConfig,
    DiscountingConfig,
    DomainModel,
    FinancingConfig,
    Horizon,
    OpExItem,
    Project,
    ProjectMode,
    RevenueItem,
    ScenarioConfig,
    TaxConfig,
    TreeNode,
    WorkingCapitalConfig,
    validate_unique_node_ids,
)

BUILTIN_TEMPLATE_IDS: tuple[str, ...] = (
    "industrial",
    "agriculture",
    "tech_saas",
    "real_estate",
    "tourism",
    "services_medical",
    "energy_infra",
    "blank_custom",
)

_TEMPLATES_DIR = Path(__file__).resolve().parent


class TemplateDefaults(DomainModel):
    """Default financial model sections bundled inside a template."""

    horizon: Horizon = Field(default_factory=Horizon)
    currency: CurrencyConfig = Field(default_factory=CurrencyConfig)
    capex: list[CapExItem] = Field(default_factory=list)
    opex: list[OpExItem] = Field(default_factory=list)
    revenues: list[RevenueItem] = Field(default_factory=list)
    working_capital: WorkingCapitalConfig = Field(default_factory=WorkingCapitalConfig)
    financing: FinancingConfig = Field(default_factory=FinancingConfig)
    tax: TaxConfig = Field(default_factory=TaxConfig)
    discounting: DiscountingConfig = Field(default_factory=DiscountingConfig)
    scenarios: list[ScenarioConfig] = Field(default_factory=list)


class TemplateDefinition(DomainModel):
    """Validated bilingual sector or custom template (`.cmftemplate.json`)."""

    schema_version: int = Field(default=1, ge=1)
    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    name: BilingualText
    description: BilingualText
    sector: str = Field(default="custom", min_length=1)
    is_builtin: bool = True
    defaults: TemplateDefaults = Field(default_factory=TemplateDefaults)
    tree: list[TreeNode] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_tree(self) -> TemplateDefinition:
        validate_unique_node_ids(self.tree)
        return self

    def to_project(
        self,
        *,
        mode: ProjectMode = "new",
        name: BilingualText | None = None,
        baseline_project: Project | None = None,
    ) -> Project:
        """Instantiate an independent `Project` copy from this template."""
        defaults_copy = self.defaults.model_copy(deep=True)
        tree_copy = [node.model_copy(deep=True) for node in self.tree]
        project_name = name.model_copy(deep=True) if name is not None else self.name.model_copy()

        return Project(
            name=project_name,
            description=self.description.model_copy(),
            sector_id=self.id,
            mode=mode,
            horizon=defaults_copy.horizon,
            currency=defaults_copy.currency,
            tree=tree_copy,
            capex=defaults_copy.capex,
            opex=defaults_copy.opex,
            revenues=defaults_copy.revenues,
            working_capital=defaults_copy.working_capital,
            financing=defaults_copy.financing,
            tax=defaults_copy.tax,
            discounting=defaults_copy.discounting,
            scenarios=defaults_copy.scenarios,
            baseline_project=baseline_project,
        )

    @classmethod
    def from_project(
        cls,
        project: Project,
        *,
        template_id: str,
        name: BilingualText | None = None,
        description: BilingualText | None = None,
    ) -> TemplateDefinition:
        """Create a reusable custom template from an existing `Project`."""
        return cls(
            schema_version=project.schema_version,
            id=template_id,
            name=(name or project.name).model_copy(deep=True),
            description=(description or project.description).model_copy(deep=True),
            sector="custom",
            is_builtin=False,
            defaults=TemplateDefaults(
                horizon=project.horizon.model_copy(deep=True),
                currency=project.currency.model_copy(deep=True),
                capex=[item.model_copy(deep=True) for item in project.capex],
                opex=[item.model_copy(deep=True) for item in project.opex],
                revenues=[item.model_copy(deep=True) for item in project.revenues],
                working_capital=project.working_capital.model_copy(deep=True),
                financing=project.financing.model_copy(deep=True),
                tax=project.tax.model_copy(deep=True),
                discounting=project.discounting.model_copy(deep=True),
                scenarios=[item.model_copy(deep=True) for item in project.scenarios],
            ),
            tree=[node.model_copy(deep=True) for node in project.tree],
        )


def load_template_schema() -> dict[str, Any]:
    """Load the JSON Schema document describing TOP templates."""
    schema_path = _TEMPLATES_DIR / "schema.json"
    with schema_path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Invalid template schema JSON")
    return data


class TemplateRegistry:
    """Loads, validates, registers, and instantiates built-in and custom templates."""

    def __init__(self, *, templates_dir: Path | None = None) -> None:
        self._dir = templates_dir or _TEMPLATES_DIR
        self._builtin: dict[str, TemplateDefinition] = {}
        self._custom: dict[str, TemplateDefinition] = {}
        self._load_builtins()

    def _load_builtins(self) -> None:
        for template_id in BUILTIN_TEMPLATE_IDS:
            path = self._dir / f"{template_id}.json"
            with path.open(encoding="utf-8") as handle:
                raw = json.load(handle)
            template = TemplateDefinition.model_validate(raw)
            if template.id != template_id:
                raise ValueError(f"Template id '{template.id}' mismatches filename '{path.name}'")
            self._builtin[template.id] = template

    def list_templates(self, *, include_custom: bool = True) -> list[TemplateDefinition]:
        """Return built-in templates (in canonical order) plus registered custom templates."""
        items = [self._builtin[tid] for tid in BUILTIN_TEMPLATE_IDS]
        if include_custom:
            items.extend(self._custom.values())
        return items

    def get(self, template_id: str) -> TemplateDefinition:
        """Return a template by ID or raise `KeyError`."""
        if template_id in self._custom:
            return self._custom[template_id]
        if template_id in self._builtin:
            return self._builtin[template_id]
        raise KeyError(f"Template not found: {template_id}")

    def register_custom(self, template: TemplateDefinition) -> TemplateDefinition:
        """Validate and register a custom template (prevents overwriting built-ins)."""
        if template.id in self._builtin:
            raise ValueError(f"Cannot overwrite built-in template '{template.id}'")
        stored = template.model_copy(update={"is_builtin": False}, deep=True)
        self._custom[stored.id] = stored
        return stored

    def unregister_custom(self, template_id: str) -> None:
        """Remove a custom template by ID."""
        if template_id in self._builtin:
            raise ValueError(f"Cannot remove built-in template '{template_id}'")
        self._custom.pop(template_id, None)

    def instantiate_project(
        self,
        template_id: str,
        *,
        mode: ProjectMode = "new",
        name: BilingualText | None = None,
        baseline_project: Project | None = None,
    ) -> Project:
        """Create a new `Project` from any registered template."""
        return self.get(template_id).to_project(
            mode=mode,
            name=name,
            baseline_project=baseline_project,
        )
