"""Unit tests for Phase 6 SVG charts, sensitivity sweeps, switching values, and scenarios."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from core.engine import (
    find_switching_value,
    run_1d_sweep,
    run_2d_grid,
    run_financial_engine,
    run_scenarios,
)
from core.engine.sensitivity import _scenario_for_delta
from core.export import (
    BreakdownEntry,
    SpiderSeries,
    render_breakeven_svg,
    render_cashflow_payback_svg,
    render_cost_breakdown_svg,
    render_spider_svg,
)
from core.templates import TemplateRegistry
from ui.state import AppState
from ui.views.charts_view import (
    SPIDER_DELTAS,
    extract_breakeven_metrics,
    extract_cost_breakdown,
    extract_payback_series,
)


def test_svg_generators_are_deterministic_xml_valid_and_support_persian() -> None:
    spider_series = [
        SpiderSeries(
            key="price",
            label="قیمت فروش",
            deltas=SPIDER_DELTAS,
            values=[-200.0, -100.0, 0.0, 100.0, 200.0, 300.0, 400.0],
        ),
        SpiderSeries(
            key="capex",
            label="سرمایه‌گذاری",
            deltas=SPIDER_DELTAS,
            values=[250.0, 180.0, 130.0, 100.0, 60.0, 10.0, -40.0],
        ),
    ]
    svg_a = render_spider_svg(
        spider_series,
        title="نمودار عنکبوتی",
        x_label="تغییر ٪",
        y_label="NPV",
        persian_digits=True,
        rtl=True,
    )
    svg_b = render_spider_svg(
        spider_series,
        title="نمودار عنکبوتی",
        x_label="تغییر ٪",
        y_label="NPV",
        persian_digits=True,
        rtl=True,
    )
    assert svg_a == svg_b
    assert "Vazirmatn" in svg_a
    assert "قیمت فروش" in svg_a
    assert "۱۰۰" in svg_a  # noqa: RUF001
    root_s = ET.fromstring(svg_a)
    assert root_s.tag.endswith("svg")

    bep_svg = render_breakeven_svg(
        150.0,
        400.0,
        700.0,
        0.5,
        title="Break-Even",
        x_label="Utilization",
        y_label="USD",
        persian_digits=False,
    )
    assert bep_svg == render_breakeven_svg(
        150.0,
        400.0,
        700.0,
        0.5,
        title="Break-Even",
        x_label="Utilization",
        y_label="USD",
        persian_digits=False,
    )
    assert ET.fromstring(bep_svg).tag.endswith("svg")

    pb_svg = render_cashflow_payback_svg(
        ["C1", "P1", "P2", "P3"],
        [-500.0, 200.0, 250.0, 300.0],
        [-500.0, -300.0, -50.0, 250.0],
        [-450.0, -290.0, -110.0, 90.0],
        title="Payback",
        y_label="USD",
    )
    assert ET.fromstring(pb_svg).tag.endswith("svg")

    bd_svg = render_cost_breakdown_svg(
        [BreakdownEntry("Machinery", 1000.0), BreakdownEntry("Civil", 400.0)],
        [BreakdownEntry("Materials", 500.0), BreakdownEntry("Labor", 200.0)],
        title="Breakdown",
        capex_title="CapEx",
        opex_title="OpEx",
    )
    assert ET.fromstring(bd_svg).tag.endswith("svg")

    # Empty / degenerate inputs do not crash or produce NaN
    empty_bd = render_cost_breakdown_svg([], [], title="Empty", capex_title="C", opex_title="O")
    assert "NaN" not in empty_bd
    assert ET.fromstring(empty_bd).tag.endswith("svg")


def test_sensitivity_sweeps_brent_switching_and_2d_grid() -> None:
    proj = TemplateRegistry().instantiate_project("industrial")
    base = run_financial_engine(proj, include_economic=False)

    price_pts = run_1d_sweep(proj, "price", (-0.3, 0.0, 0.3))
    assert len(price_pts) == 3
    assert price_pts[0].npv_total_investment < price_pts[1].npv_total_investment
    assert price_pts[1].npv_total_investment == pytest.approx(base.kpis.npv_total_investment)
    assert price_pts[2].npv_total_investment > price_pts[1].npv_total_investment

    capex_id = proj.capex[0].id
    node_pts = run_1d_sweep(proj, f"node:{capex_id}", (-0.3, 0.3))
    assert node_pts[0].npv_total_investment > node_pts[1].npv_total_investment

    sw_price = find_switching_value(proj, "price")
    assert sw_price.converged is True
    assert sw_price.delta is not None
    check_res = run_financial_engine(
        proj,
        scenario=_scenario_for_delta("price", sw_price.delta),
        include_economic=False,
    )
    assert abs(check_res.kpis.npv_total_investment) < 10.0
    assert check_res.kpis.irr_total_investment.value == pytest.approx(
        proj.discounting.discount_rate_total_inv, abs=1e-4
    )

    sw_disc = find_switching_value(proj, "discount_rate")
    assert sw_disc.converged is True
    assert sw_disc.delta is not None
    assert -0.5 <= sw_disc.delta <= 1.0

    # Relative discount-rate sweep keeps Spider axis comparable across all variables
    rel_disc = run_1d_sweep(proj, "discount_rate", (-0.3, 0.0, 0.3), relative_discount_rate=True)
    assert rel_disc[0].npv_total_investment > rel_disc[1].npv_total_investment
    assert rel_disc[1].npv_total_investment == pytest.approx(base.kpis.npv_total_investment)
    assert rel_disc[2].npv_total_investment < rel_disc[1].npv_total_investment
    # Base discount rate is 12%, so -30% relative = 8.4% (not -18%)
    assert rel_disc[0].npv_total_investment < 10.0 * base.kpis.npv_total_investment
    sw_disc_rel = find_switching_value(proj, "discount_rate", relative_discount_rate=True)
    assert sw_disc_rel.converged is True
    assert sw_disc_rel.delta is not None
    assert proj.discounting.discount_rate_total_inv * (1.0 + sw_disc_rel.delta) == pytest.approx(
        base.kpis.irr_total_investment.value, abs=1e-4
    )

    grid = run_2d_grid(proj, "price", (-0.1, 0.0, 0.1), "capex", (-0.1, 0.0, 0.1))
    assert len(grid) == 3
    assert len(grid[0]) == 3
    assert grid[1][1].npv_total_investment == pytest.approx(base.kpis.npv_total_investment)


def test_charts_extraction_and_scenario_presets() -> None:
    state = AppState()
    base_res = run_financial_engine(state.project, include_economic=True)

    bep = extract_breakeven_metrics(state.project, base_res)
    assert bep.revenue_full > bep.fixed_cost
    assert bep.bep_utilization is not None and 0.0 < bep.bep_utilization < 1.0

    payback = extract_payback_series(
        state.project, base_res, calendar="jalali", persian_digits=True
    )
    assert len(payback.annual_cf) == state.project.horizon.total_periods
    assert len(payback.cum_undiscounted) == state.project.horizon.total_periods
    assert len(payback.cum_discounted) == state.project.horizon.total_periods
    assert payback.cum_undiscounted[-1] == pytest.approx(sum(payback.annual_cf))
    assert payback.cum_discounted[-1] == pytest.approx(base_res.kpis.npv_total_investment)
    assert "۱۴۰" in payback.period_labels[0]

    capex_entries, opex_entries = extract_cost_breakdown(state.project, language="en")
    assert capex_entries and capex_entries[0].value > 0
    assert opex_entries and opex_entries[0].value > 0

    # Add COMFAR presets (duplicate rejected cleanly)
    assert state.add_standard_scenario("base") is True
    assert state.add_standard_scenario("base") is False
    assert state.add_standard_scenario("optimistic") is True
    assert state.add_standard_scenario("pessimistic") is True
    assert state.add_standard_scenario("high_inflation") is True

    results_map = run_scenarios(state.project)
    assert set(results_map.keys()) == {"base", "optimistic", "pessimistic", "high_inflation"}
    assert (
        results_map["optimistic"].kpis.npv_total_investment
        > results_map["base"].kpis.npv_total_investment
        > results_map["pessimistic"].kpis.npv_total_investment
    )

    state.remove_scenario("high_inflation")
    assert all(s.id != "high_inflation" for s in state.project.scenarios)
