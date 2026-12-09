"""Four-mode value driver specifications for leaf model nodes."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, field_validator

from core.domain.common import BilingualText, DomainModel, validate_period_map

DriverType = Literal["direct", "unit", "percent", "formula"]


class DirectDriver(DomainModel):
    """Explicit amount per period."""

    mode: Literal["direct"] = "direct"
    values: dict[int, float] = Field(default_factory=dict)

    @field_validator("values")
    @classmethod
    def _check_values(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=False)


class UnitDriver(DomainModel):
    """Quantity per period multiplied by unit price."""

    mode: Literal["unit"] = "unit"
    unit_label: BilingualText = Field(default_factory=lambda: BilingualText(en="unit", fa="واحد"))
    unit_price: float = Field(default=0.0, ge=0.0)
    quantities: dict[int, float] = Field(default_factory=dict)
    price_escalation: float = Field(default=0.0, ge=-0.5, le=5.0)

    @field_validator("quantities")
    @classmethod
    def _check_quantities(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=False)


class PercentageDriver(DomainModel):
    """Value computed as a percentage (`ratio`) of a named base metric or node."""

    mode: Literal["percent"] = "percent"
    base_ref: str = Field(..., min_length=1)
    ratio: float = Field(default=0.0, ge=0.0, le=10.0)
    ratio_by_period: dict[int, float] = Field(default_factory=dict)

    @field_validator("ratio_by_period")
    @classmethod
    def _check_ratios(cls, value: dict[int, float]) -> dict[int, float]:
        for period, rate in value.items():
            if period < 1:
                raise ValueError(f"Period index must be >= 1, got {period}")
            if not 0.0 <= rate <= 10.0:
                raise ValueError(f"Percentage ratio in period {period} out of bounds: {rate}")
        return value


class FormulaFactor(DomainModel):
    """Single labelled factor inside a 4-factor formula (`A * B * C * multiplier`)."""

    label: BilingualText
    default_value: float = Field(default=1.0, ge=0.0)
    values_by_period: dict[int, float] = Field(default_factory=dict)

    @field_validator("values_by_period")
    @classmethod
    def _check_factor_periods(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=False)

    def value_for_period(self, period: int) -> float:
        """Return factor value for a given period."""
        return self.values_by_period.get(period, self.default_value)


class FormulaDriver(DomainModel):
    """Four-factor product `factor_a * factor_b * factor_c * multiplier`."""

    mode: Literal["formula"] = "formula"
    factor_a: FormulaFactor
    factor_b: FormulaFactor
    factor_c: FormulaFactor
    multiplier: float = Field(default=1.0, ge=0.0)
    multiplier_label: BilingualText = Field(
        default_factory=lambda: BilingualText(en="Multiplier", fa="ضریب")
    )


DriverSpec = Annotated[
    DirectDriver | UnitDriver | PercentageDriver | FormulaDriver,
    Field(discriminator="mode"),
]
