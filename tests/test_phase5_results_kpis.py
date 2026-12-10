"""Unit tests for Phase 5 ResultsView helpers, KPIRibbon view-model, and Calculate state."""

from __future__ import annotations

import pytest

from core.domain import SolverOutcome
from core.engine import AccountingImbalanceError
from core.templates import TemplateRegistry
from i18n.manager import I18nManager
from ui.components.kpi_ribbon import (
    build_kpi_card_specs,
    format_percent_outcome,
    format_ratio_x,
    format_scaled_money,
    format_years,
    scale_divisor,
)
from ui.state import AppState
from ui.views.results_view import (
    ORDERED_SCHEDULE_IDS,
    build_schedule_headers,
    format_schedule_cell,
    schedule_to_tsv,
)


def test_kpi_formatting_helpers_and_unit_scale() -> None:
    assert scale_divisor("ones") == 1.0
    assert scale_divisor("thousands") == 1_000.0
    assert scale_divisor("millions") == 1_000_000.0
    assert scale_divisor("billions") == 1_000_000_000.0

    assert (
        format_scaled_money(
            2_500_000.0, unit_scale="millions", currency="USD", persian_digits=False
        )
        == "2.50 USD"
    )
    assert (
        format_scaled_money(-1_500.0, unit_scale="thousands", currency="EUR", persian_digits=False)
        == "(1.50) EUR"
    )
    assert (
        format_scaled_money(1250.0, unit_scale="ones", currency="IRR", persian_digits=True)
        == "۱,۲۵۰ IRR"  # noqa: RUF001
    )

    val, tone = format_percent_outcome(
        SolverOutcome(value=0.1845, converged=True),
        persian_digits=False,
        na_label="N/A",
        not_converged_label="No root",
    )
    assert val == "18.45%"
    assert tone == "positive"

    bad_val, bad_tone = format_percent_outcome(
        SolverOutcome(value=None, converged=False),
        persian_digits=False,
        na_label="N/A",
        not_converged_label="No root",
    )
    assert bad_val == "No root"
    assert bad_tone == "warning"

    i18n = I18nManager("en")
    assert format_years(4.25, i18n=i18n, persian_digits=False) == "4.2 yrs"
    assert format_years(None, i18n=i18n, persian_digits=False) == "N/A"
    assert format_ratio_x(1.847, persian_digits=False, na_label="N/A") == "1.85x"


def test_build_kpi_card_specs_financial_and_economic() -> None:
    state = AppState()
    state.mutate_project(lambda p: p.model_copy(update={"unit_scale": "thousands"}), label="scale")
    res = state.run_calculation(switch_to_results=False)
    assert res is not None

    fin_cards = build_kpi_card_specs(
        res,
        project=state.project,
        basis="financial",
        i18n=state.i18n,
        persian_digits=False,
    )
    assert [c.key for c in fin_cards] == [
        "npv",
        "irr",
        "equity_or_alt",
        "payback",
        "bep",
        "dscr",
        "balance",
    ]
    assert fin_cards[-1].tone == "positive"
    assert "Thousands" in fin_cards[0].label

    econ_cards = build_kpi_card_specs(
        res,
        project=state.project,
        basis="economic",
        i18n=state.i18n,
        persian_digits=False,
    )
    assert econ_cards[0].label.startswith("Economic NPV")
    assert econ_cards[1].label.startswith("Economic IRR")


def test_schedule_formatting_headers_and_tsv_export() -> None:
    state = AppState()
    state.mutate_project(
        lambda p: p.model_copy(update={"unit_scale": "millions"}), label="millions"
    )
    res = state.run_calculation(switch_to_results=False)
    assert res is not None

    # All 11 financial schedules + economic analysis present
    assert set(ORDERED_SCHEDULE_IDS).issubset(set(res.schedules.keys()))

    ratios = res.schedules["ratios_break_even"]
    assert (
        format_schedule_cell("bep_utilization", 0.452, unit_scale="millions", persian_digits=False)
        == "45.2%"
    )
    assert (
        format_schedule_cell("dscr", 1.75, unit_scale="millions", persian_digits=False) == "1.75x"
    )
    assert (
        format_schedule_cell(
            "bep_revenue", 2_500_000.0, unit_scale="millions", persian_digits=False
        )
        == "2.50"
    )

    headers_greg = build_schedule_headers(
        state.project, ratios, calendar="gregorian", persian_digits=False
    )
    assert headers_greg[0].startswith("C1\n")

    headers_jalali = build_schedule_headers(
        state.project, ratios, calendar="jalali", persian_digits=True
    )
    assert "۱۴۰" in headers_jalali[0]

    dcf_sched = res.schedules["dcf_total_investment"]
    tsv = schedule_to_tsv(
        dcf_sched,
        project=state.project,
        language="en",
        calendar="gregorian",
        persian_digits=False,
        total_header="Total",
    )
    lines = tsv.splitlines()
    assert lines[0].startswith("Line Item\tC1 ")
    assert lines[0].endswith("\tTotal")
    assert len(lines) == 1 + len(dcf_sched.rows)

    # Verify TSV matches exact underlying engine numbers divided by scale
    net_row = next(r for r in dcf_sched.rows if r.key == "net_cash_flow")
    matching_line = next(line for line in lines if line.startswith(net_row.label.en))
    first_val = matching_line.split("\t")[1]
    assert first_val == format_schedule_cell(
        "net_cash_flow",
        net_row.values[0],
        unit_scale="millions",
        persian_digits=False,
    )


def test_app_state_calculate_stale_toggle_and_error_handling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = AppState()
    assert state.calc_state == "idle"
    assert state.calc_results is None

    # Mode switcher "calculate" executes engine and lands on "results"
    state.set_mode("calculate")
    assert state.mode == "results"
    assert state.calc_state == "up_to_date"
    assert state.calc_results is not None
    assert state.calc_results.balance_verified is True

    # Mutating project marks calculation stale while keeping cached results visible
    state.mutate_project(
        lambda p: p.model_copy(
            update={
                "discounting": p.discounting.model_copy(update={"discount_rate_total_inv": 0.14})
            }
        ),
        label="edit rate",
    )
    assert state.calc_state == "stale"
    assert state.calc_results is not None

    # Switching Price Basis immediately recomputes
    state.set_results_price_basis("current")
    assert state.calc_state == "up_to_date"
    assert state.calc_results is not None
    assert state.calc_results.price_basis == "current"

    # Switching Analysis Basis to economic selects economic_analysis tab
    state.set_results_analysis_basis("economic")
    assert state.selected_schedule_id == "economic_analysis"
    state.set_results_analysis_basis("financial")
    assert state.selected_schedule_id == "dcf_total_investment"

    # Loading another project resets calculation state
    other = TemplateRegistry().instantiate_project("agriculture")
    state.load_project(other, mark_clean=True)
    assert state.calc_state == "idle"
    assert state.calc_results is None

    # Simulate AccountingImbalanceError
    def _boom(*_args: object, **_kwargs: object) -> object:
        raise AccountingImbalanceError(period=3, variance=0.42)

    monkeypatch.setattr("ui.state.app_state.run_financial_engine", _boom)
    assert state.run_calculation(switch_to_results=True) is None
    assert state.calc_state == "error"
    assert state.calc_error_period == 3
    assert state.calc_error_variance == pytest.approx(0.42)
