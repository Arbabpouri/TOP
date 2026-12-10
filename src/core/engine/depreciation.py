"""Fixed investment, replacement cycles, salvage, and depreciation schedules."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import CapExItem, Project


@dataclass(frozen=True, slots=True)
class DepreciationResult:
    """CapEx additions, depreciation schedules, and fixed-asset balances."""

    additions_by_item: dict[str, list[float]]
    depreciation_by_item: dict[str, list[float]]
    total_capex: list[float]
    total_depreciation: list[float]
    gross_fixed_assets: list[float]
    accumulated_depreciation: list[float]
    net_fixed_assets: list[float]
    salvage_value_end: float


def _cohort_depreciation(
    item: CapExItem,
    cost: float,
    dep_start: int,
    total_periods: int,
) -> list[float]:
    """Compute per-period depreciation for a single asset cohort placed at `dep_start`."""
    sched = [0.0] * total_periods
    if cost <= 0.0 or item.depreciation_method == "none" or dep_start >= total_periods:
        return sched

    life = item.useful_life
    salvage_floor = cost * item.salvage_value_pct
    depreciable_base = max(0.0, cost - salvage_floor)
    if depreciable_base <= 0.0:
        return sched

    method = item.depreciation_method
    if method == "straight_line":
        annual = depreciable_base / life
        for age in range(life):
            t = dep_start + age
            if t >= total_periods:
                break
            sched[t] = annual
        return sched

    if method == "sum_of_years_digits":
        syd_denom = life * (life + 1) / 2.0
        for age in range(life):
            t = dep_start + age
            if t >= total_periods:
                break
            sched[t] = depreciable_base * (life - age) / syd_denom
        return sched

    if method == "custom":
        cum = 0.0
        for age, rate in enumerate(item.custom_depreciation_rates):
            t = dep_start + age
            if t >= total_periods:
                break
            dep = min(cost * rate, depreciable_base - cum)
            if dep > 0.0:
                sched[t] = dep
                cum += dep
        return sched

    # Declining balance or DDB-to-SL switch
    book_value = cost
    rate = (2.0 / life) if method == "ddb_to_sl" else item.declining_balance_rate
    for age in range(life):
        t = dep_start + age
        if t >= total_periods or book_value <= salvage_floor + 1e-12:
            break
        rem_years = life - age
        db_dep = book_value * rate
        if method == "ddb_to_sl":
            sl_dep = (book_value - salvage_floor) / rem_years
            dep = sl_dep if sl_dep >= db_dep else db_dep
        else:
            dep = db_dep
        dep = min(dep, book_value - salvage_floor)
        if dep > 0.0:
            sched[t] = dep
            book_value -= dep

    return sched


def compute_depreciation_and_capex(
    project: Project,
    base_capex_by_item: dict[str, list[float]],
    escalation_factors: list[float],
) -> DepreciationResult:
    """Compute CapEx additions (including replacements) and depreciation across all periods."""
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods

    additions_by_item: dict[str, list[float]] = {}
    depreciation_by_item: dict[str, list[float]] = {}
    total_capex = [0.0] * total_periods
    total_depreciation = [0.0] * total_periods

    for item in project.capex:
        base_series = base_capex_by_item.get(item.id, [0.0] * total_periods)
        additions = list(base_series)
        dep_series = [0.0] * total_periods

        if not item.enabled:
            additions_by_item[item.id] = [0.0] * total_periods
            depreciation_by_item[item.id] = dep_series
            continue

        # Initial cohorts placed at each period with positive addition
        cohorts: list[tuple[int, float]] = []
        for t in range(total_periods):
            cost = additions[t]
            if cost > 0.0:
                dep_start = max(t, n)
                cohorts.append((dep_start, cost))

                # Schedule replacements at `dep_start + k * replacement_cycle` inside horizon
                if item.replacement_cycle is not None and item.replacement_cycle > 0:
                    real_cost = cost / escalation_factors[t] if escalation_factors[t] > 0 else cost
                    rep_t = dep_start + item.replacement_cycle
                    while rep_t < total_periods:
                        rep_cost = real_cost * escalation_factors[rep_t]
                        additions[rep_t] += rep_cost
                        cohorts.append((rep_t, rep_cost))
                        rep_t += item.replacement_cycle

        for dep_start, cost in cohorts:
            cohort_dep = _cohort_depreciation(item, cost, dep_start, total_periods)
            for t in range(total_periods):
                dep_series[t] += cohort_dep[t]

        additions_by_item[item.id] = additions
        depreciation_by_item[item.id] = dep_series
        for t in range(total_periods):
            total_capex[t] += additions[t]
            total_depreciation[t] += dep_series[t]

    gross_fixed_assets = [0.0] * total_periods
    accumulated_depreciation = [0.0] * total_periods
    net_fixed_assets = [0.0] * total_periods
    cum_gross = 0.0
    cum_dep = 0.0
    for t in range(total_periods):
        cum_gross += total_capex[t]
        cum_dep += total_depreciation[t]
        gross_fixed_assets[t] = cum_gross
        accumulated_depreciation[t] = cum_dep
        net_fixed_assets[t] = cum_gross - cum_dep

    salvage_value_end = net_fixed_assets[-1] if net_fixed_assets else 0.0

    return DepreciationResult(
        additions_by_item=additions_by_item,
        depreciation_by_item=depreciation_by_item,
        total_capex=total_capex,
        total_depreciation=total_depreciation,
        gross_fixed_assets=gross_fixed_assets,
        accumulated_depreciation=accumulated_depreciation,
        net_fixed_assets=net_fixed_assets,
        salvage_value_end=salvage_value_end,
    )
