"""Spreadsheet-style period data-entry grid with sticky item column, totals, and row tools."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from i18n.manager import format_number, parse_localized_number
from ui.dialogs.paste_tsv_dialog import open_paste_tsv_dialog
from ui.state.app_state import AppState
from ui.state.undo import (
    apply_growth,
    clear_series,
    fill_production_only,
    fill_right,
    format_tsv_rows,
    interpolate_series,
    scale_series,
)


@dataclass(frozen=True, slots=True)
class GridRowSpec:
    """Single row displayed inside `SpreadsheetGrid`."""

    id: str
    label: str
    values: list[float]
    editable: bool = True
    decimals: int = 2
    subtitle: str = ""


class SpreadsheetGrid:
    """COMFAR-style period grid with pinned item column, sticky total row, and row tools."""

    def __init__(
        self,
        state: AppState,
        *,
        page: ft.Page,
        on_cell_change: Callable[[str, int, float], None],
        on_row_replace: Callable[[str, list[float]], None],
        on_select_row: Callable[[str], None] | None = None,
    ) -> None:
        self._state = state
        self._page = page
        self._on_cell_change = on_cell_change
        self._on_row_replace = on_row_replace
        self._on_select_row = on_select_row

        self._rows: list[GridRowSpec] = []
        self._headers: list[str] = []
        self._selected_row_id: str | None = None
        self._show_total: bool = True

        self._growth_field = ft.TextField(
            value="5",
            width=64,
            height=32,
            dense=True,
            text_size=12,
            text_align=ft.TextAlign.END,
            content_padding=ft.Padding.symmetric(horizontal=6, vertical=4),
        )
        self._scale_field = ft.TextField(
            value="1.1",
            width=64,
            height=32,
            dense=True,
            text_size=12,
            text_align=ft.TextAlign.END,
            content_padding=ft.Padding.symmetric(horizontal=6, vertical=4),
        )
        self._toolbar = ft.Row(
            spacing=6,
            run_spacing=6,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._grid_host = ft.Container()
        self.control = ft.Column(
            spacing=8,
            controls=[
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                    border_radius=6,
                    content=self._toolbar,
                ),
                self._grid_host,
            ],
        )

    def set_data(
        self,
        *,
        headers: list[str],
        rows: list[GridRowSpec],
        selected_row_id: str | None = None,
        show_total: bool = True,
    ) -> None:
        """Bind grid headers/rows and rebuild controls."""
        self._headers = headers
        self._rows = rows
        self._show_total = show_total
        if selected_row_id and any(r.id == selected_row_id for r in rows):
            self._selected_row_id = selected_row_id
        elif rows and (
            self._selected_row_id is None or not any(r.id == self._selected_row_id for r in rows)
        ):
            self._selected_row_id = rows[0].id
        self.update_state()

    def _active_editable_row(self) -> GridRowSpec | None:
        for row in self._rows:
            if row.id == self._selected_row_id and row.editable:
                return row
        for row in self._rows:
            if row.editable:
                return row
        return None

    def _handle_fill_right(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        row = self._active_editable_row()
        if row is not None:
            # Find first non-zero index as seed, or index 0
            seed_idx = next((i for i, val in enumerate(row.values) if abs(val) > 1e-12), 0)
            self._on_row_replace(row.id, fill_right(row.values, seed_idx))

    def _handle_fill_prod(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        row = self._active_editable_row()
        if row is not None:
            n_c = self._state.project.horizon.construction_periods
            self._on_row_replace(row.id, fill_production_only(row.values, n_c))

    def _handle_growth(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        row = self._active_editable_row()
        if row is None:
            return
        try:
            rate = parse_localized_number(self._growth_field.value or "0") / 100.0
        except ValueError:
            return
        seed_idx = next((i for i, val in enumerate(row.values) if abs(val) > 1e-12), 0)
        self._on_row_replace(row.id, apply_growth(row.values, seed_idx, rate))

    def _handle_interpolate(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        row = self._active_editable_row()
        if row is not None and len(row.values) >= 2:
            self._on_row_replace(row.id, interpolate_series(row.values, 0, len(row.values) - 1))

    def _handle_scale(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        row = self._active_editable_row()
        if row is None:
            return
        try:
            factor = parse_localized_number(self._scale_field.value or "1")
        except ValueError:
            return
        self._on_row_replace(row.id, scale_series(row.values, factor))

    def _handle_clear(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        row = self._active_editable_row()
        if row is not None:
            self._on_row_replace(row.id, clear_series(len(row.values)))

    def _handle_paste_tsv(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        editable_rows = [r for r in self._rows if r.editable]
        if not editable_rows:
            return
        start_idx = next(
            (i for i, r in enumerate(editable_rows) if r.id == self._selected_row_id),
            0,
        )

        def _apply_matrix(matrix: list[list[float]]) -> None:
            for offset, row_vals in enumerate(matrix):
                target_idx = start_idx + offset
                if target_idx >= len(editable_rows):
                    break
                target = editable_rows[target_idx]
                updated = list(target.values)
                for col_idx, val in enumerate(row_vals):
                    if col_idx < len(updated):
                        updated[col_idx] = val
                self._on_row_replace(target.id, updated)

        open_paste_tsv_dialog(self._page, self._state, on_apply=_apply_matrix)

    async def _handle_copy_tsv(self, _e: ft.Event[ft.OutlinedButton]) -> None:
        matrix = [row.values for row in self._rows]
        tsv = format_tsv_rows(matrix, persian_digits=self._state.persian_digits)
        await ft.Clipboard().set(tsv)
        self._state.notify_toast(self._state.i18n.t("grid.copied_tsv"))

    def update_state(self) -> None:
        """Rebuild toolbar and grid layout from current rows, theme tokens, and locale."""
        t = self._state.i18n.t
        tokens = self._state.tokens
        persian = self._state.persian_digits

        toolbar_card = self.control.controls[0]
        assert isinstance(toolbar_card, ft.Container)
        toolbar_card.bgcolor = tokens.surface
        toolbar_card.border = ft.Border.all(1, tokens.grid_border)

        self._growth_field.border_color = tokens.grid_border
        self._growth_field.color = tokens.text_primary
        self._scale_field.border_color = tokens.grid_border
        self._scale_field.color = tokens.text_primary

        tool_btn_style = ft.ButtonStyle(
            padding=ft.Padding.symmetric(horizontal=10, vertical=0),
            visual_density=ft.VisualDensity.COMPACT,
            text_style=ft.TextStyle(size=12, weight=ft.FontWeight.W_500),
        )
        has_editable = self._active_editable_row() is not None
        self._toolbar.controls = [
            ft.OutlinedButton(
                content=t("grid.fill_right"),
                on_click=self._handle_fill_right,
                disabled=not has_editable,
                style=tool_btn_style,
            ),
            ft.OutlinedButton(
                content=t("grid.fill_prod"),
                on_click=self._handle_fill_prod,
                disabled=not has_editable,
                style=tool_btn_style,
            ),
            ft.Row(
                spacing=4,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._growth_field,
                    ft.OutlinedButton(
                        content=t("grid.growth_pct"),
                        on_click=self._handle_growth,
                        disabled=not has_editable,
                        style=tool_btn_style,
                    ),
                ],
            ),
            ft.OutlinedButton(
                content=t("grid.interpolate"),
                on_click=self._handle_interpolate,
                disabled=not has_editable,
                style=tool_btn_style,
            ),
            ft.Row(
                spacing=4,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._scale_field,
                    ft.OutlinedButton(
                        content=t("grid.scale"),
                        on_click=self._handle_scale,
                        disabled=not has_editable,
                        style=tool_btn_style,
                    ),
                ],
            ),
            ft.OutlinedButton(
                content=t("grid.clear"),
                on_click=self._handle_clear,
                disabled=not has_editable,
                style=tool_btn_style,
            ),
            ft.OutlinedButton(
                content=t("grid.paste_tsv"),
                icon=ft.Icons.CONTENT_PASTE,
                on_click=self._handle_paste_tsv,
                disabled=not has_editable,
                style=tool_btn_style,
            ),
            ft.OutlinedButton(
                content=t("grid.copy_tsv"),
                icon=ft.Icons.CONTENT_COPY,
                on_click=self._handle_copy_tsv,
                disabled=not self._rows,
                style=tool_btn_style,
            ),
        ]

        if not self._rows:
            self._grid_host.bgcolor = tokens.surface
            self._grid_host.border = ft.Border.all(1, tokens.grid_border)
            self._grid_host.border_radius = 6
            self._grid_host.padding = 20
            self._grid_host.content = ft.Text(
                t("grid.empty"),
                size=13,
                color=tokens.text_secondary,
            )
            return

        row_h = 42
        col_w = 112
        item_col_w = 220

        item_align = ft.Alignment.CENTER_LEFT if not self._state.rtl else ft.Alignment.CENTER_RIGHT
        header_border = ft.Border(
            bottom=ft.BorderSide(2, tokens.brand_gold),
            top=ft.BorderSide(0.5, tokens.grid_border),
            left=ft.BorderSide(0.5, tokens.grid_border),
            right=ft.BorderSide(0.5, tokens.grid_border),
        )

        # Sticky item column (header + rows + total)
        item_cells: list[ft.Control] = [
            ft.Container(
                height=row_h,
                width=item_col_w,
                bgcolor=tokens.table_header,
                padding=ft.Padding.symmetric(horizontal=10),
                alignment=item_align,
                border=header_border,
                content=ft.Text(
                    t("grid.item_header"),
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.table_header_text,
                ),
            )
        ]

        for spec in self._rows:
            is_selected = spec.id == self._selected_row_id

            def _select(_e: ft.Event[ft.Container], rid: str = spec.id) -> None:
                self._selected_row_id = rid
                if self._on_select_row is not None:
                    self._on_select_row(rid)
                else:
                    self.update_state()
                    self._page.update()

            item_cells.append(
                ft.Container(
                    height=row_h,
                    width=item_col_w,
                    ink=True,
                    on_click=_select,
                    bgcolor=tokens.selected_bg if is_selected else tokens.surface,
                    padding=ft.Padding.symmetric(horizontal=10),
                    alignment=ft.Alignment.CENTER_LEFT
                    if not self._state.rtl
                    else ft.Alignment.CENTER_RIGHT,
                    border=ft.Border.all(0.5, tokens.grid_border),
                    content=ft.Column(
                        spacing=1,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                spec.label,
                                size=12,
                                weight=(
                                    ft.FontWeight.W_600 if is_selected else ft.FontWeight.NORMAL
                                ),
                                color=tokens.text_primary,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                spec.subtitle,
                                size=10,
                                color=tokens.text_secondary,
                                visible=bool(spec.subtitle),
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    ),
                )
            )

        if self._show_total:
            item_cells.append(
                ft.Container(
                    height=row_h,
                    width=item_col_w,
                    bgcolor=tokens.total_row_bg,
                    padding=ft.Padding.symmetric(horizontal=10),
                    alignment=ft.Alignment.CENTER_LEFT
                    if not self._state.rtl
                    else ft.Alignment.CENTER_RIGHT,
                    border=ft.Border.all(0.5, tokens.grid_border),
                    content=ft.Text(
                        t("grid.total_row"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.total_row_text,
                    ),
                )
            )

        sticky_col = ft.Column(spacing=0, controls=item_cells)

        # Scrollable period columns + final Row Total column
        n_periods = len(self._headers)
        period_columns: list[ft.Control] = []

        for p_idx, header_text in enumerate(self._headers):
            col_cells: list[ft.Control] = [
                ft.Container(
                    height=row_h,
                    width=col_w,
                    bgcolor=tokens.table_header,
                    padding=ft.Padding.symmetric(horizontal=8),
                    alignment=ft.Alignment.CENTER,
                    border=header_border,
                    content=ft.Text(
                        header_text,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.table_header_text,
                    ),
                )
            ]

            col_sum = 0.0
            for spec in self._rows:
                val = spec.values[p_idx] if p_idx < len(spec.values) else 0.0
                col_sum += val
                is_selected = spec.id == self._selected_row_id
                display = format_number(
                    val,
                    decimals=spec.decimals,
                    persian_digits=persian,
                    accounting_negative=not spec.editable,
                )

                if spec.editable:

                    def _commit(
                        event: ft.Event[ft.TextField],
                        rid: str = spec.id,
                        p_i: int = p_idx,
                        prev_val: float = val,
                        row_decimals: int = spec.decimals,
                    ) -> None:
                        raw_str = (event.control.value or "").strip()
                        try:
                            parsed = 0.0 if raw_str == "" else parse_localized_number(raw_str)
                        except ValueError:
                            event.control.value = format_number(
                                prev_val,
                                decimals=row_decimals,
                                persian_digits=persian,
                                accounting_negative=False,
                            )
                            self._page.update()
                            return
                        if abs(parsed - prev_val) > 1e-12:
                            self._on_cell_change(rid, p_i, parsed)

                    cell_widget: ft.Control = ft.TextField(
                        value=display,
                        border=ft.InputBorder.NONE,
                        dense=True,
                        text_size=12,
                        text_align=ft.TextAlign.END,
                        color=tokens.negative if val < 0 else tokens.text_primary,
                        content_padding=ft.Padding.symmetric(horizontal=6, vertical=6),
                        on_submit=_commit,
                        on_blur=_commit,
                    )
                else:
                    cell_widget = ft.Text(
                        display,
                        size=12,
                        text_align=ft.TextAlign.END,
                        color=tokens.negative if val < 0 else tokens.text_secondary,
                    )

                col_cells.append(
                    ft.Container(
                        height=row_h,
                        width=col_w,
                        bgcolor=tokens.selected_bg if is_selected else tokens.surface,
                        padding=ft.Padding.symmetric(horizontal=4),
                        alignment=ft.Alignment.CENTER_RIGHT,
                        border=ft.Border.all(0.5, tokens.grid_border),
                        content=cell_widget,
                    )
                )

            if self._show_total:
                total_fmt = format_number(
                    col_sum,
                    decimals=self._rows[0].decimals if self._rows else 2,
                    persian_digits=persian,
                    accounting_negative=True,
                )
                col_cells.append(
                    ft.Container(
                        height=row_h,
                        width=col_w,
                        bgcolor=tokens.total_row_bg,
                        padding=ft.Padding.symmetric(horizontal=8),
                        alignment=ft.Alignment.CENTER_RIGHT,
                        border=ft.Border.all(0.5, tokens.grid_border),
                        content=ft.Text(
                            total_fmt,
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.negative if col_sum < 0 else tokens.total_row_text,
                        ),
                    )
                )
            period_columns.append(ft.Column(spacing=0, controls=col_cells))

        # Row-sum column at the end of scrollable area
        sum_cells: list[ft.Control] = [
            ft.Container(
                height=row_h,
                width=col_w,
                bgcolor=tokens.table_header,
                padding=ft.Padding.symmetric(horizontal=8),
                alignment=ft.Alignment.CENTER,
                border=header_border,
                content=ft.Text(
                    t("grid.row_total"),
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.table_header_text,
                ),
            )
        ]
        grand_total = 0.0
        for spec in self._rows:
            row_total = sum(spec.values[:n_periods])
            grand_total += row_total
            sum_cells.append(
                ft.Container(
                    height=row_h,
                    width=col_w,
                    bgcolor=tokens.surface_subtle,
                    padding=ft.Padding.symmetric(horizontal=8),
                    alignment=ft.Alignment.CENTER_RIGHT,
                    border=ft.Border.all(0.5, tokens.grid_border),
                    content=ft.Text(
                        format_number(
                            row_total,
                            decimals=spec.decimals,
                            persian_digits=persian,
                            accounting_negative=True,
                        ),
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color=tokens.negative if row_total < 0 else tokens.text_primary,
                    ),
                )
            )
        if self._show_total:
            sum_cells.append(
                ft.Container(
                    height=row_h,
                    width=col_w,
                    bgcolor=tokens.total_row_bg,
                    padding=ft.Padding.symmetric(horizontal=8),
                    alignment=ft.Alignment.CENTER_RIGHT,
                    border=ft.Border.all(0.5, tokens.grid_border),
                    content=ft.Text(
                        format_number(
                            grand_total,
                            decimals=self._rows[0].decimals if self._rows else 2,
                            persian_digits=persian,
                            accounting_negative=True,
                        ),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.negative if grand_total < 0 else tokens.total_row_text,
                    ),
                )
            )
        period_columns.append(ft.Column(spacing=0, controls=sum_cells))

        self._grid_host.bgcolor = tokens.surface
        self._grid_host.border = ft.Border.all(1, tokens.grid_border)
        self._grid_host.border_radius = 6
        self._grid_host.padding = 0
        self._grid_host.content = ft.Row(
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
        )
