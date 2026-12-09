"""Fixed investment (CapEx) and depreciation metadata."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from core.domain.common import BilingualText, DomainModel
from core.domain.drivers import DirectDriver, DriverSpec

DepreciationMethod = Literal[
    "straight_line",
    "declining_balance",
    "ddb_to_sl",
    "sum_of_years_digits",
    "custom",
    "none",
]

CapExCategory = Literal[
    "land",
    "civil_works",
    "machinery_equipment",
    "pre_production",
    "intangibles",
    "other",
]


class CapExItem(DomainModel):
    """Capital expenditure line item with depreciation and replacement parameters."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    label: BilingualText
    category: CapExCategory = "machinery_equipment"
    currency: str = Field(default="USD", min_length=3, max_length=6)
    enabled: bool = True
    driver: DriverSpec = Field(default_factory=DirectDriver)
    depreciation_method: DepreciationMethod = "straight_line"
    useful_life: int = Field(default=10, ge=1, le=50)
    declining_balance_rate: float = Field(default=0.2, ge=0.0, le=1.0)
    salvage_value_pct: float = Field(default=0.0, ge=0.0, le=1.0)
    replacement_cycle: int | None = Field(default=None, ge=1, le=50)
    custom_depreciation_rates: list[float] = Field(default_factory=list)
    shadow_factor: float = Field(default=1.0, gt=0.0)

    @model_validator(mode="after")
    def _validate_custom_rates(self) -> CapExItem:
        if self.category == "land" and self.depreciation_method != "none":
            raise ValueError("Land assets cannot be depreciated; use depreciation_method='none'")
        if self.depreciation_method == "custom":
            if not self.custom_depreciation_rates:
                raise ValueError(
                    "custom_depreciation_rates must be provided for custom depreciation"
                )
            for rate in self.custom_depreciation_rates:
                if not 0.0 <= rate <= 1.0:
                    raise ValueError(f"Custom depreciation rate must be in [0, 1], got {rate}")
        return self
