"""Operations stage: capacity-adjusted revenues and fixed/variable OpEx split (Rule 02)."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import Project
from core.engine.drivers import ResolvedDrivers


@dataclass(frozen=True, slots=True)
class OperationsResult:
    """Capacity-adjusted sales revenues and operating costs per period."""

    revenues_by_item: dict[str, list[float]]
    opex_by_item: dict[str, list[float]]
    total_revenue: list[float]
    total_opex: list[float]
    fixed_opex: list[float]
    variable_opex: list[float]
    raw_materials_cost: list[float]


def compute_operations(project: Project, resolved: ResolvedDrivers) -> OperationsResult:
    """Apply production-phase gating and `u_t` fixed/variable scaling."""
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods
    utilization = project.horizon.capacity_utilization

    revenues_by_item: dict[str, list[float]] = {}
    total_revenue = [0.0] * total_periods

    for rev_item in project.revenues:
        base = resolved.revenues.get(rev_item.id, [0.0] * total_periods)
        out = [0.0] * total_periods
        if rev_item.enabled:
            for t in range(n, total_periods):
                u_t = utilization[t - n] if rev_item.capacity_linked else 1.0
                out[t] = base[t] * u_t
                total_revenue[t] += out[t]
        revenues_by_item[rev_item.id] = out

    opex_by_item: dict[str, list[float]] = {}
    total_opex = [0.0] * total_periods
    fixed_opex = [0.0] * total_periods
    variable_opex = [0.0] * total_periods
    raw_materials_cost = [0.0] * total_periods

    for opex_item in project.opex:
        base = resolved.opex.get(opex_item.id, [0.0] * total_periods)
        out = [0.0] * total_periods
        if opex_item.enabled:
            v = opex_item.variable_share
            for t in range(n, total_periods):
                u_t = utilization[t - n]
                fixed_part = base[t] * (1.0 - v)
                var_part = base[t] * v * u_t
                cost = fixed_part + var_part
                out[t] = cost
                fixed_opex[t] += fixed_part
                variable_opex[t] += var_part
                total_opex[t] += cost
                if opex_item.category == "raw_materials":
                    raw_materials_cost[t] += cost
        opex_by_item[opex_item.id] = out

    return OperationsResult(
        revenues_by_item=revenues_by_item,
        opex_by_item=opex_by_item,
        total_revenue=total_revenue,
        total_opex=total_opex,
        fixed_opex=fixed_opex,
        variable_opex=variable_opex,
        raw_materials_cost=raw_materials_cost,
    )
