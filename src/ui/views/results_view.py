"""Results workspace displaying KPI ribbon, banners, basis toggles, and 11+1 UNIDO schedules."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from core.domain import Project, ScheduleRow, ScheduleTable, UnitScale
from i18n.manager import (
    CalendarType,
    Language,
    format_number,
    format_period_year,
    to_persian_digits,
)
from ui.components.kpi_ribbon import KPIRibbon, scale_divisor
from ui.state.app_state import AppState
from ui.theme import get_logo_asset

ORDERED_SCHEDULE_IDS: tuple[str, ...] = (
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
)

RATIO_ROW_KEYS: frozenset[str] = frozenset({"dscr", "current_ratio", "debt_to_equity"})
PERCENT_ROW_KEYS: frozenset[str] = frozenset({"roe", "bep_utilization"})


def format_schedule_cell(
    row_key: str,
    value: float,
    *,
    unit_scale: UnitScale,
    persian_digits: bool,
) -> str:
    """Format a schedule value according to row type (`%`, `x`, or scaled currency)."""
    if row_key in PERCENT_ROW_KEYS:
        num = format_number(
            value * 100.0,
            decimals=1,
            persian_digits=persian_digits,
            accounting_negative=True,
        )
        return f"{num}%"
    if row_key in RATIO_ROW_KEYS:
        num = format_number(
            value,
            decimals=2,
            persian_digits=persian_digits,
            accounting_negative=True,
        )
        return f"{num}x"

    scaled = value / scale_divisor(unit_scale)
    decimals = 0 if unit_scale == "ones" else 2
    if row_key == "balance_variance" and abs(scaled) > 0 and abs(scaled) < 1.0:
        decimals = 4
    return format_number(
        scaled,
        decimals=decimals,
        persian_digits=persian_digits,
        accounting_negative=True,
    )


def build_schedule_headers(
    project: Project,
    schedule: ScheduleTable,
    *,
    calendar: CalendarType,
    persian_digits: bool,
    separator: str = "\n",
) -> list[str]:
    """Combine engine period codes (`C1..Pm`) with Gregorian/Jalali years."""
    headers: list[str] = []
    for idx, code in enumerate(schedule.period_headers):
        disp_code = to_persian_digits(code) if persian_digits else code
        if idx < project.horizon.total_periods:
            yr = format_period_year(
                project.horizon.start_year + idx,
                calendar=calendar,
                persian_digits=persian_digits,
            )
            headers.append(f"{disp_code}{separator}{yr}")
        else:
            headers.append(disp_code)
    return headers


def schedule_to_tsv(
    schedule: ScheduleTable,
    *,
    project: Project,
    language: Language,
    calendar: CalendarType,
    persian_digits: bool,
    total_header: str = "Total",
) -> str:
    """Serialize a `ScheduleTable` into clipboard-ready TSV text."""
    item_col_label = "Line Item" if language == "en" else "شرح"
    period_headers = build_schedule_headers(
        project,
        schedule,
        calendar=calendar,
        persian_digits=persian_digits,
        separator=" ",
    )
    lines: list[str] = ["\t".join([item_col_label, *period_headers, total_header])]

    for row in schedule.rows:
        indent = "  " * row.indent_level
        label = f"{indent}{row.label.get(language)}"
        if row.is_section_header and not row.values:
            lines.append(label)
            continue
        cells = [
            format_schedule_cell(
                row.key,
                row.values[idx] if idx < len(row.values) else 0.0,
                unit_scale=project.unit_scale,
                persian_digits=persian_digits,
            )
            for idx in range(len(schedule.period_headers))
        ]
        total_str = (
            ""
            if row.total is None
            else format_schedule_cell(
                row.key,
                row.total,
                unit_scale=project.unit_scale,
                persian_digits=persian_digits,
            )
        )
        lines.append("\t".join([label, *cells, total_str]))

    return "\n".join(lines)


class ResultsView:
    """Results workspace with KPI ribbon, banners, toggles, and 11+1 schedule viewer."""

    def __init__(self, state: AppState, *, page: ft.Page) -> None:
        self._state = state
        self._page = page
        self.control = ft.Container(
            expand=True,
            padding=20,
        )
        self.update_state()

    def _banner(
        self,
        *,
        icon: ft.IconData,
        title: str,
        messages: list[str],
        accent_color: str,
        action_label: str | None = None,
        on_action: Callable[[], None] | None = None,
    ) -> ft.Container:
        tokens = self._state.tokens
        text_controls: list[ft.Control] = [
            ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color=accent_color),
            *(ft.Text(msg, size=12, color=tokens.text_primary) for msg in messages),
        ]
        row_controls: list[ft.Control] = [
            ft.Icon(icon, size=20, color=accent_color),
            ft.Column(spacing=2, expand=True, controls=text_controls),
        ]
        if action_label and on_action is not None:
            row_controls.append(
                ft.FilledButton(
                    content=action_label,
                    icon=ft.Icons.PLAY_ARROW,
                    on_click=on_action,
                    style=ft.ButtonStyle(bgcolor=accent_color, color=tokens.on_primary),
                )
            )
        return ft.Container(
            padding=12,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1.5, accent_color),
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=row_controls,
            ),
        )

    def _build_schedule_table(self, schedule: ScheduleTable) -> ft.Container:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        lang = self._state.language
        persian = self._state.persian_digits
        headers = build_schedule_headers(
            proj,
            schedule,
            calendar=self._state.calendar,
            persian_digits=persian,
        )

        row_h = 38
        header_h = 46
        item_col_w = 270
        col_w = 114
        item_align = ft.Alignment.CENTER_LEFT if not self._state.rtl else ft.Alignment.CENTER_RIGHT
        num_align = ft.Alignment.CENTER_RIGHT

        def _row_bg(row: ScheduleRow) -> str:
            if row.is_total or row.is_section_header:
                return tokens.total_row_bg
            return tokens.surface

        def _cell_border(row: ScheduleRow | None = None, *, is_header: bool = False) -> ft.Border:
            if is_header:
                return ft.Border(
                    bottom=ft.BorderSide(2.2, tokens.brand_gold),
                    top=ft.BorderSide(0.5, tokens.grid_border),
                    left=ft.BorderSide(0.5, tokens.grid_border),
                    right=ft.BorderSide(0.5, tokens.grid_border),
                )
            if row is not None and row.is_total:
                return ft.Border(
                    top=ft.BorderSide(1.5, tokens.brand_gold),
                    bottom=ft.BorderSide(1, tokens.grid_border),
                    left=ft.BorderSide(0.5, tokens.grid_border),
                    right=ft.BorderSide(0.5, tokens.grid_border),
                )
            return ft.Border.all(0.5, tokens.grid_border)

        # 1) Sticky item label column
        item_cells: list[ft.Control] = [
            ft.Container(
                height=header_h,
                width=item_col_w,
                bgcolor=tokens.table_header,
                padding=ft.Padding.symmetric(horizontal=10),
                alignment=item_align,
                border=_cell_border(is_header=True),
                content=ft.Text(
                    t("grid.item_header"),
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.table_header_text,
                ),
            )
        ]
        for row in schedule.rows:
            pad_start = 10 + (row.indent_level * 12)
            padding = (
                ft.Padding.only(right=pad_start, left=10)
                if self._state.rtl
                else ft.Padding.only(left=pad_start, right=10)
            )
            item_cells.append(
                ft.Container(
                    height=row_h,
                    width=item_col_w,
                    bgcolor=_row_bg(row),
                    padding=padding,
                    alignment=item_align,
                    border=_cell_border(row),
                    content=ft.Text(
                        row.label.get(lang),
                        size=12,
                        weight=(
                            ft.FontWeight.BOLD
                            if (row.is_total or row.is_section_header)
                            else ft.FontWeight.NORMAL
                        ),
                        color=tokens.total_row_text if row.is_total else tokens.text_primary,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                )
            )
        sticky_col = ft.Column(spacing=0, controls=item_cells)

        # 2) Horizontally scrollable period columns
        period_columns: list[ft.Control] = []
        for p_idx, header_text in enumerate(headers):
            col_cells: list[ft.Control] = [
                ft.Container(
                    height=header_h,
                    width=col_w,
                    bgcolor=tokens.table_header,
                    padding=ft.Padding.symmetric(horizontal=8),
                    alignment=ft.Alignment.CENTER,
                    border=_cell_border(is_header=True),
                    content=ft.Text(
                        header_text,
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.table_header_text,
                        text_align=ft.TextAlign.CENTER,
                    ),
                )
            ]
            for row in schedule.rows:
                val = row.values[p_idx] if p_idx < len(row.values) else 0.0
                cell_str = (
                    ""
                    if (row.is_section_header and not row.values)
                    else format_schedule_cell(
                        row.key,
                        val,
                        unit_scale=proj.unit_scale,
                        persian_digits=persian,
                    )
                )
                cell_color = (
                    tokens.negative
                    if val < -1e-9
                    else (tokens.total_row_text if row.is_total else tokens.text_primary)
                )
                col_cells.append(
                    ft.Container(
                        height=row_h,
                        width=col_w,
                        bgcolor=_row_bg(row),
                        padding=ft.Padding.symmetric(horizontal=8),
                        alignment=num_align,
                        border=_cell_border(row),
                        content=ft.Text(
                            cell_str,
                            size=12,
                            weight=ft.FontWeight.BOLD if row.is_total else ft.FontWeight.NORMAL,
                            color=cell_color,
                            max_lines=1,
                            no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    )
                )
            period_columns.append(ft.Column(spacing=0, controls=col_cells))

        # 3) Final Total / Ending column
        total_cells: list[ft.Control] = [
            ft.Container(
                height=header_h,
                width=col_w + 12,
                bgcolor=tokens.table_header,
                padding=ft.Padding.symmetric(horizontal=8),
                alignment=ft.Alignment.CENTER,
                border=_cell_border(is_header=True),
                content=ft.Text(
                    t("results.total_col"),
                    size=11,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.table_header_text,
                    text_align=ft.TextAlign.CENTER,
                ),
            )
        ]
        for row in schedule.rows:
            if row.total is None:
                total_str = ""
                total_color = tokens.text_primary
            else:
                total_str = format_schedule_cell(
                    row.key,
                    row.total,
                    unit_scale=proj.unit_scale,
                    persian_digits=persian,
                )
                total_color = (
                    tokens.negative
                    if row.total < -1e-9
                    else (tokens.total_row_text if row.is_total else tokens.text_primary)
                )
            total_cells.append(
                ft.Container(
                    height=row_h,
                    width=col_w + 12,
                    bgcolor=tokens.total_row_bg if row.is_total else tokens.surface_subtle,
                    padding=ft.Padding.symmetric(horizontal=8),
                    alignment=num_align,
                    border=_cell_border(row),
                    content=ft.Text(
                        total_str,
                        size=12,
                        weight=ft.FontWeight.BOLD if row.is_total else ft.FontWeight.W_600,
                        color=total_color,
                        max_lines=1,
                        no_wrap=True,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                )
            )
        period_columns.append(ft.Column(spacing=0, controls=total_cells))

        return ft.Container(
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            border_radius=8,
            content=ft.Row(
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    sticky_col,
                    ft.Row(
                        spacing=0,
                        scroll=ft.ScrollMode.AUTO,
                        expand=True,
                        controls=period_columns,
                    ),
                ],
            ),
        )

    def update_state(self) -> None:
        """Rebuild the Results workspace controls from `AppState`."""
        t = self._state.i18n.t
        tokens = self._state.tokens
        self.control.bgcolor = tokens.app_bg

        controls: list[ft.Control] = []

        def _recalc(_e: ft.Event[ft.Button] | None = None) -> None:
            self._state.run_calculation(switch_to_results=False)

        # Error / Balance Imbalance banner
        if self._state.calc_state == "error":
            err_msgs: list[str] = []
            if (
                self._state.calc_error_period is not None
                and self._state.calc_error_variance is not None
            ):
                err_msgs.append(
                    t(
                        "results.balance_error_detail",
                        period=self._state.calc_error_period,
                        variance=f"{self._state.calc_error_variance:.6g}",
                    )
                )
            elif self._state.calc_error:
                err_msgs.append(self._state.calc_error)
            controls.append(
                self._banner(
                    icon=ft.Icons.ERROR_OUTLINE,
                    title=t("results.error_banner"),
                    messages=err_msgs,
                    accent_color=tokens.negative,
                    action_label=t("results.recalculate"),
                    on_action=lambda: _recalc(),
                )
            )

        res = self._state.calc_results
        if res is None:
            if self._state.calc_state == "idle":
                controls.append(
                    ft.Container(
                        padding=28,
                        border_radius=10,
                        bgcolor=tokens.surface,
                        border=ft.Border.all(1, tokens.grid_border),
                        content=ft.Row(
                            spacing=24,
                            wrap=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Image(
                                    src=get_logo_asset("wordmark", self._state.theme_mode),
                                    height=145,
                                    fit=ft.BoxFit.CONTAIN,
                                    semantics_label="TOP Logo",
                                ),
                                ft.Column(
                                    spacing=12,
                                    expand=True,
                                    controls=[
                                        ft.Row(
                                            spacing=8,
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.CALCULATE_OUTLINED,
                                                    size=22,
                                                    color=tokens.primary,
                                                ),
                                                ft.Text(
                                                    t("results.idle_title"),
                                                    size=18,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=tokens.text_primary,
                                                ),
                                            ],
                                        ),
                                        ft.Text(
                                            t("results.idle_desc"),
                                            size=13,
                                            color=tokens.text_secondary,
                                        ),
                                        ft.FilledButton(
                                            content=t("results.run_now"),
                                            icon=ft.Icons.PLAY_ARROW,
                                            on_click=_recalc,
                                            style=ft.ButtonStyle(
                                                bgcolor=tokens.action_accent,
                                                color=tokens.on_primary,
                                            ),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )
            self.control.content = ft.Column(
                spacing=14,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                controls=controls,
            )
            return

        # Stale banner
        if self._state.calc_state == "stale":
            controls.append(
                self._banner(
                    icon=ft.Icons.UPDATE,
                    title=t("statusbar.calc_stale"),
                    messages=[t("results.stale_banner")],
                    accent_color=tokens.status_dots.warning,
                    action_label=t("results.recalculate"),
                    on_action=lambda: _recalc(),
                )
            )

        # Liquidity deficit / overdraft warnings banner
        if res.warnings:
            controls.append(
                self._banner(
                    icon=ft.Icons.WARNING_AMBER_ROUNDED,
                    title=t("results.warnings_title"),
                    messages=list(res.warnings),
                    accent_color=tokens.status_dots.warning,
                )
            )

        proj = self._state.project
        ccy = proj.currency.reference_currency
        scale_lbl = t(f"scale.{proj.unit_scale}")

        def _toggle_price(basis_val: str) -> None:
            self._state.set_results_price_basis("current" if basis_val == "current" else "constant")

        def _toggle_analysis(basis_val: str) -> None:
            self._state.set_results_analysis_basis(
                "economic" if basis_val == "economic" else "financial"
            )

        def _pill_btn(label: str, active: bool, on_click: Callable[[], None]) -> ft.Control:
            if active:
                return ft.FilledButton(
                    content=label,
                    on_click=on_click,
                    style=ft.ButtonStyle(
                        bgcolor=tokens.action_accent,
                        color=tokens.on_primary,
                    ),
                )
            return ft.OutlinedButton(content=label, on_click=on_click)

        active_sched_id = (
            self._state.selected_schedule_id
            if self._state.selected_schedule_id in res.schedules
            else next(iter(res.schedules), "total_investment")
        )
        active_schedule = res.schedules.get(active_sched_id)

        async def _copy_schedule(_e: ft.Event[ft.OutlinedButton]) -> None:
            if active_schedule is None:
                return
            tsv = schedule_to_tsv(
                active_schedule,
                project=proj,
                language=self._state.language,
                calendar=self._state.calendar,
                persian_digits=self._state.persian_digits,
                total_header=t("results.total_col"),
            )
            await ft.Clipboard().set(tsv)
            self._state.notify_toast(t("results.copied_tsv"))

        # Header & controls bar (2 neat rows: title+actions, then basis toggles)
        controls.append(
            ft.Container(
                padding=12,
                border_radius=8,
                bgcolor=tokens.surface,
                border=ft.Border.all(1, tokens.grid_border),
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            wrap=True,
                            spacing=10,
                            run_spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Row(
                                    spacing=10,
                                    tight=True,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text(
                                            t("results.title"),
                                            size=17,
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
                                                    ccy=ccy,
                                                    scale=scale_lbl,
                                                ),
                                                size=11,
                                                weight=ft.FontWeight.W_600,
                                                color=tokens.brand_gold_text,
                                            ),
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    spacing=8,
                                    wrap=True,
                                    tight=True,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.OutlinedButton(
                                            content=t("results.copy_tsv"),
                                            icon=ft.Icons.CONTENT_COPY,
                                            on_click=_copy_schedule,
                                        ),
                                        ft.FilledButton(
                                            content=t("results.recalculate"),
                                            icon=ft.Icons.REFRESH,
                                            on_click=_recalc,
                                            style=ft.ButtonStyle(
                                                bgcolor=(
                                                    tokens.brand_gold
                                                    if self._state.theme_mode == "dark"
                                                    else tokens.topbar_bg
                                                ),
                                                color=(
                                                    tokens.on_primary
                                                    if self._state.theme_mode == "dark"
                                                    else "#FCD34D"
                                                ),
                                                side=ft.BorderSide(1.2, tokens.brand_gold),
                                            ),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        ft.Row(
                            spacing=8,
                            wrap=True,
                            run_spacing=6,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    t("results.price_basis.label"),
                                    size=12,
                                    color=tokens.text_secondary,
                                ),
                                _pill_btn(
                                    t("results.price_basis.constant"),
                                    res.price_basis == "constant",
                                    lambda: _toggle_price("constant"),
                                ),
                                _pill_btn(
                                    t("results.price_basis.current"),
                                    res.price_basis == "current",
                                    lambda: _toggle_price("current"),
                                ),
                                ft.Container(width=8),
                                ft.Text(
                                    t("results.analysis_basis.label"),
                                    size=12,
                                    color=tokens.text_secondary,
                                ),
                                _pill_btn(
                                    t("results.analysis_basis.financial"),
                                    self._state.results_analysis_basis == "financial",
                                    lambda: _toggle_analysis("financial"),
                                ),
                                _pill_btn(
                                    t("results.analysis_basis.economic"),
                                    self._state.results_analysis_basis == "economic",
                                    lambda: _toggle_analysis("economic"),
                                ),
                            ],
                        ),
                    ],
                ),
            )
        )

        # KPI Ribbon (fresh instance prevents Flet GlobalKey/index shift on banner changes)
        kpi_ribbon = KPIRibbon(self._state)
        controls.append(kpi_ribbon.control)

        # Schedule tabs bar (11 financial + economic analysis, wrapped so all remain visible)
        tab_buttons: list[ft.Control] = []
        for sched_id in ORDERED_SCHEDULE_IDS:
            if sched_id not in res.schedules:
                continue
            is_active = sched_id == active_sched_id
            is_dark = self._state.theme_mode == "dark"
            tab_buttons.append(
                ft.Container(
                    data=sched_id,
                    ink=True,
                    border_radius=6,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=7),
                    bgcolor=(
                        (tokens.brand_gold_soft if is_dark else tokens.topbar_bg)
                        if is_active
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
                        if is_active
                        else ft.Border.all(1, tokens.grid_border)
                    ),
                    on_click=lambda _e, sid=sched_id: self._state.select_schedule(sid),
                    content=ft.Text(
                        t(f"results.sched.{sched_id}"),
                        size=12,
                        weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL,
                        color=(
                            (tokens.brand_gold if is_dark else tokens.table_header_text)
                            if is_active
                            else tokens.text_primary
                        ),
                    ),
                )
            )
        controls.append(
            ft.Container(
                padding=ft.Padding.symmetric(vertical=4),
                content=ft.Row(
                    spacing=6,
                    run_spacing=6,
                    wrap=True,
                    controls=tab_buttons,
                ),
            )
        )

        # Active schedule table
        if active_schedule is not None:
            controls.append(self._build_schedule_table(active_schedule))
        else:
            controls.append(
                ft.Text(t("results.schedule_missing"), size=13, color=tokens.text_secondary)
            )

        self.control.content = ft.Column(
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            controls=controls,
        )
