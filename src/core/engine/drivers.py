"""Driver resolution stage converting all 4 driver modes to per-period series."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import (
    DirectDriver,
    DriverSpec,
    FormulaDriver,
    PercentageDriver,
    PriceBasis,
    Project,
    ScenarioConfig,
    UnitDriver,
)
from core.engine.errors import CircularReferenceError
from core.engine.escalation import compute_escalation_factors, resolve_fx_series


@dataclass(frozen=True, slots=True)
class ResolvedDrivers:
    """Per-item full-capacity monetary series in reference currency."""

    capex: dict[str, list[float]]
    revenues: dict[str, list[float]]
    opex: dict[str, list[float]]
    escalation_factors: list[float]


def _resolve_non_percent_driver(
    driver: DirectDriver | UnitDriver | FormulaDriver,
    total_periods: int,
    *,
    price_basis: PriceBasis,
    esc_factors: list[float],
    fx_rates: list[float],
) -> list[float]:
    values = [0.0] * total_periods
    if isinstance(driver, DirectDriver):
        for idx in range(total_periods):
            base = driver.values.get(idx + 1, 0.0)
            values[idx] = base * fx_rates[idx] * esc_factors[idx]
        return values

    if isinstance(driver, UnitDriver):
        for idx in range(total_periods):
            qty = driver.quantities.get(idx + 1, 0.0)
            unit_esc = (1.0 + driver.price_escalation) ** idx if price_basis == "current" else 1.0
            values[idx] = qty * driver.unit_price * unit_esc * fx_rates[idx] * esc_factors[idx]
        return values

    for idx in range(total_periods):
        period = idx + 1
        a = driver.factor_a.value_for_period(period)
        b = driver.factor_b.value_for_period(period)
        c = driver.factor_c.value_for_period(period)
        values[idx] = a * b * c * driver.multiplier * fx_rates[idx] * esc_factors[idx]
    return values


def resolve_all_drivers(
    project: Project,
    *,
    price_basis: PriceBasis | None = None,
    scenario: ScenarioConfig | None = None,
) -> ResolvedDrivers:
    """Resolve CapEx, Revenue, and OpEx drivers to reference-currency series."""
    total_periods = project.horizon.total_periods
    basis = price_basis or project.currency.price_basis
    esc_factors = compute_escalation_factors(project.currency, total_periods, price_basis=basis)
    fx_mult = scenario.fx_multiplier if scenario is not None else 1.0

    # Map item ID -> (kind, driver, item_currency, enabled)
    registry: dict[str, tuple[str, DriverSpec, str, bool]] = {}
    for capex_item in project.capex:
        registry[capex_item.id] = (
            "capex",
            capex_item.driver,
            capex_item.currency,
            capex_item.enabled,
        )
    for rev_item in project.revenues:
        registry[rev_item.id] = (
            "revenue",
            rev_item.driver,
            rev_item.currency,
            rev_item.enabled,
        )
    for opex_item in project.opex:
        registry[opex_item.id] = (
            "opex",
            opex_item.driver,
            opex_item.currency,
            opex_item.enabled,
        )

    memo: dict[str, list[float]] = {}
    visiting: list[str] = []

    def _node_multiplier(item_id: str, kind: str) -> float:
        mult = 1.0
        if scenario is not None:
            if kind == "capex":
                mult *= scenario.capex_multiplier
            elif kind == "revenue":
                mult *= scenario.price_multiplier * scenario.volume_multiplier
            elif kind == "opex":
                mult *= scenario.opex_multiplier
            if item_id in scenario.node_multipliers:
                mult *= scenario.node_multipliers[item_id]
        return mult

    def _resolve_item(item_id: str) -> list[float]:
        if item_id in memo:
            return memo[item_id]
        if item_id in visiting:
            cycle_start = visiting.index(item_id)
            raise CircularReferenceError([*visiting[cycle_start:], item_id])

        entry = registry.get(item_id)
        if entry is None:
            return [0.0] * total_periods

        kind, driver, item_currency, enabled = entry
        if not enabled:
            memo[item_id] = [0.0] * total_periods
            return memo[item_id]

        visiting.append(item_id)
        try:
            fx_rates = resolve_fx_series(
                project.currency,
                item_currency,
                total_periods,
                fx_multiplier=fx_mult,
            )
            if isinstance(driver, PercentageDriver):
                base_series = _resolve_ref(driver.base_ref)
                series = [
                    base_series[idx] * driver.ratio_by_period.get(idx + 1, driver.ratio)
                    for idx in range(total_periods)
                ]
            else:
                series = _resolve_non_percent_driver(
                    driver,
                    total_periods,
                    price_basis=basis,
                    esc_factors=esc_factors,
                    fx_rates=fx_rates,
                )
        finally:
            visiting.pop()

        mult = _node_multiplier(item_id, kind)
        if mult != 1.0:
            series = [val * mult for val in series]

        memo[item_id] = series
        return series

    def _resolve_ref(base_ref: str) -> list[float]:
        if base_ref in registry:
            return _resolve_item(base_ref)
        if base_ref == "capex.total":
            return _sum_group("capex")
        if base_ref == "revenue.total":
            return _sum_group("revenue")
        if base_ref == "opex.total":
            return _sum_group("opex")
        return [0.0] * total_periods

    def _sum_group(target_kind: str) -> list[float]:
        agg_key = f"__agg_{target_kind}"
        if agg_key in visiting:
            cycle_start = visiting.index(agg_key)
            raise CircularReferenceError([*visiting[cycle_start:], agg_key])
        visiting.append(agg_key)
        try:
            totals = [0.0] * total_periods
            for item_id, (kind, _, _, _) in registry.items():
                if kind == target_kind:
                    series = _resolve_item(item_id)
                    for idx in range(total_periods):
                        totals[idx] += series[idx]
            return totals
        finally:
            visiting.pop()

    capex_out = {item.id: _resolve_item(item.id) for item in project.capex}
    rev_out = {item.id: _resolve_item(item.id) for item in project.revenues}
    opex_out = {item.id: _resolve_item(item.id) for item in project.opex}

    return ResolvedDrivers(
        capex=capex_out,
        revenues=rev_out,
        opex=opex_out,
        escalation_factors=esc_factors,
    )
