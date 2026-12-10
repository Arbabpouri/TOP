"""Working capital (MDC / Days-of-Coverage) domain models."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from core.domain.common import BilingualText, DomainModel, validate_period_map

WorkingCapitalSide = Literal["asset", "liability"]
WorkingCapitalBase = Literal[
    "raw_materials",
    "operating_costs",
    "sales_revenue",
    "production_costs",
    "cash_opex",
    "custom",
]


class WorkingCapitalItem(DomainModel):
    """Single current asset or current liability working capital line (MDC >= 0)."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    label: BilingualText
    side: WorkingCapitalSide
    mdc: float = Field(default=0.0, ge=0.0, le=360.0)
    base_flow: WorkingCapitalBase = "operating_costs"
    custom_base_by_period: dict[int, float] = Field(default_factory=dict)
    enabled: bool = True

    @field_validator("custom_base_by_period")
    @classmethod
    def _check_custom_base(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=False)

    @property
    def coefficient_of_turnover(self) -> float:
        """UNIDO Coefficient of Turnover: `360 / MDC` when `MDC > 0`, else `0`."""
        return 360.0 / self.mdc if self.mdc > 0.0 else 0.0


class WorkingCapitalConfig(DomainModel):
    """Working capital lines and terminal recovery configuration."""

    items: list[WorkingCapitalItem] = Field(default_factory=list)
    recover_at_horizon_end: bool = True
