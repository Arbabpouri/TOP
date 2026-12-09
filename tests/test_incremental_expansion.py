"""Tests for Expansion incremental (with-vs-without) analysis and circular driver detection."""

from __future__ import annotations

import pytest

from core.domain import (
    BilingualText,
    CapExItem,
    DirectDriver,
    DiscountingConfig,
    EquityContribution,
    FinancingConfig,
    Horizon,
    OpExItem,
    PercentageDriver,
    Project,
    RevenueItem,
)
from core.engine import (
    CircularReferenceError,
    resolve_all_drivers,
    run_incremental_analysis,
)


def test_incremental_expansion_with_vs_without() -> None:
    """Expansion adds 500 CapEx in C1 to raise annual net operating revenue by +300/yr."""
    without_project = Project(
        mode="new",
        horizon=Horizon(construction_periods=1, production_periods=3),
        revenues=[
            RevenueItem(
                id="existing_rev",
                label=BilingualText(en="Baseline Sales", fa="فروش پایه"),
                driver=DirectDriver(values={2: 500.0, 3: 500.0, 4: 500.0}),
            )
        ],
        opex=[
            OpExItem(
                id="existing_opex",
                label=BilingualText(en="Baseline OpEx", fa="هزینه پایه"),
                driver=DirectDriver(values={2: 200.0, 3: 200.0, 4: 200.0}),
            )
        ],
        discounting=DiscountingConfig(discount_rate_total_inv=0.10, discount_rate_equity=0.10),
    )

    with_project = Project(
        mode="expansion",
        horizon=Horizon(construction_periods=1, production_periods=3),
        capex=[
            CapExItem(
                id="exp_line",
                label=BilingualText(en="Expansion Line", fa="خط توسعه"),
                driver=DirectDriver(values={1: 500.0}),
                useful_life=3,
                salvage_value_pct=0.0,
            )
        ],
        revenues=[
            RevenueItem(
                id="expanded_rev",
                label=BilingualText(en="Expanded Sales", fa="فروش پس از توسعه"),
                driver=DirectDriver(values={2: 800.0, 3: 800.0, 4: 800.0}),
            )
        ],
        opex=[
            OpExItem(
                id="expanded_opex",
                label=BilingualText(en="Expanded OpEx", fa="هزینه پس از توسعه"),
                driver=DirectDriver(values={2: 200.0, 3: 200.0, 4: 200.0}),
            )
        ],
        financing=FinancingConfig(equity=EquityContribution(contributions_by_period={1: 500.0})),
        discounting=DiscountingConfig(discount_rate_total_inv=0.10, discount_rate_equity=0.10),
        baseline_project=without_project,
    )

    inc = run_incremental_analysis(with_project)
    assert inc.without_results is not None
    assert inc.with_results.balance_verified is True
    assert inc.without_results.balance_verified is True

    inc_row = next(r.values for r in inc.incremental_schedule.rows if r.key == "incremental_net_cf")
    # With 25% tax and dep=500/3: incremental CF starts at -500 then stays positive
    assert inc_row[0] == pytest.approx(-500.0)
    assert all(cf > 200.0 for cf in inc_row[1:])
    assert inc.incremental_kpis.npv_total_investment > 0.0
    assert inc.incremental_kpis.irr_total_investment.converged is True

    # Without baseline, incremental falls back cleanly to standalone project
    standalone = run_incremental_analysis(without_project)
    assert standalone.without_results is None
    assert standalone.incremental_kpis.npv_total_investment == pytest.approx(
        standalone.with_results.kpis.npv_total_investment
    )


def test_circular_driver_reference_raises() -> None:
    project = Project(
        horizon=Horizon(construction_periods=1, production_periods=2),
        opex=[
            OpExItem(
                id="op_a",
                label=BilingualText(en="A", fa="الف"),
                driver=PercentageDriver(base_ref="op_b", ratio=0.1),
            ),
            OpExItem(
                id="op_b",
                label=BilingualText(en="B", fa="ب"),
                driver=PercentageDriver(base_ref="op_a", ratio=0.1),
            ),
        ],
    )
    with pytest.raises(CircularReferenceError) as exc_info:
        resolve_all_drivers(project)
    assert "op_a" in exc_info.value.cycle
