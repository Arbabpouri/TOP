"""Escalation and foreign-exchange series builders (Rule 02)."""

from __future__ import annotations

from core.domain import CurrencyConfig, PriceBasis


def compute_escalation_factors(
    currency: CurrencyConfig,
    total_periods: int,
    *,
    price_basis: PriceBasis | None = None,
) -> list[float]:
    """Compute cumulative escalation multiplier `prod_{k=1..t}(1 + e_k)` per period."""
    basis = price_basis or currency.price_basis
    if basis == "constant":
        return [1.0] * total_periods

    factors: list[float] = []
    cumulative = 1.0
    for idx in range(total_periods):
        period = idx + 1
        rate = currency.escalation_by_period.get(period, currency.default_escalation_rate)
        cumulative *= 1.0 + rate
        factors.append(cumulative)
    return factors


def resolve_fx_series(
    currency: CurrencyConfig,
    item_currency: str,
    total_periods: int,
    *,
    fx_multiplier: float = 1.0,
) -> list[float]:
    """Resolve per-period FX multiplier from `item_currency` into reference currency."""
    if item_currency.upper() == currency.reference_currency:
        return [1.0] * total_periods
    return [
        currency.fx_rate(item_currency, idx + 1) * fx_multiplier for idx in range(total_periods)
    ]
