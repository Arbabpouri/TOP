"""Balance sheet equilibrium proof across all 8 templates and boundary edge cases."""

from __future__ import annotations

import time

import pytest

from core.domain import (
    BilingualText,
    CapExItem,
    CurrencyConfig,
    DirectDriver,
    EquityContribution,
    FinancingConfig,
    Horizon,
    OpExItem,
    Project,
    RevenueItem,
)
from core.engine import (
    AccountingImbalanceError,
    build_period_labels,
    build_statements_and_verify_balance,
    compute_debt_and_equity,
    compute_depreciation_and_capex,
    compute_operations,
    compute_working_capital,
    resolve_all_drivers,
    run_financial_engine,
    solve_cash_and_overdraft,
)
from core.templates import BUILTIN_TEMPLATE_IDS, TemplateRegistry

EXPECTED_SCHEDULE_KEYS = {
    "total_investment",
    "operating_costs",
    "sales",
    "working_capital",
    "financing",
    "income_statement",
    "cash_flow_planning",
    "dcf_total_investment",
    "dcf_equity",
    "balance_sheet",
    "ratios_break_even",
    "economic_analysis",
}


@pytest.mark.parametrize("template_id", BUILTIN_TEMPLATE_IDS)
def test_all_templates_balance_in_every_period(template_id: str) -> None:
    project = TemplateRegistry().instantiate_project(template_id)
    results = run_financial_engine(project)

    assert results.balance_verified is True
    assert results.max_balance_variance < 1e-4
    assert EXPECTED_SCHEDULE_KEYS.issubset(results.schedules.keys())


def test_edge_cases_single_period_40_year_and_negative_cashflows() -> None:
    # 1) Single construction + single production period, zero grace, zero WC
    single = Project(
        horizon=Horizon(construction_periods=1, production_periods=1),
        capex=[
            CapExItem(
                id="asset",
                label=BilingualText(en="Asset", fa="دارایی"),
                driver=DirectDriver(values={1: 100.0}),
                useful_life=1,
            )
        ],
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Rev", fa="فروش"),
                driver=DirectDriver(values={2: 150.0}),
            )
        ],
        financing=FinancingConfig(equity=EquityContribution(contributions_by_period={1: 100.0})),
    )
    res_single = run_financial_engine(single)
    assert res_single.balance_verified is True
    assert res_single.max_balance_variance < 1e-9

    # 2) All-negative operating cash flows (revenue < opex)
    negative_cf = Project(
        horizon=Horizon(construction_periods=1, production_periods=3),
        capex=[
            CapExItem(
                id="asset",
                label=BilingualText(en="Asset", fa="دارایی"),
                driver=DirectDriver(values={1: 200.0}),
                useful_life=3,
            )
        ],
        opex=[
            OpExItem(
                id="op",
                label=BilingualText(en="OpEx", fa="هزینه"),
                driver=DirectDriver(values={2: 120.0, 3: 120.0, 4: 120.0}),
            )
        ],
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Rev", fa="فروش"),
                driver=DirectDriver(values={2: 40.0, 3: 40.0, 4: 40.0}),
            )
        ],
        financing=FinancingConfig(equity=EquityContribution(contributions_by_period={1: 200.0})),
    )
    res_neg = run_financial_engine(negative_cf)
    assert res_neg.balance_verified is True
    assert res_neg.kpis.irr_total_investment.converged is False

    # 3) 40-year production horizon performance (< 50 ms per Rule 01)
    long_horizon = Project(
        horizon=Horizon(construction_periods=2, production_periods=40),
        currency=CurrencyConfig(price_basis="current", default_escalation_rate=0.03),
        capex=[
            CapExItem(
                id="mach",
                label=BilingualText(en="Machinery", fa="ماشین‌آلات"),
                driver=DirectDriver(values={1: 5000.0, 2: 5000.0}),
                useful_life=10,
                replacement_cycle=10,
            )
        ],
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Sales", fa="فروش"),
                driver=DirectDriver(values={p: 3000.0 for p in range(3, 43)}),
            )
        ],
        opex=[
            OpExItem(
                id="op",
                label=BilingualText(en="OpEx", fa="هزینه"),
                driver=DirectDriver(values={p: 1200.0 for p in range(3, 43)}),
                variable_share=0.6,
            )
        ],
        financing=FinancingConfig(
            equity=EquityContribution(contributions_by_period={1: 5000.0, 2: 5000.0})
        ),
    )
    t0 = time.perf_counter()
    res_long = run_financial_engine(long_horizon)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert res_long.balance_verified is True
    assert res_long.max_balance_variance < 1e-8
    assert elapsed_ms < 50.0, f"40-year engine took {elapsed_ms:.2f} ms (limit: 50 ms)"


def test_accounting_imbalance_error_raises_when_perturbed() -> None:
    project = TemplateRegistry().instantiate_project("blank_custom")
    labels = build_period_labels(project)
    resolved = resolve_all_drivers(project)
    dep = compute_depreciation_and_capex(project, resolved.capex, resolved.escalation_factors)
    ops = compute_operations(project, resolved)
    wc = compute_working_capital(project, ops, dep.total_depreciation)
    debt = compute_debt_and_equity(project)
    cash = solve_cash_and_overdraft(project, dep=dep, ops=ops, wc=wc, debt=debt)

    # Perturb ending_cash in period 1 by +1.0 to verify guard catches imbalance
    cash.ending_cash[0] += 1.0
    with pytest.raises(AccountingImbalanceError) as exc_info:
        build_statements_and_verify_balance(
            project, labels, dep=dep, ops=ops, wc=wc, debt=debt, cash=cash
        )
    assert exc_info.value.period == 1
    assert exc_info.value.variance == pytest.approx(1.0)
