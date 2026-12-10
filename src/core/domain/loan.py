"""Financing, equity contributions, and debt facility models."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator, model_validator

from core.domain.common import BilingualText, DomainModel, validate_period_map

RepaymentType = Literal["equal_principal", "annuity", "bullet", "custom"]
IDCMode = Literal["capitalize", "expense"]


class EquityContribution(DomainModel):
    """Paid-in equity inflows by period and optional share-capital target."""

    contributions_by_period: dict[int, float] = Field(default_factory=dict)
    initial_cash: float = Field(default=0.0, ge=0.0)

    @field_validator("contributions_by_period")
    @classmethod
    def _check_contributions(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=False)


class LoanFacility(DomainModel):
    """Term loan facility with disbursement, fees, grace, repayment, and IDC mode."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    label: BilingualText
    currency: str = Field(default="USD", min_length=3, max_length=6)
    enabled: bool = True
    principal: float = Field(default=0.0, ge=0.0)
    disbursement_by_period: dict[int, float] = Field(default_factory=dict)
    interest_rate: float = Field(default=0.08, ge=0.0, le=2.0)
    commitment_fee_rate: float = Field(default=0.0, ge=0.0, le=0.5)
    upfront_fee_rate: float = Field(default=0.0, ge=0.0, le=0.5)
    grace_periods: int = Field(default=0, ge=0, le=20)
    repayment_periods: int = Field(default=5, ge=1, le=40)
    repayment_start_period: int | None = Field(default=None, ge=1)
    repayment_type: RepaymentType = "equal_principal"
    custom_repayments: dict[int, float] = Field(default_factory=dict)
    idc_mode: IDCMode = "capitalize"

    @field_validator("disbursement_by_period", "custom_repayments")
    @classmethod
    def _check_schedules(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=False)

    @model_validator(mode="after")
    def _validate_custom_repayment(self) -> LoanFacility:
        if self.repayment_type == "custom" and self.principal > 0 and not self.custom_repayments:
            raise ValueError(
                f"Loan '{self.id}' with repayment_type='custom' requires custom_repayments"
            )
        return self


class FinancingConfig(DomainModel):
    """Complete project financing structure including overdraft assumptions."""

    equity: EquityContribution = Field(default_factory=EquityContribution)
    loans: list[LoanFacility] = Field(default_factory=list)
    overdraft_interest_rate: float = Field(default=0.12, ge=0.0, le=2.0)
    overdraft_limit: float | None = Field(default=None, ge=0.0)
    minimum_cash_balance: float = Field(default=0.0, ge=0.0)
