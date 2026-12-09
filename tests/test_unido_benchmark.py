"""Hand-verified UNIDO COMFAR III benchmark, depreciation, tax, economic, and sensitivity tests."""

from __future__ import annotations

import pytest

from core.domain import (
    BilingualText,
    CapExItem,
    CurrencyConfig,
    DirectDriver,
    DiscountingConfig,
    EquityContribution,
    FinancingConfig,
    Horizon,
    OpExItem,
    Project,
    RevenueItem,
    ScenarioConfig,
    SecondaryCurrency,
    TaxBracket,
    TaxConfig,
)
from core.engine import (
    compute_depreciation_and_capex,
    compute_escalation_factors,
    find_switching_value,
    run_1d_sweep,
    run_2d_grid,
    run_financial_engine,
    run_scenarios,
)
from core.math import irr, mirr, npv


def test_unido_benchmark_hand_verified() -> None:
    """Hand-verified UNIDO benchmark (1C + 3P, all-equity, constant prices):
    - C1 (period 1): CapEx = 1000 (SL, 3-yr life, salvage=10% -> salvage=100, dep=300/yr in P1..P3)
    - P1..P3 (periods 2..4):
      * Capacity utilization = [0.5, 1.0, 1.0]
      * Full-capacity revenue = 1000 -> actual = [0, 500, 1000, 1000]
      * Full-capacity opex = 400 with v = 0.5 -> actual = [0, 300, 400, 400]
      * Dep = [0, 300, 300, 300]
      * EBIT = [0, -100, 300, 300]
      * Tax = 20%, loss carry-forward = 5 yrs:
        - P1: EBT=-100 -> loss bucket 100, tax=0
        - P2: EBT=+300 -> offsets 100 loss -> taxable=200 -> tax=40
        - P3: EBT=+300 -> taxable=300 -> tax=60
      * Terminal recovery in P3: salvage NBV = 100
      * Unlevered Net CF (t=1..4): [-1000, 200, 560, 640]
      * At r=10%: NPV = -1000/1.1 + 200/1.1^2 + 560/1.1^3 + 640/1.1^4
    """
    project = Project(
        horizon=Horizon(
            construction_periods=1,
            production_periods=3,
            capacity_utilization=[0.5, 1.0, 1.0],
        ),
        currency=CurrencyConfig(reference_currency="USD", price_basis="constant"),
        capex=[
            CapExItem(
                id="plant",
                label=BilingualText(en="Plant", fa="کارخانه"),
                driver=DirectDriver(values={1: 1000.0}),
                depreciation_method="straight_line",
                useful_life=3,
                salvage_value_pct=0.10,
                shadow_factor=0.90,
            )
        ],
        revenues=[
            RevenueItem(
                id="sales",
                label=BilingualText(en="Sales", fa="فروش"),
                driver=DirectDriver(values={2: 1000.0, 3: 1000.0, 4: 1000.0}),
                shadow_factor=1.10,
            )
        ],
        opex=[
            OpExItem(
                id="opex",
                label=BilingualText(en="OpEx", fa="عملیاتی"),
                driver=DirectDriver(values={2: 400.0, 3: 400.0, 4: 400.0}),
                variable_share=0.5,
                shadow_factor=1.0,
            )
        ],
        financing=FinancingConfig(equity=EquityContribution(contributions_by_period={1: 1000.0})),
        tax=TaxConfig(
            corporate_tax_rate=0.20,
            tax_holiday_periods=0,
            loss_carry_forward_periods=5,
            legal_reserve_rate=0.05,
            legal_reserve_cap_ratio=0.10,
            dividend_payout_ratio=0.50,
        ),
        discounting=DiscountingConfig(
            discount_rate_total_inv=0.10,
            discount_rate_equity=0.10,
            economic_discount_rate=0.08,
        ),
    )

    res = run_financial_engine(project)
    assert res.balance_verified is True

    expected_cf = [-1000.0, 200.0, 560.0, 640.0]
    expected_npv = npv(0.10, expected_cf, start_period=1)
    expected_irr = irr(expected_cf).value
    expected_mirr = mirr(expected_cf, 0.10, 0.10).value

    assert res.kpis.npv_total_investment == pytest.approx(expected_npv, rel=1e-9)
    assert res.kpis.irr_total_investment.value == pytest.approx(expected_irr, rel=1e-8)
    assert res.kpis.mirr_total_investment.value == pytest.approx(expected_mirr, rel=1e-9)
    # All-equity project: unlevered NPV == levered equity NPV
    assert res.kpis.npv_equity == pytest.approx(expected_npv, rel=1e-9)

    # Verify tax carry-forward & legal reserve in Income Statement
    pnl_tax = next(r.values for r in res.schedules["income_statement"].rows if r.key == "tax")
    assert pnl_tax == pytest.approx([0.0, 0.0, 40.0, 60.0])

    # Verify Economic Analysis (shadow factors: CapEx*0.9, Rev*1.1, OpEx*1.0, no tax)
    # Econ CF: [-900, 550-300=250, 1100-400=700, 1100-400 + 100*0.9=790]
    expected_econ_cf = [-900.0, 250.0, 700.0, 790.0]
    assert res.kpis.economic_npv == pytest.approx(
        npv(0.08, expected_econ_cf, start_period=1), rel=1e-9
    )

    # Sensitivity: 1D sweep, Brent switching value, 2D grid, scenarios
    sweep = run_1d_sweep(project, "price", (-0.2, 0.0, 0.2))
    assert (
        sweep[0].npv_total_investment
        < sweep[1].npv_total_investment
        < sweep[2].npv_total_investment
    )
    vol_sweep = run_1d_sweep(project, "volume", (-0.1, 0.1))
    assert vol_sweep[0].npv_total_investment < vol_sweep[1].npv_total_investment
    opex_sweep = run_1d_sweep(project, "opex", (-0.1, 0.1))
    assert opex_sweep[0].npv_total_investment > opex_sweep[1].npv_total_investment
    disc_sweep = run_1d_sweep(project, "discount_rate", (-0.02, 0.02))
    assert disc_sweep[0].npv_total_investment > disc_sweep[1].npv_total_investment
    node_sweep = run_1d_sweep(project, "node:sales", (-0.1, 0.1))
    assert node_sweep[0].npv_total_investment < node_sweep[1].npv_total_investment
    with pytest.raises(ValueError, match="Unsupported"):
        run_1d_sweep(project, "unknown_var", (0.0,))

    sw = find_switching_value(project, "price", target_npv=0.0, lower=-0.8, upper=0.5)
    assert sw.converged is True and sw.delta is not None
    # Verify NPV at switching value is ~0
    sw_check = run_financial_engine(
        project,
        scenario=ScenarioConfig(
            id="sw",
            name=BilingualText(en="SW", fa="نقطه"),
            price_multiplier=1.0 + sw.delta,
        ),
        include_economic=False,
    )
    assert sw_check.kpis.npv_total_investment == pytest.approx(0.0, abs=1e-3)

    grid = run_2d_grid(project, "price", (-0.1, 0.1), "capex", (-0.1, 0.1))
    assert len(grid) == 2 and len(grid[0]) == 2
    # Lower capex + higher price -> highest NPV
    assert grid[0][1].npv_total_investment > grid[1][0].npv_total_investment

    scen_results = run_scenarios(project)
    assert set(scen_results.keys()) == {"base", "optimistic", "pessimistic"}
    assert (
        scen_results["optimistic"].kpis.npv_total_investment
        > scen_results["base"].kpis.npv_total_investment
        > scen_results["pessimistic"].kpis.npv_total_investment
    )


def test_depreciation_methods_and_current_escalation() -> None:
    """Verify DB, DDB->SL, SYD, custom depreciation, FX, escalation, and tax brackets."""
    project = Project(
        horizon=Horizon(construction_periods=1, production_periods=4),
        currency=CurrencyConfig(
            reference_currency="USD",
            price_basis="current",
            default_escalation_rate=0.10,
            secondary_currencies=[SecondaryCurrency(code="EUR", rate_to_reference=1.2)],
        ),
        capex=[
            CapExItem(
                id="db_asset",
                label=BilingualText(en="DB", fa="نزولی"),
                driver=DirectDriver(values={1: 1000.0}),
                depreciation_method="declining_balance",
                useful_life=4,
                declining_balance_rate=0.25,
                salvage_value_pct=0.10,
            ),
            CapExItem(
                id="ddb_asset",
                label=BilingualText(en="DDB", fa="مضاعف"),
                driver=DirectDriver(values={1: 1000.0}),
                depreciation_method="ddb_to_sl",
                useful_life=4,
                salvage_value_pct=0.0,
            ),
            CapExItem(
                id="syd_asset",
                label=BilingualText(en="SYD", fa="مجموع سنوات"),
                driver=DirectDriver(values={1: 1000.0}),
                depreciation_method="sum_of_years_digits",
                useful_life=4,
                salvage_value_pct=0.0,
            ),
            CapExItem(
                id="custom_asset",
                label=BilingualText(en="Custom", fa="سفارشی"),
                currency="EUR",
                driver=DirectDriver(values={1: 100.0}),
                depreciation_method="custom",
                useful_life=4,
                custom_depreciation_rates=[0.4, 0.3, 0.2, 0.1],
            ),
        ],
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Sales", fa="فروش"),
                driver=DirectDriver(values={2: 2000.0, 3: 2000.0, 4: 2000.0, 5: 2000.0}),
            )
        ],
        tax=TaxConfig(
            tax_holiday_periods=1,
            investment_tax_credit_rate=0.05,
            brackets=[
                TaxBracket(upper_bound=500.0, rate=0.10),
                TaxBracket(upper_bound=None, rate=0.25),
            ],
        ),
    )

    esc = compute_escalation_factors(project.currency, 5)
    assert esc == pytest.approx([1.1**1, 1.1**2, 1.1**3, 1.1**4, 1.1**5])

    # Verify individual depreciation math (base escalated by 1.1 in period 1 = 1100)
    dep = compute_depreciation_and_capex(
        project,
        {
            "db_asset": [1000.0, 0, 0, 0, 0],
            "ddb_asset": [1000.0, 0, 0, 0, 0],
            "syd_asset": [1000.0, 0, 0, 0, 0],
            "custom_asset": [1000.0, 0, 0, 0, 0],
        },
        [1.0] * 5,
    )
    # SYD over 4 years on 1000: 400, 300, 200, 100
    assert dep.depreciation_by_item["syd_asset"] == pytest.approx([0.0, 400.0, 300.0, 200.0, 100.0])
    # DDB->SL over 4 years on 1000: 500, 250, 125, 125
    assert dep.depreciation_by_item["ddb_asset"] == pytest.approx([0.0, 500.0, 250.0, 125.0, 125.0])
    # Custom [0.4, 0.3, 0.2, 0.1] on 1000: 400, 300, 200, 100
    assert dep.depreciation_by_item["custom_asset"] == pytest.approx(
        [0.0, 400.0, 300.0, 200.0, 100.0]
    )
    # DB 25% on 1000 with salvage 100: 250, 187.5, 140.625, 105.46875
    assert dep.depreciation_by_item["db_asset"] == pytest.approx(
        [0.0, 250.0, 187.5, 140.625, 105.46875]
    )

    res = run_financial_engine(project)
    assert res.balance_verified is True
    pnl_tax = next(r.values for r in res.schedules["income_statement"].rows if r.key == "tax")
    # P1 (idx=1) is inside 1-year tax holiday -> tax=0
    assert pnl_tax[1] == 0.0
    assert pnl_tax[2] > 0.0


def test_aggregate_percentage_drivers_and_disabled_items() -> None:
    """Verify `capex.total`, `revenue.total`, `opex.total` refs and disabled items."""
    from core.domain import PercentageDriver
    from core.engine import resolve_all_drivers

    project = Project(
        horizon=Horizon(construction_periods=1, production_periods=2),
        capex=[
            CapExItem(
                id="c1",
                label=BilingualText(en="Base CapEx", fa="پایه"),
                driver=DirectDriver(values={1: 100.0}),
            ),
            CapExItem(
                id="c_disabled",
                label=BilingualText(en="Disabled", fa="غیرفعال"),
                enabled=False,
                driver=DirectDriver(values={1: 500.0}),
            ),
        ],
        revenues=[
            RevenueItem(
                id="r1",
                label=BilingualText(en="Sales", fa="فروش"),
                driver=DirectDriver(values={2: 200.0, 3: 200.0}),
            )
        ],
        opex=[
            OpExItem(
                id="o_base",
                label=BilingualText(en="Op Base", fa="هزینه پایه"),
                driver=DirectDriver(values={2: 50.0, 3: 50.0}),
            ),
            OpExItem(
                id="o_cap_pct",
                label=BilingualText(en="Cap Pct", fa="درصد سرمایه"),
                driver=PercentageDriver(base_ref="capex.total", ratio=0.1),
            ),
            OpExItem(
                id="o_rev_pct",
                label=BilingualText(en="Rev Pct", fa="درصد فروش"),
                driver=PercentageDriver(base_ref="revenue.total", ratio=0.05),
            ),
            OpExItem(
                id="o_opex_pct",
                label=BilingualText(en="Unknown Ref", fa="مرجع نامشخص"),
                driver=PercentageDriver(base_ref="nonexistent", ratio=0.5),
            ),
        ],
    )
    resolved = resolve_all_drivers(project)
    assert resolved.capex["c_disabled"] == [0.0, 0.0, 0.0]
    assert resolved.opex["o_cap_pct"] == pytest.approx([10.0, 0.0, 0.0])
    assert resolved.opex["o_rev_pct"] == pytest.approx([0.0, 10.0, 10.0])
    assert resolved.opex["o_opex_pct"] == [0.0, 0.0, 0.0]
