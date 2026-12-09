"""Currency, foreign exchange, and escalation configuration."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from core.domain.common import DomainModel

PriceBasis = Literal["constant", "current"]


class SecondaryCurrency(DomainModel):
    """Foreign currency definition and exchange rate relative to reference currency."""

    code: str = Field(..., min_length=3, max_length=6)
    rate_to_reference: float = Field(..., gt=0.0)
    rates_by_period: dict[int, float] = Field(default_factory=dict)

    @field_validator("code")
    @classmethod
    def _uppercase_code(cls, value: str) -> str:
        return value.upper()

    @field_validator("rates_by_period")
    @classmethod
    def _check_period_rates(cls, value: dict[int, float]) -> dict[int, float]:
        for period, rate in value.items():
            if period < 1:
                raise ValueError(f"Period index must be >= 1, got {period}")
            if rate <= 0.0:
                raise ValueError(f"FX rate in period {period} must be > 0, got {rate}")
        return value

    def rate_for_period(self, period: int) -> float:
        """Return period-specific FX rate or fallback to baseline rate."""
        return self.rates_by_period.get(period, self.rate_to_reference)


class CurrencyConfig(DomainModel):
    """Reference currency, foreign currencies, and per-period escalation schedule."""

    reference_currency: str = Field(default="USD", min_length=3, max_length=6)
    price_basis: PriceBasis = "constant"
    default_escalation_rate: float = Field(default=0.0, ge=-0.5, le=5.0)
    escalation_by_period: dict[int, float] = Field(default_factory=dict)
    secondary_currencies: list[SecondaryCurrency] = Field(default_factory=list)

    @field_validator("reference_currency")
    @classmethod
    def _uppercase_ref(cls, value: str) -> str:
        return value.upper()

    @field_validator("escalation_by_period")
    @classmethod
    def _check_escalation(cls, value: dict[int, float]) -> dict[int, float]:
        for period, rate in value.items():
            if period < 1:
                raise ValueError(f"Period index must be >= 1, got {period}")
            if not -0.5 <= rate <= 5.0:
                raise ValueError(f"Escalation rate in period {period} out of bounds: {rate}")
        return value

    def fx_rate(self, currency_code: str, period: int) -> float:
        """Resolve FX rate to reference currency for `currency_code` in `period`."""
        normalized = currency_code.upper()
        if normalized == self.reference_currency:
            return 1.0
        for item in self.secondary_currencies:
            if item.code == normalized:
                return item.rate_for_period(period)
        raise ValueError(f"Unknown currency code: {currency_code}")
