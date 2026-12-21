"""Charts, Sensitivity, Heatmap, Financial Curves & Scenario Comparison workspace."""

from __future__ import annotations

import asyncio
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import flet as ft
import flet.canvas as fc

from core.domain import (
    BilingualText,
    CalculationResults,
    Project,
    ScenarioConfig,
    UnitScale,
)
from core.engine import (
    SwitchingValueResult,
    compute_depreciation_and_capex,
    compute_operations,
    find_switching_value,
    resolve_all_drivers,
    run_1d_sweep,
    run_2d_grid,
    run_financial_engine,
    run_scenarios,
)
from core.engine.sensitivity import SweepPoint
from core.export import (
    BreakdownEntry,
    SpiderSeries,
    SVGTheme,
    render_breakeven_svg,
    render_cashflow_payback_svg,
    render_cost_breakdown_svg,
    render_spider_svg,
)
from i18n.manager import (
    format_number,
    format_period_year,
    parse_localized_number,
    to_persian_digits,
)
from ui.components.kpi_ribbon import scale_divisor
from ui.state.app_state import AppState, ChartMetric, ChartsTab
from ui.state.undo import slugify_node_id
from ui.theme import FONT_FAMILY_NAME, ThemeTokens

SPIDER_DELTAS: tuple[float, ...] = (-0.30, -0.20, -0.10, 0.0, 0.10, 0.20, 0.30)
HEATMAP_DELTAS: tuple[float, ...] = (-0.20, -0.10, 0.0, 0.10, 0.20)
CORE_VARIABLES: tuple[str, ...] = ("price", "volume", "capex", "opex", "discount_rate", "fx")


@dataclass(frozen=True, slots=True)
class BreakevenMetrics:
    """Steady-state break-even cost/revenue curves across capacity 0%..120%."""

    fixed_cost: float
    variable_cost_full: float
    revenue_full: float
    bep_utilization: float | None


@dataclass(frozen=True, slots=True)
class PaybackSeriesData:
    """Per-period cash flow and cumulative undiscounted/discounted series."""

    period_labels: list[str]
    annual_cf: list[float]
    cum_undiscounted: list[float]
    cum_discounted: list[float]
    static_payback: float | None
    dynamic_payback: float | None


def extract_breakeven_metrics(
    project: Project, base_results: CalculationResults
) -> BreakevenMetrics:
    """Derive representative steady-state fixed/variable cost & revenue for break-even chart."""
    resolved = resolve_all_drivers(project)
    dep = compute_depreciation_and_capex(project, resolved.capex, resolved.escalation_factors)
    ops = compute_operations(project, resolved)

    n_c = project.horizon.construction_periods
    total_p = project.horizon.total_periods
    if total_p <= n_c:
        return BreakevenMetrics(0.0, 0.0, 0.0, None)

    prod_slice = range(n_c, total_p)
    fixed_samples: list[float] = []
    var_full_samples: list[float] = []
    rev_full_samples: list[float] = []

    for idx in prod_slice:
        u_t = project.horizon.capacity_utilization[idx - n_c]
        if u_t <= 1e-9:
            continue
        fixed_samples.append(ops.fixed_opex[idx] + dep.total_depreciation[idx])
        var_full_samples.append(ops.variable_opex[idx] / u_t)
        rev_full_samples.append(ops.total_revenue[idx] / u_t)

    if not fixed_samples:
        return BreakevenMetrics(0.0, 0.0, 0.0, None)

    fixed_avg = sum(fixed_samples) / len(fixed_samples)
    var_full_avg = sum(var_full_samples) / len(var_full_samples)
    rev_full_avg = sum(rev_full_samples) / len(rev_full_samples)
    bep_u = base_results.kpis.break_even_utilization_avg
    if bep_u is None and (rev_full_avg - var_full_avg) > 1e-9:
        bep_u = fixed_avg / (rev_full_avg - var_full_avg)

    return BreakevenMetrics(
        fixed_cost=fixed_avg,
        variable_cost_full=var_full_avg,
        revenue_full=rev_full_avg,
        bep_utilization=bep_u,
    )


def extract_payback_series(
    project: Project,
    base_results: CalculationResults,
    *,
    calendar: str,
    persian_digits: bool,
) -> PaybackSeriesData:
    """Extract period net cash flow, cumulative cash flow, and discounted cumulative curve."""
    dcf_sched = base_results.schedules["dcf_total_investment"]
    row_map = {row.key: row.values for row in dcf_sched.rows}
    annual_cf = list(row_map.get("net_cash_flow", []))
    cum_undisc: list[float] = []
    acc = 0.0
    for cf_val in annual_cf:
        acc += cf_val
        cum_undisc.append(acc)
    cum_disc = list(row_map.get("cum_discounted_cf", []))

    labels: list[str] = []
    for idx, code in enumerate(dcf_sched.period_headers):
        disp_code = to_persian_digits(code) if persian_digits else code
        if idx < project.horizon.total_periods:
            yr = format_period_year(
                project.horizon.start_year + idx,
                calendar="jalali" if calendar == "jalali" else "gregorian",
                persian_digits=persian_digits,
            )
            labels.append(f"{disp_code} ({yr})")
        else:
            labels.append(disp_code)

    return PaybackSeriesData(
        period_labels=labels,
        annual_cf=annual_cf,
        cum_undiscounted=cum_undisc,
        cum_discounted=cum_disc,
        static_payback=base_results.kpis.static_payback_periods,
        dynamic_payback=base_results.kpis.dynamic_payback_periods,
    )


def extract_cost_breakdown(
    project: Project,
    *,
    language: str,
) -> tuple[list[BreakdownEntry], list[BreakdownEntry]]:
    """Compute itemized CapEx total and average annual OpEx entries."""
    resolved = resolve_all_drivers(project)
    lang = "fa" if language == "fa" else "en"
    n_c = project.horizon.construction_periods
    n_p = max(1, project.horizon.production_periods)

    capex_entries = [
        BreakdownEntry(
            label=item.label.get(lang),
            value=sum(resolved.capex.get(item.id, [])),
        )
        for item in project.capex
        if item.enabled
    ]
    capex_entries.sort(key=lambda e: e.value, reverse=True)

    opex_entries: list[BreakdownEntry] = []
    for o_item in project.opex:
        if not o_item.enabled:
            continue
        series = resolved.opex.get(o_item.id, [])
        avg_annual = (
            sum(series[n_c:]) / n_p if len(series) > n_c else sum(series) / max(1, len(series))
        )
        opex_entries.append(BreakdownEntry(label=o_item.label.get(lang), value=avg_annual))
    opex_entries.sort(key=lambda e: e.value, reverse=True)
    return capex_entries, opex_entries


def _svg_theme_from_tokens(tokens: ThemeTokens) -> SVGTheme:
    return SVGTheme(
        background=tokens.surface,
        grid=tokens.grid_border,
        axis=tokens.text_secondary,
        text_primary=tokens.text_primary,
        text_secondary=tokens.text_secondary,
        positive=tokens.status_dots.valid,
        negative=tokens.negative,
        warning=tokens.status_dots.warning,
        accent=tokens.action_accent,
        secondary_accent=tokens.chart_secondary,
        palette=tokens.chart_palette,
    )


def _safe_bounds(values: Sequence[float], *, include_zero: bool = True) -> tuple[float, float]:
    finite = [v for v in values if math.isfinite(v)]
    if not finite:
        return (-1.0, 1.0)
    lo = min(finite)
    hi = max(finite)
    if include_zero:
        lo = min(lo, 0.0)
        hi = max(hi, 0.0)
    if math.isclose(lo, hi, abs_tol=1e-9):
        pad = max(1.0, abs(lo) * 0.2)
        return (lo - pad, hi + pad)
    pad = (hi - lo) * 0.08
    return (lo - pad, hi + pad)


def _fmt_axis_val(value: float, *, unit_scale: UnitScale, persian_digits: bool) -> str:
    scaled = value / scale_divisor(unit_scale)
    dec = 0 if abs(scaled) >= 100 or unit_scale == "ones" else 2
    return format_number(
        scaled, decimals=dec, persian_digits=persian_digits, accounting_negative=True
    )


def _fmt_delta_pct(delta: float, *, persian_digits: bool) -> str:
    pct = round(delta * 100.0, 1)
    sign = "+" if pct > 0 else ""
    txt = f"{sign}{pct:g}%"
    return to_persian_digits(txt) if persian_digits else txt


class ChartsView:
    """Charts, Sensitivity Spider, Brent Switching, 2D Heatmap, Curves & Scenarios."""

    def __init__(self, state: AppState, *, page: ft.Page) -> None:
        self._state = state
        self._page = page
        self.control = ft.Container(expand=True, padding=20)

        # Cached computations keyed by revision / variable choice to keep toggles instant
        self._spider_cache_key: tuple[int, str | None] | None = None
        self._spider_sweeps: dict[str, list[SweepPoint]] = {}
        self._switching_cache: dict[str, SwitchingValueResult] = {}

        self._heatmap_cache_key: tuple[int, str, str] | None = None
        self._heatmap_grid: list[list[SweepPoint]] = []

        self._curves_cache_key: int | None = None
        self._base_results: CalculationResults | None = None

        self._scenarios_cache_key: int | None = None
        self._scenario_results: dict[str, CalculationResults] = {}

    async def _deferred_action(self, fn: Callable[[], None]) -> None:
        await asyncio.sleep(0.20)
        fn()

    def _var_label(self, var_key: str) -> str:
        t = self._state.i18n.t
        if var_key.startswith("node:"):
            node_id = var_key.split(":", 1)[1]
            proj = self._state.project
            lang = self._state.language
            for col in (proj.capex, proj.revenues, proj.opex):
                for item in col:
                    if item.id == node_id:
                        return item.label.get(lang)
            return node_id
        return t(f"charts.var.{var_key}")

    def _selectable_variables(self) -> list[tuple[str, str]]:
        items: list[tuple[str, str]] = [(v, self._var_label(v)) for v in CORE_VARIABLES]
        if self._state.chart_extra_node:
            nv = f"node:{self._state.chart_extra_node}"
            items.append((nv, self._var_label(nv)))
        return items

    def _all_node_choices(self) -> list[tuple[str, str]]:
        proj = self._state.project
        lang = self._state.language
        out: list[tuple[str, str]] = []
        for c_item in proj.capex:
            if c_item.enabled:
                out.append((c_item.id, c_item.label.get(lang)))
        for r_item in proj.revenues:
            if r_item.enabled:
                out.append((r_item.id, r_item.label.get(lang)))
        for o_item in proj.opex:
            if o_item.enabled:
                out.append((o_item.id, o_item.label.get(lang)))
        return out

    def _copy_svg(self, svg_text: str) -> None:
        async def _do_copy() -> None:
            await ft.Clipboard().set(svg_text)
            self._state.notify_toast(self._state.i18n.t("charts.copied_svg"))

        self._page.run_task(_do_copy)

    def _ensure_spider_and_switching(self) -> None:
        key = (self._state.project_revision, self._state.chart_extra_node)
        if self._spider_cache_key == key:
            return
        proj = self._state.project
        variables: list[str] = list(CORE_VARIABLES)
        if self._state.chart_extra_node:
            variables.append(f"node:{self._state.chart_extra_node}")

        sweeps: dict[str, list[SweepPoint]] = {}
        switching: dict[str, SwitchingValueResult] = {}
        for var in variables:
            sweeps[var] = run_1d_sweep(proj, var, SPIDER_DELTAS, relative_discount_rate=True)
            switching[var] = find_switching_value(proj, var, relative_discount_rate=True)
        self._spider_sweeps = sweeps
        self._switching_cache = switching
        self._spider_cache_key = key

    def _ensure_heatmap(self) -> None:
        key = (
            self._state.project_revision,
            self._state.heatmap_x_var,
            self._state.heatmap_y_var,
        )
        if self._heatmap_cache_key == key:
            return
        self._heatmap_grid = run_2d_grid(
            self._state.project,
            self._state.heatmap_x_var,
            HEATMAP_DELTAS,
            self._state.heatmap_y_var,
            HEATMAP_DELTAS,
        )
        self._heatmap_cache_key = key

    def _ensure_base_results(self) -> CalculationResults:
        if self._curves_cache_key != self._state.project_revision or self._base_results is None:
            self._base_results = run_financial_engine(self._state.project, include_economic=True)
            self._curves_cache_key = self._state.project_revision
        return self._base_results

    def _ensure_scenarios(self) -> dict[str, CalculationResults]:
        if self._scenarios_cache_key != self._state.project_revision:
            self._scenario_results = run_scenarios(self._state.project)
            self._scenarios_cache_key = self._state.project_revision
        return self._scenario_results

    def _canvas_text(
        self,
        x: float,
        y: float,
        value: str,
        *,
        size: int = 11,
        color: str,
        bold: bool = False,
        alignment: ft.Alignment | None = None,
        text_align: ft.TextAlign = ft.TextAlign.LEFT,
    ) -> fc.Text:
        return fc.Text(
            x=x,
            y=y,
            value=value,
            alignment=alignment or ft.Alignment.CENTER_LEFT,
            text_align=text_align,
            style=ft.TextStyle(
                font_family=FONT_FAMILY_NAME,
                size=size,
                weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL,
                color=color,
            ),
        )

    def _chart_card(
        self, title: str, svg_factory: Callable[[], str], content: ft.Control
    ) -> ft.Container:
        tokens = self._state.tokens
        t = self._state.i18n.t
        return ft.Container(
            padding=16,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        wrap=True,
                        controls=[
                            ft.Text(
                                title,
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=tokens.text_primary,
                            ),
                            ft.OutlinedButton(
                                content=t("charts.copy_svg"),
                                icon=ft.Icons.COPY_ALL,
                                on_click=lambda _e: self._copy_svg(svg_factory()),
                            ),
                        ],
                    ),
                    content,
                ],
            ),
        )

    # ------------------------------------------------------------------
    # Tab 1: Spider Sensitivity Diagram (-30%..+30%) + Brent Switching Table
    # ------------------------------------------------------------------

    def _build_spider_canvas(self, metric: ChartMetric) -> ft.Control:
        tokens = self._state.tokens
        persian = self._state.persian_digits
        proj = self._state.project
        w, h = 840, 350
        pad_l, pad_r, pad_t, pad_b = 84, 240, 26, 42
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        series_vals: list[tuple[str, str, list[float | None]]] = []
        all_finite: list[float] = []
        for var, pts in self._spider_sweeps.items():
            vals: list[float | None] = []
            for p in pts:
                v = p.npv_total_investment if metric == "npv" else p.irr_total_investment
                vals.append(v)
                if v is not None and math.isfinite(v):
                    all_finite.append(v)
            series_vals.append((var, self._var_label(var), vals))

        y_min, y_max = _safe_bounds(all_finite, include_zero=True)
        d_min, d_max = SPIDER_DELTAS[0], SPIDER_DELTAS[-1]

        def _sx(d: float) -> float:
            return pad_l + ((d - d_min) / (d_max - d_min)) * plot_w

        def _sy(v: float) -> float:
            return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

        shapes: list[fc.Shape] = [
            fc.Rect(
                x=0,
                y=0,
                width=w,
                height=h,
                border_radius=6,
                paint=ft.Paint(color=tokens.surface, style=ft.PaintingStyle.FILL),
            )
        ]

        grid_paint = ft.Paint(
            color=tokens.grid_border,
            stroke_width=1,
            style=ft.PaintingStyle.STROKE,
            stroke_dash_pattern=[4, 4],
        )
        axis_paint = ft.Paint(
            color=tokens.text_secondary,
            stroke_width=1.4,
            style=ft.PaintingStyle.STROKE,
        )

        # Horizontal gridlines & Y ticks
        for step in range(5):
            v = y_min + (step / 4.0) * (y_max - y_min)
            y_px = _sy(v)
            shapes.append(fc.Line(pad_l, y_px, pad_l + plot_w, y_px, paint=grid_paint))
            if metric == "irr":
                lbl = f"{format_number(v * 100.0, decimals=1, persian_digits=persian)}%"
            else:
                lbl = _fmt_axis_val(v, unit_scale=proj.unit_scale, persian_digits=persian)
            shapes.append(
                self._canvas_text(
                    pad_l - 8,
                    y_px,
                    lbl,
                    size=11,
                    color=tokens.text_secondary,
                    alignment=ft.Alignment.CENTER_RIGHT,
                )
            )

        if y_min <= 0.0 <= y_max:
            y0 = _sy(0.0)
            shapes.append(fc.Line(pad_l, y0, pad_l + plot_w, y0, paint=axis_paint))

        # Vertical ticks
        for d in SPIDER_DELTAS:
            x_px = _sx(d)
            shapes.append(
                fc.Line(
                    x_px,
                    pad_t,
                    x_px,
                    pad_t + plot_h,
                    paint=axis_paint if abs(d) < 1e-9 else grid_paint,
                )
            )
            shapes.append(
                self._canvas_text(
                    x_px,
                    pad_t + plot_h + 16,
                    _fmt_delta_pct(d, persian_digits=persian),
                    size=11,
                    color=tokens.text_secondary,
                    alignment=ft.Alignment.CENTER,
                )
            )

        # Series polylines & legend
        for idx, (_var, label, vals) in enumerate(series_vals):
            color = tokens.chart_palette[idx % len(tokens.chart_palette)]
            line_paint = ft.Paint(
                color=color,
                stroke_width=2.5,
                style=ft.PaintingStyle.STROKE,
            )
            dot_paint = ft.Paint(color=color, style=ft.PaintingStyle.FILL)
            elems: list[fc.Path.PathElement] = []
            started = False
            for d, v in zip(SPIDER_DELTAS, vals, strict=False):
                if v is None or not math.isfinite(v):
                    continue
                px, py = _sx(d), _sy(v)
                if not started:
                    elems.append(fc.Path.MoveTo(px, py))
                    started = True
                else:
                    elems.append(fc.Path.LineTo(px, py))
                shapes.append(fc.Circle(px, py, radius=3.5, paint=dot_paint))
            if len(elems) >= 2:
                shapes.append(fc.Path(elements=elems, paint=line_paint))

            lx = pad_l + plot_w + 16
            ly = pad_t + 16 + idx * 24
            shapes.append(fc.Line(lx, ly, lx + 18, ly, paint=line_paint))
            shapes.append(
                self._canvas_text(
                    lx + 24,
                    ly,
                    label[:32],
                    size=11,
                    color=tokens.text_primary,
                )
            )

        return ft.Row(
            scroll=ft.ScrollMode.AUTO,
            controls=[fc.Canvas(shapes=shapes, width=w, height=h)],
        )

    def _build_sensitivity_tab(self) -> list[ft.Control]:
        self._ensure_spider_and_switching()
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        persian = self._state.persian_digits
        metric = self._state.chart_metric

        node_choices = self._all_node_choices()

        def _on_node_select(e: ft.Event[ft.Dropdown]) -> None:
            raw = e.control.value
            chosen = None if (not raw or raw == "__none__") else raw
            self._page.run_task(
                self._deferred_action,
                lambda: self._state.set_chart_extra_node(chosen),
            )

        node_dd = ft.Dropdown(
            label=t("charts.extra_node.label"),
            value=self._state.chart_extra_node or "__none__",
            width=240,
            options=[
                ft.DropdownOption(key="__none__", text=t("charts.extra_node.none")),
                *(ft.DropdownOption(key=nid, text=lbl) for nid, lbl in node_choices),
            ],
            on_select=_on_node_select,
        )

        def _metric_btn(m: ChartMetric, label: str) -> ft.Control:
            if metric == m:
                return ft.FilledButton(
                    content=label,
                    on_click=lambda: self._state.set_chart_metric(m),
                    style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
                )
            return ft.OutlinedButton(
                content=label, on_click=lambda: self._state.set_chart_metric(m)
            )

        controls_bar = ft.Container(
            padding=12,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Row(
                spacing=12,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(t("charts.metric.label"), size=12, color=tokens.text_secondary),
                    _metric_btn("npv", t("charts.metric.npv")),
                    _metric_btn("irr", t("charts.metric.irr")),
                    ft.Container(width=12),
                    node_dd,
                ],
            ),
        )

        def _spider_svg() -> str:
            series_list = [
                SpiderSeries(
                    key=var,
                    label=self._var_label(var),
                    deltas=SPIDER_DELTAS,
                    values=[
                        p.npv_total_investment / scale_divisor(proj.unit_scale)
                        if metric == "npv"
                        else p.irr_total_investment
                        for p in pts
                    ],
                )
                for var, pts in self._spider_sweeps.items()
            ]
            y_title = (
                t("charts.metric.irr")
                if metric == "irr"
                else f"{t('charts.metric.npv')} ({proj.currency.reference_currency})"
            )
            return render_spider_svg(
                series_list,
                title=t("charts.spider.title"),
                x_label=t("charts.spider.x_label"),
                y_label=y_title,
                theme=_svg_theme_from_tokens(tokens),
                persian_digits=persian,
                rtl=self._state.rtl,
                percent_y=(metric == "irr"),
            )

        spider_card = self._chart_card(
            t("charts.spider.title"),
            _spider_svg,
            self._build_spider_canvas(metric),
        )

        # Switching-values table (brentq)
        sw_rows: list[ft.Control] = [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                bgcolor=tokens.table_header,
                border=ft.Border(
                    bottom=ft.BorderSide(2, tokens.brand_gold),
                    top=ft.BorderSide(0.5, tokens.grid_border),
                    left=ft.BorderSide(0.5, tokens.grid_border),
                    right=ft.BorderSide(0.5, tokens.grid_border),
                ),
                content=ft.Row(
                    controls=[
                        ft.Text(
                            t("charts.switching.col_var"),
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.table_header_text,
                            expand=2,
                        ),
                        ft.Text(
                            t("charts.switching.col_delta"),
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.table_header_text,
                            expand=1,
                            text_align=ft.TextAlign.END,
                        ),
                        ft.Text(
                            t("charts.switching.col_status"),
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.table_header_text,
                            expand=2,
                            text_align=ft.TextAlign.END,
                        ),
                    ]
                ),
            )
        ]
        for var, sw in self._switching_cache.items():
            if sw.converged and sw.delta is not None:
                delta_str = _fmt_delta_pct(sw.delta, persian_digits=persian)
                delta_color = (
                    tokens.status_dots.warning if abs(sw.delta) < 0.25 else tokens.text_primary
                )
                status_str = t("charts.switching.converged")
                status_color = tokens.status_dots.valid
            else:
                delta_str = t("kpi.na")
                delta_color = tokens.text_secondary
                status_str = t("charts.switching.no_root")
                status_color = tokens.text_secondary
            sw_rows.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    border=ft.Border.all(0.5, tokens.grid_border),
                    bgcolor=tokens.surface,
                    content=ft.Row(
                        controls=[
                            ft.Text(
                                self._var_label(var),
                                size=12,
                                color=tokens.text_primary,
                                expand=2,
                            ),
                            ft.Text(
                                delta_str,
                                size=12,
                                weight=ft.FontWeight.W_600,
                                color=delta_color,
                                expand=1,
                                text_align=ft.TextAlign.END,
                            ),
                            ft.Text(
                                status_str,
                                size=12,
                                color=status_color,
                                expand=2,
                                text_align=ft.TextAlign.END,
                            ),
                        ]
                    ),
                )
            )

        switching_card = ft.Container(
            padding=16,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Text(
                        t("charts.switching.title"),
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Text(t("charts.switching.desc"), size=12, color=tokens.text_secondary),
                    ft.Column(spacing=0, controls=sw_rows),
                ],
            ),
        )
        return [controls_bar, spider_card, switching_card]

    # ------------------------------------------------------------------
    # Tab 2: 2D Sensitivity Heatmap (NPV / IRR)
    # ------------------------------------------------------------------

    def _build_heatmap_tab(self) -> list[ft.Control]:
        self._ensure_heatmap()
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        persian = self._state.persian_digits
        metric = self._state.chart_metric

        var_choices = self._selectable_variables()

        def _on_x(e: ft.Event[ft.Dropdown]) -> None:
            val = e.control.value or "price"
            self._page.run_task(
                self._deferred_action,
                lambda: self._state.set_heatmap_vars(val, self._state.heatmap_y_var),
            )

        def _on_y(e: ft.Event[ft.Dropdown]) -> None:
            val = e.control.value or "capex"
            self._page.run_task(
                self._deferred_action,
                lambda: self._state.set_heatmap_vars(self._state.heatmap_x_var, val),
            )

        x_dd = ft.Dropdown(
            label=t("charts.heatmap.x_var"),
            value=self._state.heatmap_x_var,
            width=210,
            options=[ft.DropdownOption(key=k, text=lbl) for k, lbl in var_choices],
            on_select=_on_x,
        )
        y_dd = ft.Dropdown(
            label=t("charts.heatmap.y_var"),
            value=self._state.heatmap_y_var,
            width=210,
            options=[ft.DropdownOption(key=k, text=lbl) for k, lbl in var_choices],
            on_select=_on_y,
        )

        def _metric_btn(m: ChartMetric, label: str) -> ft.Control:
            if metric == m:
                return ft.FilledButton(
                    content=label,
                    on_click=lambda: self._state.set_chart_metric(m),
                    style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
                )
            return ft.OutlinedButton(
                content=label, on_click=lambda: self._state.set_chart_metric(m)
            )

        ctrl_bar = ft.Container(
            padding=12,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Row(
                spacing=12,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    x_dd,
                    y_dd,
                    _metric_btn("npv", t("charts.metric.npv")),
                    _metric_btn("irr", t("charts.metric.irr")),
                ],
            ),
        )

        # Compute intensity bounds across all heatmap cells
        raw_vals: list[float] = []
        for row in self._heatmap_grid:
            for pt in row:
                v = pt.npv_total_investment if metric == "npv" else pt.irr_total_investment
                if v is not None and math.isfinite(v):
                    raw_vals.append(v)
        max_abs = max((abs(v) for v in raw_vals), default=1.0) or 1.0
        disc_target = proj.discounting.discount_rate_total_inv

        def _cell_bg(val: float | None) -> str:
            if val is None or not math.isfinite(val):
                return tokens.surface_subtle
            if metric == "irr":
                diff = val - disc_target
                ratio = min(1.0, abs(diff) / max(0.05, disc_target))
                palette = tokens.heatmap_pos_bg if diff >= 0 else tokens.heatmap_neg_bg
            else:
                ratio = min(1.0, abs(val) / max_abs)
                palette = tokens.heatmap_pos_bg if val >= 0 else tokens.heatmap_neg_bg
            tier = 0 if ratio < 0.34 else (1 if ratio < 0.68 else 2)
            return palette[tier]

        hm_hdr_border = ft.Border(
            bottom=ft.BorderSide(2, tokens.brand_gold),
            top=ft.BorderSide(0.5, tokens.grid_border),
            left=ft.BorderSide(0.5, tokens.grid_border),
            right=ft.BorderSide(0.5, tokens.grid_border),
        )
        header_cells: list[ft.Control] = [
            ft.Container(
                width=144,
                height=48,
                bgcolor=tokens.table_header,
                border=hm_hdr_border,
                padding=ft.Padding.symmetric(horizontal=6, vertical=4),
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    spacing=1,
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            f"↓ {self._var_label(self._state.heatmap_y_var)}",
                            size=10,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.with_opacity(0.82, tokens.table_header_text),
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            f"→ {self._var_label(self._state.heatmap_x_var)}",
                            size=10,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.table_header_text,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            )
        ]
        for dx in HEATMAP_DELTAS:
            header_cells.append(
                ft.Container(
                    width=116,
                    height=48,
                    bgcolor=tokens.table_header,
                    border=hm_hdr_border,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        _fmt_delta_pct(dx, persian_digits=persian),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.table_header_text,
                    ),
                )
            )

        matrix_rows: list[ft.Control] = [ft.Row(spacing=0, controls=header_cells)]
        for dy, row_pts in zip(HEATMAP_DELTAS, self._heatmap_grid, strict=False):
            row_cells: list[ft.Control] = [
                ft.Container(
                    width=144,
                    height=48,
                    bgcolor=tokens.table_header,
                    border=ft.Border.all(0.5, tokens.grid_border),
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        _fmt_delta_pct(dy, persian_digits=persian),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.table_header_text,
                    ),
                )
            ]
            for dx, pt in zip(HEATMAP_DELTAS, row_pts, strict=False):
                val = pt.npv_total_investment if metric == "npv" else pt.irr_total_investment
                if val is None or not math.isfinite(val):
                    txt = t("kpi.na")
                elif metric == "irr":
                    txt = f"{format_number(val * 100.0, decimals=2, persian_digits=persian)}%"
                else:
                    txt = _fmt_axis_val(val, unit_scale=proj.unit_scale, persian_digits=persian)
                is_center = abs(dx) < 1e-9 and abs(dy) < 1e-9
                row_cells.append(
                    ft.Container(
                        width=116,
                        height=48,
                        bgcolor=_cell_bg(val),
                        border=ft.Border.all(
                            2.0 if is_center else 0.5,
                            tokens.primary if is_center else tokens.grid_border,
                        ),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text(
                            txt,
                            size=12,
                            weight=ft.FontWeight.BOLD if is_center else ft.FontWeight.W_500,
                            color=tokens.text_primary,
                        ),
                    )
                )
            matrix_rows.append(ft.Row(spacing=0, controls=row_cells))

        heatmap_card = ft.Container(
            padding=16,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                t("charts.heatmap.title"),
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=tokens.text_primary,
                            ),
                            ft.Text(
                                t("charts.heatmap.base_cell"),
                                size=11,
                                color=tokens.text_secondary,
                            ),
                        ],
                    ),
                    ft.Row(
                        scroll=ft.ScrollMode.AUTO,
                        controls=[ft.Column(spacing=0, controls=matrix_rows)],
                    ),
                ],
            ),
        )
        return [ctrl_bar, heatmap_card]

    # ------------------------------------------------------------------
    # Tab 3: Break-Even Chart, Cumulative Cash Flow & Payback, CapEx/OpEx Breakdown
    # ------------------------------------------------------------------

    def _build_breakeven_canvas(self, bep: BreakevenMetrics) -> ft.Control:
        tokens = self._state.tokens
        persian = self._state.persian_digits
        proj = self._state.project
        t = self._state.i18n.t
        w, h = 720, 320
        pad_l, pad_r, pad_t, pad_b = 80, 36, 40, 44
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        max_u = 1.2
        rev_max = max(0.0, bep.revenue_full * max_u)
        cost_max = max(0.0, bep.fixed_cost + bep.variable_cost_full * max_u)
        y_min, y_max = _safe_bounds([0.0, bep.fixed_cost, rev_max, cost_max], include_zero=True)

        def _sx(u: float) -> float:
            return pad_l + (u / max_u) * plot_w

        def _sy(v: float) -> float:
            return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

        shapes: list[fc.Shape] = [
            fc.Rect(
                0,
                0,
                w,
                h,
                border_radius=6,
                paint=ft.Paint(color=tokens.surface, style=ft.PaintingStyle.FILL),
            )
        ]
        grid_paint = ft.Paint(
            color=tokens.grid_border,
            stroke_width=1,
            style=ft.PaintingStyle.STROKE,
            stroke_dash_pattern=[4, 4],
        )

        for step in range(5):
            v = y_min + (step / 4.0) * (y_max - y_min)
            y_px = _sy(v)
            shapes.append(fc.Line(pad_l, y_px, pad_l + plot_w, y_px, paint=grid_paint))
            shapes.append(
                self._canvas_text(
                    pad_l - 8,
                    y_px,
                    _fmt_axis_val(v, unit_scale=proj.unit_scale, persian_digits=persian),
                    size=11,
                    color=tokens.text_secondary,
                    alignment=ft.Alignment.CENTER_RIGHT,
                )
            )

        for u_tick in (0.0, 0.25, 0.5, 0.75, 1.0, 1.2):
            x_px = _sx(u_tick)
            shapes.append(fc.Line(x_px, pad_t, x_px, pad_t + plot_h, paint=grid_paint))
            lbl = f"{round(u_tick * 100)}%"
            shapes.append(
                self._canvas_text(
                    x_px,
                    pad_t + plot_h + 16,
                    to_persian_digits(lbl) if persian else lbl,
                    size=11,
                    color=tokens.text_secondary,
                    alignment=ft.Alignment.CENTER,
                )
            )

        # Fixed cost, total cost, revenue
        shapes.append(
            fc.Line(
                _sx(0.0),
                _sy(bep.fixed_cost),
                _sx(max_u),
                _sy(bep.fixed_cost),
                paint=ft.Paint(
                    color=tokens.status_dots.warning,
                    stroke_width=2,
                    style=ft.PaintingStyle.STROKE,
                    stroke_dash_pattern=[6, 4],
                ),
            )
        )
        shapes.append(
            fc.Line(
                _sx(0.0),
                _sy(bep.fixed_cost),
                _sx(max_u),
                _sy(cost_max),
                paint=ft.Paint(
                    color=tokens.negative, stroke_width=2.5, style=ft.PaintingStyle.STROKE
                ),
            )
        )
        shapes.append(
            fc.Line(
                _sx(0.0),
                _sy(0.0),
                _sx(max_u),
                _sy(rev_max),
                paint=ft.Paint(
                    color=tokens.status_dots.valid,
                    stroke_width=2.8,
                    style=ft.PaintingStyle.STROKE,
                ),
            )
        )

        spread = bep.revenue_full - bep.variable_cost_full
        dot_u = (bep.fixed_cost / spread) if spread > 1e-9 else bep.bep_utilization
        if dot_u is not None and 0.0 <= dot_u <= max_u:
            bx = _sx(dot_u)
            by = _sy(bep.revenue_full * dot_u)
            shapes.append(
                fc.Line(
                    bx,
                    by,
                    bx,
                    pad_t + plot_h,
                    paint=ft.Paint(
                        color=tokens.action_accent,
                        stroke_width=1.6,
                        style=ft.PaintingStyle.STROKE,
                        stroke_dash_pattern=[4, 3],
                    ),
                )
            )
            shapes.append(
                fc.Circle(
                    bx,
                    by,
                    radius=5,
                    paint=ft.Paint(color=tokens.action_accent, style=ft.PaintingStyle.FILL),
                )
            )
            bep_pct_str = format_number(dot_u * 100.0, decimals=1, persian_digits=persian)
            bep_lbl = f"BEP {bep_pct_str}%"
            shapes.append(
                self._canvas_text(
                    bx,
                    max(pad_t + 12, by - 14),
                    bep_lbl,
                    size=11,
                    color=tokens.action_accent,
                    bold=True,
                    alignment=ft.Alignment.CENTER,
                )
            )

        # Compact legend
        legend = (
            (t("charts.bep.revenue"), tokens.status_dots.valid),
            (t("charts.bep.total_cost"), tokens.negative),
            (t("charts.bep.fixed_cost"), tokens.status_dots.warning),
        )
        for idx, (lbl, col) in enumerate(legend):
            lx = pad_l + idx * 145
            shapes.append(
                fc.Rect(
                    lx,
                    10,
                    12,
                    12,
                    border_radius=2,
                    paint=ft.Paint(color=col, style=ft.PaintingStyle.FILL),
                )
            )
            shapes.append(self._canvas_text(lx + 18, 16, lbl, size=11, color=tokens.text_secondary))

        return ft.Row(
            scroll=ft.ScrollMode.AUTO,
            controls=[fc.Canvas(shapes=shapes, width=w, height=h)],
        )

    def _build_payback_canvas(self, data: PaybackSeriesData) -> ft.Control:
        tokens = self._state.tokens
        persian = self._state.persian_digits
        proj = self._state.project
        t = self._state.i18n.t
        w, h = 760, 320
        pad_l, pad_r, pad_t, pad_b = 80, 32, 40, 44
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b
        n = max(1, len(data.period_labels))

        y_min, y_max = _safe_bounds(
            [*data.annual_cf, *data.cum_undiscounted, *data.cum_discounted],
            include_zero=True,
        )

        def _sy(v: float) -> float:
            return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

        y0 = _sy(0.0)
        shapes: list[fc.Shape] = [
            fc.Rect(
                0,
                0,
                w,
                h,
                border_radius=6,
                paint=ft.Paint(color=tokens.surface, style=ft.PaintingStyle.FILL),
            )
        ]
        grid_paint = ft.Paint(
            color=tokens.grid_border,
            stroke_width=1,
            style=ft.PaintingStyle.STROKE,
            stroke_dash_pattern=[4, 4],
        )

        for step in range(5):
            v = y_min + (step / 4.0) * (y_max - y_min)
            y_px = _sy(v)
            shapes.append(fc.Line(pad_l, y_px, pad_l + plot_w, y_px, paint=grid_paint))
            shapes.append(
                self._canvas_text(
                    pad_l - 8,
                    y_px,
                    _fmt_axis_val(v, unit_scale=proj.unit_scale, persian_digits=persian),
                    size=11,
                    color=tokens.text_secondary,
                    alignment=ft.Alignment.CENTER_RIGHT,
                )
            )

        shapes.append(
            fc.Line(
                pad_l,
                y0,
                pad_l + plot_w,
                y0,
                paint=ft.Paint(
                    color=tokens.text_secondary, stroke_width=1.4, style=ft.PaintingStyle.STROKE
                ),
            )
        )

        slot_w = plot_w / n
        bar_w = max(6.0, min(26.0, slot_w * 0.52))
        undisc_elems: list[fc.Path.PathElement] = []
        disc_elems: list[fc.Path.PathElement] = []

        for idx in range(n):
            cx = pad_l + (idx + 0.5) * slot_w
            cf_v = data.annual_cf[idx] if idx < len(data.annual_cf) else 0.0
            y_v = _sy(cf_v)
            bar_color = tokens.status_dots.valid if cf_v >= 0 else tokens.negative
            shapes.append(
                fc.Rect(
                    x=cx - bar_w / 2,
                    y=min(y0, y_v),
                    width=bar_w,
                    height=max(2.0, abs(y_v - y0)),
                    border_radius=2,
                    paint=ft.Paint(color=bar_color, style=ft.PaintingStyle.FILL),
                )
            )
            if idx < len(data.cum_undiscounted):
                uy = _sy(data.cum_undiscounted[idx])
                undisc_elems.append(
                    fc.Path.MoveTo(cx, uy) if not undisc_elems else fc.Path.LineTo(cx, uy)
                )
            if idx < len(data.cum_discounted):
                dy = _sy(data.cum_discounted[idx])
                disc_elems.append(
                    fc.Path.MoveTo(cx, dy) if not disc_elems else fc.Path.LineTo(cx, dy)
                )

            stride = max(1, n // 10)
            if idx % stride == 0 or idx == n - 1:
                lbl = data.period_labels[idx] if idx < len(data.period_labels) else ""
                shapes.append(
                    self._canvas_text(
                        cx,
                        pad_t + plot_h + 16,
                        lbl.split(" ", 1)[0],
                        size=10,
                        color=tokens.text_secondary,
                        alignment=ft.Alignment.CENTER,
                    )
                )

        if len(undisc_elems) >= 2:
            shapes.append(
                fc.Path(
                    elements=undisc_elems,
                    paint=ft.Paint(
                        color=tokens.action_accent, stroke_width=2.6, style=ft.PaintingStyle.STROKE
                    ),
                )
            )
        if len(disc_elems) >= 2:
            shapes.append(
                fc.Path(
                    elements=disc_elems,
                    paint=ft.Paint(
                        color=tokens.chart_secondary,
                        stroke_width=2.4,
                        style=ft.PaintingStyle.STROKE,
                        stroke_dash_pattern=[6, 3],
                    ),
                )
            )

        legend = (
            (t("charts.payback.annual_cf"), tokens.status_dots.valid),
            (t("charts.payback.cum_cf"), tokens.action_accent),
            (t("charts.payback.disc_cum_cf"), tokens.chart_secondary),
        )
        for idx, (lbl, col) in enumerate(legend):
            lx = pad_l + idx * 175
            shapes.append(
                fc.Rect(
                    lx,
                    10,
                    12,
                    12,
                    border_radius=2,
                    paint=ft.Paint(color=col, style=ft.PaintingStyle.FILL),
                )
            )
            shapes.append(self._canvas_text(lx + 18, 16, lbl, size=11, color=tokens.text_secondary))

        return ft.Row(
            scroll=ft.ScrollMode.AUTO,
            controls=[fc.Canvas(shapes=shapes, width=w, height=h)],
        )

    def _build_breakdown_panel(
        self,
        capex_entries: Sequence[BreakdownEntry],
        opex_entries: Sequence[BreakdownEntry],
    ) -> ft.Control:
        tokens = self._state.tokens
        persian = self._state.persian_digits
        proj = self._state.project
        t = self._state.i18n.t

        def _section(title: str, entries: Sequence[BreakdownEntry], offset: int) -> ft.Container:
            clean = [e for e in entries if e.value > 0]
            total = sum(e.value for e in clean) or 1.0
            rows: list[ft.Control] = [
                ft.Text(title, size=13, weight=ft.FontWeight.W_600, color=tokens.text_primary)
            ]
            if not clean:
                rows.append(
                    ft.Text(t("charts.breakdown.empty"), size=12, color=tokens.text_secondary)
                )
            for idx, entry in enumerate(clean[:8]):
                share = entry.value / total
                color = tokens.chart_palette[(idx + offset) % len(tokens.chart_palette)]
                val_txt = _fmt_axis_val(
                    entry.value, unit_scale=proj.unit_scale, persian_digits=persian
                )
                pct_txt = f"{format_number(share * 100.0, decimals=1, persian_digits=persian)}%"
                rows.append(
                    ft.Column(
                        spacing=4,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(entry.label, size=12, color=tokens.text_primary),
                                    ft.Text(
                                        f"{val_txt} ({pct_txt})",
                                        size=12,
                                        weight=ft.FontWeight.W_600,
                                        color=tokens.text_secondary,
                                    ),
                                ],
                            ),
                            ft.ProgressBar(
                                value=min(1.0, max(0.0, share)),
                                color=color,
                                bgcolor=tokens.grid_border,
                                bar_height=8,
                                border_radius=4,
                            ),
                        ],
                    )
                )
            return ft.Container(
                col={"xs": 12, "md": 6},
                padding=12,
                border_radius=6,
                bgcolor=tokens.surface_subtle,
                border=ft.Border.all(0.5, tokens.grid_border),
                content=ft.Column(spacing=10, controls=rows),
            )

        return ft.ResponsiveRow(
            spacing=12,
            run_spacing=12,
            controls=[
                _section(t("charts.breakdown.capex"), capex_entries, 0),
                _section(t("charts.breakdown.opex"), opex_entries, 3),
            ],
        )

    def _build_financial_curves_tab(self) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        persian = self._state.persian_digits
        base_res = self._ensure_base_results()
        bep = extract_breakeven_metrics(proj, base_res)
        payback = extract_payback_series(
            proj,
            base_res,
            calendar=self._state.calendar,
            persian_digits=persian,
        )
        capex_entries, opex_entries = extract_cost_breakdown(proj, language=self._state.language)
        svg_theme = _svg_theme_from_tokens(tokens)

        bep_card = self._chart_card(
            t("charts.bep.title"),
            lambda: render_breakeven_svg(
                bep.fixed_cost / scale_divisor(proj.unit_scale),
                bep.variable_cost_full / scale_divisor(proj.unit_scale),
                bep.revenue_full / scale_divisor(proj.unit_scale),
                bep.bep_utilization,
                title=t("charts.bep.title"),
                x_label=t("charts.bep.x_label"),
                y_label=f"{t('charts.bep.y_label')} ({proj.currency.reference_currency})",
                revenue_label=t("charts.bep.revenue"),
                total_cost_label=t("charts.bep.total_cost"),
                fixed_cost_label=t("charts.bep.fixed_cost"),
                theme=svg_theme,
                persian_digits=persian,
            ),
            self._build_breakeven_canvas(bep),
        )
        payback_card = self._chart_card(
            t("charts.payback.title"),
            lambda: render_cashflow_payback_svg(
                payback.period_labels,
                [v / scale_divisor(proj.unit_scale) for v in payback.annual_cf],
                [v / scale_divisor(proj.unit_scale) for v in payback.cum_undiscounted],
                [v / scale_divisor(proj.unit_scale) for v in payback.cum_discounted],
                title=t("charts.payback.title"),
                y_label=proj.currency.reference_currency,
                annual_label=t("charts.payback.annual_cf"),
                cum_label=t("charts.payback.cum_cf"),
                disc_cum_label=t("charts.payback.disc_cum_cf"),
                theme=svg_theme,
                persian_digits=persian,
            ),
            self._build_payback_canvas(payback),
        )
        breakdown_card = self._chart_card(
            t("charts.breakdown.title"),
            lambda: render_cost_breakdown_svg(
                [
                    BreakdownEntry(e.label, e.value / scale_divisor(proj.unit_scale))
                    for e in capex_entries
                ],
                [
                    BreakdownEntry(e.label, e.value / scale_divisor(proj.unit_scale))
                    for e in opex_entries
                ],
                title=t("charts.breakdown.title"),
                capex_title=t("charts.breakdown.capex"),
                opex_title=t("charts.breakdown.opex"),
                theme=svg_theme,
                persian_digits=persian,
            ),
            self._build_breakdown_panel(capex_entries, opex_entries),
        )
        return [bep_card, payback_card, breakdown_card]

    # ------------------------------------------------------------------
    # Tab 4: Scenario Manager (Presets + Custom) & Side-by-Side Comparison
    # ------------------------------------------------------------------

    def _build_scenarios_tab(self) -> list[ft.Control]:
        scen_results = self._ensure_scenarios()
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        lang = self._state.language
        persian = self._state.persian_digits

        name_field = ft.TextField(
            label=t("scenarios.name"),
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        price_field = ft.TextField(
            label=t("scenarios.price_mult"),
            value="1.0",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        vol_field = ft.TextField(
            label=t("scenarios.volume_mult"),
            value="1.0",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        capex_field = ft.TextField(
            label=t("scenarios.capex_mult"),
            value="1.0",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        opex_field = ft.TextField(
            label=t("scenarios.opex_mult"),
            value="1.0",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        disc_field = ft.TextField(
            label=t("charts.scen.discount_delta_pct"),
            value="0.0",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )

        def _add_custom(_e: ft.Event[ft.Button]) -> None:
            title = (name_field.value or "").strip() or "Custom"
            try:
                p_m = max(0.01, parse_localized_number(price_field.value or "1"))
                v_m = max(0.01, parse_localized_number(vol_field.value or "1"))
                c_m = max(0.01, parse_localized_number(capex_field.value or "1"))
                o_m = max(0.01, parse_localized_number(opex_field.value or "1"))
                d_d = parse_localized_number(disc_field.value or "0") / 100.0
            except ValueError:
                return
            sid = slugify_node_id(title, {s.id for s in proj.scenarios}, prefix="scenario")
            scen = ScenarioConfig(
                id=sid,
                name=BilingualText(en=title, fa=title),
                price_multiplier=p_m,
                volume_multiplier=v_m,
                capex_multiplier=c_m,
                opex_multiplier=o_m,
                discount_rate_delta=d_d,
            )
            self._state.mutate_project(
                lambda p: p.model_copy(update={"scenarios": [*p.scenarios, scen]}),
                label=f"Add scenario {sid}",
            )

        existing_ids = {s.id for s in proj.scenarios}
        preset_btns = [
            ft.OutlinedButton(
                content=t(f"charts.scen.preset.{pid}"),
                icon=ft.Icons.ADD,
                disabled=pid in existing_ids,
                on_click=lambda _e, preset=pid: self._state.add_standard_scenario(preset),
            )
            for pid in ("base", "optimistic", "pessimistic", "high_inflation")
        ]

        chips: list[ft.Control] = []
        for s in proj.scenarios:
            chips.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                    border_radius=16,
                    bgcolor=tokens.surface_subtle,
                    border=ft.Border.all(1, tokens.grid_border),
                    content=ft.Row(
                        tight=True,
                        spacing=4,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(s.name.get(lang), size=12, color=tokens.text_primary),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_size=14,
                                icon_color=tokens.negative,
                                on_click=lambda _e, sid=s.id: self._state.remove_scenario(sid),
                            ),
                        ],
                    ),
                )
            )

        manager_card = ft.Container(
            padding=16,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Text(
                        t("charts.scen.title"),
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Row(
                        spacing=8,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(t("charts.scen.presets"), size=12, color=tokens.text_secondary),
                            *preset_btns,
                        ],
                    ),
                    ft.ResponsiveRow(
                        spacing=8,
                        run_spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(col={"xs": 12, "sm": 4, "md": 2}, content=name_field),
                            ft.Container(col={"xs": 6, "sm": 4, "md": 2}, content=price_field),
                            ft.Container(col={"xs": 6, "sm": 4, "md": 2}, content=vol_field),
                            ft.Container(col={"xs": 6, "sm": 4, "md": 2}, content=capex_field),
                            ft.Container(col={"xs": 6, "sm": 4, "md": 2}, content=opex_field),
                            ft.Container(col={"xs": 6, "sm": 4, "md": 2}, content=disc_field),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.FilledButton(
                                content=t("common.add"),
                                icon=ft.Icons.ADD,
                                on_click=_add_custom,
                                style=ft.ButtonStyle(
                                    bgcolor=tokens.action_accent, color=tokens.on_primary
                                ),
                            ),
                            *chips,
                        ],
                    ),
                ],
            ),
        )

        # Side-by-side comparison matrix
        active_list = list(proj.scenarios)
        label_by_id: dict[str, str] = {s.id: s.name.get(lang) for s in active_list}
        default_names = {
            "base": t("charts.scen.preset.base"),
            "optimistic": t("charts.scen.preset.optimistic"),
            "pessimistic": t("charts.scen.preset.pessimistic"),
        }

        def _pct(val: float | None, conv: bool) -> str:
            if not conv or val is None:
                return t("kpi.na")
            return f"{format_number(val * 100.0, decimals=2, persian_digits=persian)}%"

        def _fmt_or_na(val: float | None, suffix: str = "", dec: int = 1) -> str:
            if val is None:
                return t("kpi.na")
            return f"{format_number(val, decimals=dec, persian_digits=persian)}{suffix}"

        col_headers = [
            t("charts.scen.col_name"),
            t("charts.scen.col_npv"),
            t("charts.scen.col_irr"),
            t("charts.scen.col_eq_npv"),
            t("charts.scen.col_eq_irr"),
            t("charts.scen.col_payback"),
            t("charts.scen.col_dscr"),
            t("charts.scen.col_bep"),
            t("charts.scen.col_enpv"),
        ]
        table_rows: list[ft.Control] = [
            ft.Container(
                bgcolor=tokens.table_header,
                padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                border=ft.Border(
                    bottom=ft.BorderSide(2, tokens.brand_gold),
                    top=ft.BorderSide(0.5, tokens.grid_border),
                    left=ft.BorderSide(0.5, tokens.grid_border),
                    right=ft.BorderSide(0.5, tokens.grid_border),
                ),
                content=ft.Row(
                    spacing=8,
                    controls=[
                        ft.Text(
                            h_txt,
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.table_header_text,
                            width=130 if i == 0 else 96,
                            text_align=ft.TextAlign.START if i == 0 else ft.TextAlign.END,
                        )
                        for i, h_txt in enumerate(col_headers)
                    ],
                ),
            )
        ]

        for sid, sres in scen_results.items():
            k = sres.kpis
            s_name = label_by_id.get(sid, default_names.get(sid, sid))
            cells = [
                (s_name, tokens.text_primary),
                (
                    _fmt_axis_val(
                        k.npv_total_investment,
                        unit_scale=proj.unit_scale,
                        persian_digits=persian,
                    ),
                    tokens.status_dots.valid if k.npv_total_investment >= 0 else tokens.negative,
                ),
                (
                    _pct(k.irr_total_investment.value, k.irr_total_investment.converged),
                    tokens.text_primary,
                ),
                (
                    _fmt_axis_val(k.npv_equity, unit_scale=proj.unit_scale, persian_digits=persian),
                    tokens.status_dots.valid if k.npv_equity >= 0 else tokens.negative,
                ),
                (_pct(k.irr_equity.value, k.irr_equity.converged), tokens.text_primary),
                (_fmt_or_na(k.dynamic_payback_periods, dec=1), tokens.text_primary),
                (_fmt_or_na(k.min_dscr, "x", dec=2), tokens.text_primary),
                (
                    _fmt_or_na(
                        k.break_even_utilization_avg * 100.0
                        if k.break_even_utilization_avg is not None
                        else None,
                        "%",
                        dec=1,
                    ),
                    tokens.text_primary,
                ),
                (
                    _fmt_axis_val(
                        k.economic_npv or 0.0,
                        unit_scale=proj.unit_scale,
                        persian_digits=persian,
                    ),
                    tokens.text_primary,
                ),
            ]
            table_rows.append(
                ft.Container(
                    bgcolor=tokens.surface,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                    border=ft.Border.all(0.5, tokens.grid_border),
                    content=ft.Row(
                        spacing=8,
                        controls=[
                            ft.Text(
                                txt,
                                size=12,
                                weight=ft.FontWeight.W_600 if i in (0, 1) else ft.FontWeight.NORMAL,
                                color=col,
                                width=130 if i == 0 else 96,
                                text_align=ft.TextAlign.START if i == 0 else ft.TextAlign.END,
                            )
                            for i, (txt, col) in enumerate(cells)
                        ],
                    ),
                )
            )

        comp_card = ft.Container(
            padding=16,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Text(
                        t("charts.scen.comparison_title"),
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Row(
                        scroll=ft.ScrollMode.AUTO,
                        controls=[ft.Column(spacing=0, controls=table_rows)],
                    ),
                ],
            ),
        )
        return [manager_card, comp_card]

    def update_state(self) -> None:
        """Rebuild the active Charts, Sensitivity & Risk sub-tab."""
        t = self._state.i18n.t
        tokens = self._state.tokens
        self.control.bgcolor = tokens.app_bg

        tabs: tuple[tuple[ChartsTab, str], ...] = (
            ("sensitivity", "charts.tab.sensitivity"),
            ("heatmap", "charts.tab.heatmap"),
            ("financial_curves", "charts.tab.financial_curves"),
            ("scenarios", "charts.tab.scenarios"),
        )
        is_dark = self._state.theme_mode == "dark"
        tab_controls: list[ft.Control] = []
        for tab_id, key in tabs:
            active = self._state.charts_tab == tab_id
            tab_controls.append(
                ft.Container(
                    data=tab_id,
                    ink=True,
                    border_radius=6,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=(
                        (tokens.brand_gold_soft if is_dark else tokens.topbar_bg)
                        if active
                        else tokens.surface
                    ),
                    border=(
                        ft.Border(
                            bottom=ft.BorderSide(2.5, tokens.brand_gold),
                            top=ft.BorderSide(
                                1, tokens.brand_gold if is_dark else tokens.topbar_bg
                            ),
                            left=ft.BorderSide(
                                1, tokens.brand_gold if is_dark else tokens.topbar_bg
                            ),
                            right=ft.BorderSide(
                                1, tokens.brand_gold if is_dark else tokens.topbar_bg
                            ),
                        )
                        if active
                        else ft.Border.all(1, tokens.grid_border)
                    ),
                    on_click=lambda _e, tid=tab_id: self._state.set_charts_tab(tid),
                    content=ft.Text(
                        t(key),
                        size=12,
                        weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL,
                        color=(
                            (tokens.brand_gold if is_dark else tokens.table_header_text)
                            if active
                            else tokens.text_primary
                        ),
                    ),
                )
            )

        proj = self._state.project
        scale_lbl = t(f"scale.{proj.unit_scale}")
        header = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            wrap=True,
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(
                    t("charts.title"),
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.text_primary,
                ),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=9, vertical=3),
                    border_radius=10,
                    bgcolor=tokens.brand_gold_soft,
                    border=ft.Border.all(1, tokens.brand_gold),
                    content=ft.Text(
                        t(
                            "results.unit_badge",
                            ccy=proj.currency.reference_currency,
                            scale=scale_lbl,
                        ),
                        size=11,
                        weight=ft.FontWeight.W_600,
                        color=tokens.brand_gold_text,
                    ),
                ),
            ],
        )

        tab_bar = ft.Row(spacing=8, run_spacing=8, wrap=True, controls=tab_controls)

        if self._state.charts_tab == "sensitivity":
            body_sections = self._build_sensitivity_tab()
        elif self._state.charts_tab == "heatmap":
            body_sections = self._build_heatmap_tab()
        elif self._state.charts_tab == "financial_curves":
            body_sections = self._build_financial_curves_tab()
        else:
            body_sections = self._build_scenarios_tab()

        self.control.content = ft.Column(
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            controls=[header, tab_bar, *body_sections],
        )
