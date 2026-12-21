"""Sensitivity analysis: 1D sweeps, Brent switching values, 2D grids, and scenarios."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from core.domain import BilingualText, CalculationResults, Project, ScenarioConfig
from core.engine.pipeline import run_financial_engine
from core.math.solvers import brentq


@dataclass(frozen=True, slots=True)
class SweepPoint:
    """Single point along a 1D or 2D sensitivity sweep."""

    delta: float
    npv_total_investment: float
    irr_total_investment: float | None
    npv_equity: float
    irr_equity: float | None


@dataclass(frozen=True, slots=True)
class SwitchingValueResult:
    """Relative change `delta` where `NPV(delta) == target_npv`."""

    variable: str
    target_npv: float
    delta: float | None
    converged: bool
    message: str = ""


def _scenario_for_delta(
    variable: str,
    delta: float,
    *,
    base: ScenarioConfig | None = None,
    base_discount_rate: float | None = None,
) -> ScenarioConfig:
    """Build a `ScenarioConfig` applying relative `delta` to the target variable.

    For `discount_rate`, when `base_discount_rate` is provided, `delta` is treated
    as a relative multiplier (`r * (1 + delta) -> disc_delta = r * delta`); otherwise
    it is added directly as an absolute percentage-point delta.
    """
    factor = max(1e-6, 1.0 + delta)
    price_mult = base.price_multiplier if base is not None else 1.0
    volume_mult = base.volume_multiplier if base is not None else 1.0
    capex_mult = base.capex_multiplier if base is not None else 1.0
    opex_mult = base.opex_multiplier if base is not None else 1.0
    fx_mult = base.fx_multiplier if base is not None else 1.0
    disc_delta = base.discount_rate_delta if base is not None else 0.0
    node_mults = dict(base.node_multipliers) if base is not None else {}

    if variable == "price":
        price_mult *= factor
    elif variable == "volume":
        volume_mult *= factor
    elif variable == "capex":
        capex_mult *= factor
    elif variable == "opex":
        opex_mult *= factor
    elif variable == "fx":
        fx_mult *= factor
    elif variable == "discount_rate":
        if base_discount_rate is not None:
            disc_delta += base_discount_rate * delta
        else:
            disc_delta += delta
    elif variable.startswith("node:"):
        node_id = variable.split(":", 1)[1]
        node_mults[node_id] = node_mults.get(node_id, 1.0) * factor
    else:
        raise ValueError(f"Unsupported sensitivity variable: {variable}")

    return ScenarioConfig(
        id="sensitivity_probe",
        name=BilingualText(en="Probe", fa="آزمون"),
        price_multiplier=price_mult,
        volume_multiplier=volume_mult,
        capex_multiplier=capex_mult,
        opex_multiplier=opex_mult,
        fx_multiplier=fx_mult,
        discount_rate_delta=disc_delta,
        node_multipliers=node_mults,
    )


def run_1d_sweep(
    project: Project,
    variable: str,
    deltas: Sequence[float] = (-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3),
    *,
    relative_discount_rate: bool = False,
) -> list[SweepPoint]:
    """Evaluate NPV and IRR across a 1D sequence of deltas."""
    base_r = project.discounting.discount_rate_total_inv if relative_discount_rate else None
    points: list[SweepPoint] = []
    for delta in deltas:
        scen = _scenario_for_delta(variable, delta, base_discount_rate=base_r)
        res = run_financial_engine(project, scenario=scen, include_economic=False)
        points.append(
            SweepPoint(
                delta=delta,
                npv_total_investment=res.kpis.npv_total_investment,
                irr_total_investment=res.kpis.irr_total_investment.value,
                npv_equity=res.kpis.npv_equity,
                irr_equity=res.kpis.irr_equity.value,
            )
        )
    return points


def find_switching_value(
    project: Project,
    variable: str,
    *,
    target_npv: float = 0.0,
    lower: float = -0.9,
    upper: float = 2.0,
    relative_discount_rate: bool = False,
) -> SwitchingValueResult:
    """Solve for the delta where `NPV_total_investment == target_npv` via `brentq`."""
    base_r = project.discounting.discount_rate_total_inv if relative_discount_rate else None
    if variable == "discount_rate" and not relative_discount_rate:
        eff_lower = max(lower, -0.5)
        eff_upper = min(upper, 1.0)
    else:
        eff_lower = lower
        eff_upper = upper
    if eff_lower >= eff_upper:
        return SwitchingValueResult(
            variable=variable,
            target_npv=target_npv,
            delta=None,
            converged=False,
            message="Empty search interval after parameter bounds",
        )

    def objective(delta: float) -> float:
        scen = _scenario_for_delta(variable, delta, base_discount_rate=base_r)
        res = run_financial_engine(project, scenario=scen, include_economic=False)
        return res.kpis.npv_total_investment - target_npv

    res = brentq(objective, eff_lower, eff_upper, xtol=1e-6, rtol=1e-6, maxiter=60)
    return SwitchingValueResult(
        variable=variable,
        target_npv=target_npv,
        delta=res.value,
        converged=res.converged,
        message=res.message,
    )


def run_2d_grid(
    project: Project,
    var_x: str,
    deltas_x: Sequence[float],
    var_y: str,
    deltas_y: Sequence[float],
) -> list[list[SweepPoint]]:
    """Compute a 2D sensitivity matrix (`len(deltas_y) x len(deltas_x)`)."""
    grid: list[list[SweepPoint]] = []
    for dy in deltas_y:
        row: list[SweepPoint] = []
        scen_y = _scenario_for_delta(var_y, dy)
        for dx in deltas_x:
            scen_xy = _scenario_for_delta(var_x, dx, base=scen_y)
            res = run_financial_engine(project, scenario=scen_xy, include_economic=False)
            row.append(
                SweepPoint(
                    delta=dx,
                    npv_total_investment=res.kpis.npv_total_investment,
                    irr_total_investment=res.kpis.irr_total_investment.value,
                    npv_equity=res.kpis.npv_equity,
                    irr_equity=res.kpis.irr_equity.value,
                )
            )
        grid.append(row)
    return grid


def run_scenarios(
    project: Project,
    scenarios: Sequence[ScenarioConfig] | None = None,
) -> dict[str, CalculationResults]:
    """Run all configured or supplied scenarios and return results keyed by scenario ID."""
    active = list(scenarios) if scenarios is not None else list(project.scenarios)
    if not active:
        active = [
            ScenarioConfig(
                id="base",
                name=BilingualText(en="Base Case", fa="سناریوی پایه"),
            ),
            ScenarioConfig(
                id="optimistic",
                name=BilingualText(en="Optimistic", fa="خوش‌بینانه"),
                price_multiplier=1.1,
                volume_multiplier=1.1,
                opex_multiplier=0.95,
            ),
            ScenarioConfig(
                id="pessimistic",
                name=BilingualText(en="Pessimistic", fa="بدبینانه"),
                price_multiplier=0.9,
                volume_multiplier=0.9,
                capex_multiplier=1.1,
                opex_multiplier=1.05,
            ),
        ]

    return {scen.id: run_financial_engine(project, scenario=scen) for scen in active}
