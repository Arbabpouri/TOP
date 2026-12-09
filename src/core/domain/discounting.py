"""Discounting rates, WACC helper inputs, and MIRR reinvestment parameters."""

from __future__ import annotations

from pydantic import Field, model_validator

from core.domain.common import DomainModel


class DiscountingConfig(DomainModel):
    """Discount rates for Total Investment (unlevered), Equity (levered), and Economic DCF."""

    discount_rate_total_inv: float = Field(default=0.12, ge=0.0, le=2.0)
    discount_rate_equity: float = Field(default=0.15, ge=0.0, le=2.0)
    economic_discount_rate: float = Field(default=0.10, ge=0.0, le=2.0)
    cost_of_equity: float | None = Field(default=None, ge=0.0, le=2.0)
    cost_of_debt: float | None = Field(default=None, ge=0.0, le=2.0)
    equity_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    debt_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    reinvestment_rate: float | None = Field(default=None, ge=0.0, le=2.0)

    @model_validator(mode="after")
    def _validate_wacc_weights(self) -> DiscountingConfig:
        if (
            self.equity_weight is not None
            and self.debt_weight is not None
            and abs((self.equity_weight + self.debt_weight) - 1.0) > 1e-6
        ):
            raise ValueError("equity_weight + debt_weight must equal 1.0")
        return self

    def compute_wacc(self, tax_rate: float) -> float | None:
        """Compute `E/(E+D)*k_e + D/(E+D)*k_d*(1 - tau)` when WACC inputs are set."""
        if (
            self.cost_of_equity is None
            or self.cost_of_debt is None
            or self.equity_weight is None
            or self.debt_weight is None
        ):
            return None
        return self.equity_weight * self.cost_of_equity + self.debt_weight * self.cost_of_debt * (
            1.0 - tax_rate
        )
