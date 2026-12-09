"""Corporate tax, tax holiday, loss carry-forward, and reserve policy."""

from __future__ import annotations

from pydantic import Field, model_validator

from core.domain.common import DomainModel


class TaxBracket(DomainModel):
    """Progressive taxable income bracket (`upper_bound=None` for top open bracket)."""

    upper_bound: float | None = Field(default=None, gt=0.0)
    rate: float = Field(..., ge=0.0, le=1.0)


class TaxConfig(DomainModel):
    """UNIDO corporate taxation, incentives, legal reserve, and dividend rules."""

    corporate_tax_rate: float = Field(default=0.25, ge=0.0, le=1.0)
    tax_holiday_periods: int = Field(default=0, ge=0, le=40)
    loss_carry_forward_periods: int = Field(default=5, ge=0, le=40)
    investment_tax_credit_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    brackets: list[TaxBracket] = Field(default_factory=list)
    legal_reserve_rate: float = Field(default=0.05, ge=0.0, le=1.0)
    legal_reserve_cap_ratio: float = Field(default=0.10, ge=0.0, le=1.0)
    dividend_payout_ratio: float = Field(default=0.0, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_brackets(self) -> TaxConfig:
        prev_upper = 0.0
        for idx, bracket in enumerate(self.brackets):
            if bracket.upper_bound is None:
                if idx != len(self.brackets) - 1:
                    raise ValueError("Unbounded tax bracket may only appear last")
            else:
                if bracket.upper_bound <= prev_upper:
                    raise ValueError("Tax bracket upper bounds must be strictly increasing")
                prev_upper = bracket.upper_bound
        return self
