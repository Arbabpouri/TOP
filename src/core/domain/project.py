"""Root `Project` aggregate model for TOP feasibility studies."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import Field, model_validator

from core.domain.capex import CapExItem
from core.domain.common import BilingualText, DomainModel, ProjectMode, UnitScale
from core.domain.currency import CurrencyConfig
from core.domain.discounting import DiscountingConfig
from core.domain.horizon import Horizon
from core.domain.loan import FinancingConfig
from core.domain.opex import OpExItem
from core.domain.revenue import RevenueItem
from core.domain.scenario import ScenarioConfig
from core.domain.tax import TaxConfig
from core.domain.tree import TreeNode, validate_unique_node_ids
from core.domain.working_capital import WorkingCapitalConfig


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class Project(DomainModel):
    """Complete feasibility-study model (New or Expansion) persisted as `.cmf.json`."""

    schema_version: int = Field(default=1, ge=1)
    id: str = Field(default_factory=lambda: uuid4().hex)
    name: BilingualText = Field(
        default_factory=lambda: BilingualText(
            en="Untitled Feasibility Study",
            fa="طرح توجیهی بدون نام",
        )
    )
    description: BilingualText = Field(
        default_factory=lambda: BilingualText(
            en="UNIDO COMFAR III feasibility study",
            fa="مطالعه امکان‌سنجی اقتصادی بر مبنای متدولوژی یونیدو",
        )
    )
    sector_id: str = Field(default="blank_custom", min_length=1)
    mode: ProjectMode = "new"
    unit_scale: UnitScale = "ones"
    horizon: Horizon = Field(default_factory=Horizon)
    currency: CurrencyConfig = Field(default_factory=CurrencyConfig)
    tree: list[TreeNode] = Field(default_factory=list)
    capex: list[CapExItem] = Field(default_factory=list)
    opex: list[OpExItem] = Field(default_factory=list)
    revenues: list[RevenueItem] = Field(default_factory=list)
    working_capital: WorkingCapitalConfig = Field(default_factory=WorkingCapitalConfig)
    financing: FinancingConfig = Field(default_factory=FinancingConfig)
    tax: TaxConfig = Field(default_factory=TaxConfig)
    discounting: DiscountingConfig = Field(default_factory=DiscountingConfig)
    scenarios: list[ScenarioConfig] = Field(default_factory=list)
    baseline_project: Project | None = None
    created_at: str = Field(default_factory=_utc_now_iso)
    updated_at: str = Field(default_factory=_utc_now_iso)

    @model_validator(mode="after")
    def _validate_project_integrity(self) -> Project:
        validate_unique_node_ids(self.tree)

        for collection_name, items in (
            ("capex", self.capex),
            ("opex", self.opex),
            ("revenues", self.revenues),
            ("working_capital.items", self.working_capital.items),
            ("financing.loans", self.financing.loans),
            ("scenarios", self.scenarios),
        ):
            seen: set[str] = set()
            for item in items:
                if item.id in seen:
                    raise ValueError(f"Duplicate id '{item.id}' in {collection_name}")
                seen.add(item.id)

        if self.baseline_project is not None and self.baseline_project.baseline_project is not None:
            raise ValueError("Nested baseline_project is not allowed")

        return self

    def touch(self) -> None:
        """Update `updated_at` UTC timestamp."""
        self.updated_at = _utc_now_iso()
