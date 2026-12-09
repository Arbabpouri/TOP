"""Data input views for CapEx, Sales, OpEx, Working Capital, Financing, and Scenarios."""

from __future__ import annotations

from typing import cast

import flet as ft

from core.domain import (
    BilingualText,
    DirectDriver,
    DriverType,
    FormulaDriver,
    LoanFacility,
    NodeGroup,
    PercentageDriver,
    Project,
    ScenarioConfig,
    UnitDriver,
    WorkingCapitalBase,
    WorkingCapitalItem,
    WorkingCapitalSide,
)
from core.engine.drivers import resolve_all_drivers
from i18n.manager import format_period_year, parse_localized_number
from ui.components.node_inspector import NodeInspector
from ui.components.spreadsheet_grid import GridRowSpec, SpreadsheetGrid
from ui.dialogs.custom_node_dialog import open_custom_node_dialog
from ui.dialogs.loan_wizard_dialog import open_loan_wizard_dialog
from ui.state.app_state import AppState
from ui.state.undo import slugify_node_id


class DataInputView:
    """Interactive data-entry workspace for analytical modules."""

    def __init__(self, state: AppState, *, page: ft.Page) -> None:
        self._state = state
        self._page = page
        self._header_row = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._extra_panel = ft.Column(spacing=12)
        self._grid = self._new_grid()
        self._inspector = NodeInspector(state)
        self._body = ft.Column(
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        self.control = ft.Container(
            expand=True,
            padding=20,
            content=self._body,
        )
        self.update_state()

    def _new_grid(self) -> SpreadsheetGrid:
        return SpreadsheetGrid(
            self._state,
            page=self._page,
            on_cell_change=self._handle_cell_change,
            on_row_replace=self._handle_row_replace,
            on_select_row=self._handle_select_row,
        )

    def _period_headers(self) -> list[str]:
        proj = self._state.project
        cal = self._state.calendar
        persian = self._state.persian_digits
        headers: list[str] = []
        for idx in range(proj.horizon.total_periods):
            code = proj.horizon.period_code(idx + 1)
            yr = format_period_year(
                proj.horizon.start_year + idx,
                calendar=cal,
                persian_digits=persian,
            )
            headers.append(f"{code}\n{yr}")
        return headers

    def _handle_select_row(self, row_id: str) -> None:
        self._state.select_item(row_id)

    def _handle_cell_change(self, row_id: str, p_idx: int, value: float) -> None:
        mod = self._state.selected_node_id
        period = p_idx + 1

        if mod == "financing" and row_id == "equity_contributions":
            self._state.mutate_project(
                lambda p: self._set_equity_period(p, period, max(0.0, value)),
                label="Edit equity contribution",
            )
            return

        if mod in ("capex", "sales", "opex"):

            def _apply(proj: Project) -> Project:
                collection = (
                    proj.capex
                    if mod == "capex"
                    else (proj.revenues if mod == "sales" else proj.opex)
                )
                for item in collection:
                    if item.id != row_id:
                        continue
                    drv = item.driver
                    if isinstance(drv, DirectDriver):
                        drv.values[period] = max(0.0, value)
                    elif isinstance(drv, UnitDriver):
                        drv.quantities[period] = max(0.0, value)
                    elif isinstance(drv, PercentageDriver):
                        drv.ratio_by_period[period] = max(0.0, value / 100.0)
                    elif isinstance(drv, FormulaDriver):
                        drv.factor_a.values_by_period[period] = max(0.0, value)
                return proj

            self._state.mutate_project(_apply, label=f"Edit {row_id} P{period}")

    def _handle_row_replace(self, row_id: str, values: list[float]) -> None:
        mod = self._state.selected_node_id
        if mod == "financing" and row_id == "equity_contributions":

            def _apply_eq(proj: Project) -> Project:
                proj.financing.equity.contributions_by_period = {
                    idx + 1: max(0.0, v) for idx, v in enumerate(values) if v > 0
                }
                return proj

            self._state.mutate_project(_apply_eq, label="Update equity row")
            return

        if mod in ("capex", "sales", "opex"):

            def _apply_row(proj: Project) -> Project:
                collection = (
                    proj.capex
                    if mod == "capex"
                    else (proj.revenues if mod == "sales" else proj.opex)
                )
                for item in collection:
                    if item.id != row_id:
                        continue
                    drv = item.driver
                    if isinstance(drv, DirectDriver):
                        drv.values = {
                            idx + 1: max(0.0, v) for idx, v in enumerate(values) if v != 0
                        }
                    elif isinstance(drv, UnitDriver):
                        drv.quantities = {
                            idx + 1: max(0.0, v) for idx, v in enumerate(values) if v != 0
                        }
                    elif isinstance(drv, PercentageDriver):
                        drv.ratio_by_period = {
                            idx + 1: max(0.0, v / 100.0) for idx, v in enumerate(values)
                        }
                    elif isinstance(drv, FormulaDriver):
                        drv.factor_a.values_by_period = {
                            idx + 1: max(0.0, v) for idx, v in enumerate(values)
                        }
                return proj

            self._state.mutate_project(_apply_row, label=f"Row tool on {row_id}")

    @staticmethod
    def _set_equity_period(proj: Project, period: int, value: float) -> Project:
        if value <= 0:
            proj.financing.equity.contributions_by_period.pop(period, None)
        else:
            proj.financing.equity.contributions_by_period[period] = value
        return proj

    def _open_add_item_dialog(self, group: NodeGroup) -> None:
        def _submit(
            label: BilingualText,
            grp: NodeGroup,
            is_sub: bool,
            drv_type: DriverType,
        ) -> None:
            self._state.add_analytical_node(
                parent_id=None,
                label=label,
                group=grp,
                is_group=is_sub,
                driver=(
                    DirectDriver()
                    if drv_type == "direct"
                    else UnitDriver()
                    if drv_type == "unit"
                    else (
                        PercentageDriver(base_ref="capex.total", ratio=0.05)
                        if drv_type == "percent"
                        else None
                    )
                ),
            )

        open_custom_node_dialog(
            self._page,
            self._state,
            mode="add",
            default_group=group,
            on_submit_add=_submit,
        )

    def _build_capex_sales_opex(self, mod: str) -> None:
        t = self._state.i18n.t
        proj = self._state.project
        lang = self._state.language
        total_periods = proj.horizon.total_periods
        resolved = resolve_all_drivers(proj)

        group: NodeGroup = "capex" if mod == "capex" else ("revenue" if mod == "sales" else "opex")
        items = proj.capex if mod == "capex" else (proj.revenues if mod == "sales" else proj.opex)
        resolved_map = (
            resolved.capex
            if mod == "capex"
            else (resolved.revenues if mod == "sales" else resolved.opex)
        )

        self._header_row.controls = [
            ft.Text(
                t(f"nav.node.{mod}"),
                size=18,
                weight=ft.FontWeight.BOLD,
                color=self._state.tokens.text_primary,
            ),
            ft.FilledButton(
                content=t("node.add_item"),
                icon=ft.Icons.ADD,
                on_click=lambda _e: self._open_add_item_dialog(group),
                style=ft.ButtonStyle(
                    bgcolor=self._state.tokens.action_accent,
                    color=self._state.tokens.on_primary,
                ),
            ),
        ]
        self._extra_panel.controls = []

        rows: list[GridRowSpec] = []
        for item in items:
            drv = item.driver
            if isinstance(drv, DirectDriver):
                vals = [drv.values.get(idx + 1, 0.0) for idx in range(total_periods)]
                sub = f"{t('driver.direct')} · {item.currency}"
                decimals = 2
            elif isinstance(drv, UnitDriver):
                vals = [drv.quantities.get(idx + 1, 0.0) for idx in range(total_periods)]
                sub = f"{t('driver.unit')} ({drv.unit_label.get(lang)} @ {drv.unit_price:g})"
                decimals = 2
            elif isinstance(drv, PercentageDriver):
                vals = [
                    drv.ratio_by_period.get(idx + 1, drv.ratio) * 100.0
                    for idx in range(total_periods)
                ]
                sub = f"{t('driver.percent')} ({drv.base_ref} %)"
                decimals = 2
            else:
                vals = [drv.factor_a.value_for_period(idx + 1) for idx in range(total_periods)]
                sub = f"{t('driver.formula')} ({drv.factor_a.label.get(lang)})"
                decimals = 2

            rows.append(
                GridRowSpec(
                    id=item.id,
                    label=item.label.get(lang),
                    subtitle=sub,
                    values=vals,
                    editable=item.enabled,
                    decimals=decimals,
                )
            )

        # Also add a read-only resolved reference-currency total row if multi-mode items exist
        if items:
            resolved_totals = [
                sum(resolved_map[item.id][idx] for item in items if item.id in resolved_map)
                for idx in range(total_periods)
            ]
            rows.append(
                GridRowSpec(
                    id="__resolved_total__",
                    label=t("grid.resolved_ref_total", ccy=proj.currency.reference_currency),
                    values=resolved_totals,
                    editable=False,
                    decimals=2,
                )
            )

        self._grid = self._new_grid()
        self._grid.set_data(
            headers=self._period_headers(),
            rows=rows,
            selected_row_id=self._state.selected_item_id,
            show_total=False,
        )
        self._inspector.update_state()
        body_controls: list[ft.Control] = [self._header_row, self._grid.control]
        if self._inspector.control.visible:
            body_controls.append(self._inspector.control)
        self._body.controls = body_controls

    def _build_working_capital(self) -> None:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        lang = self._state.language

        self._header_row.controls = [
            ft.Text(
                t("nav.node.working_capital"),
                size=18,
                weight=ft.FontWeight.BOLD,
                color=tokens.text_primary,
            ),
            ft.Switch(
                label=t("wc.recover_at_end"),
                value=proj.working_capital.recover_at_horizon_end,
                on_change=lambda e: self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={
                            "working_capital": p.working_capital.model_copy(
                                update={"recover_at_horizon_end": bool(e.control.value)}
                            )
                        }
                    ),
                    label="Toggle NWC recovery",
                ),
            ),
        ]

        new_label = ft.TextField(
            label=t("wc.new_item_label"),
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        new_side = ft.Dropdown(
            label=t("wc.side"),
            value="asset",
            options=[
                ft.DropdownOption(key="asset", text=t("wc.side.asset")),
                ft.DropdownOption(key="liability", text=t("wc.side.liability")),
            ],
        )
        new_mdc = ft.TextField(
            label=t("wc.mdc_days"),
            value="30",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        new_base = ft.Dropdown(
            label=t("wc.base_flow"),
            value="operating_costs",
            options=[
                ft.DropdownOption(key=k, text=t(f"wc.base.{k}"))
                for k in (
                    "raw_materials",
                    "operating_costs",
                    "sales_revenue",
                    "production_costs",
                    "cash_opex",
                )
            ],
        )

        def _add_wc(_e: ft.Event[ft.Button]) -> None:
            title = (new_label.value or "").strip() or "Working Capital Line"
            try:
                mdc = max(0.0, min(360.0, parse_localized_number(new_mdc.value or "0")))
            except ValueError:
                return
            existing_ids = {item.id for item in proj.working_capital.items}
            wc_id = slugify_node_id(title, existing_ids, prefix="wc")
            item = WorkingCapitalItem(
                id=wc_id,
                label=BilingualText(en=title, fa=title),
                side=cast(WorkingCapitalSide, new_side.value or "asset"),
                mdc=mdc,
                base_flow=cast(WorkingCapitalBase, new_base.value or "operating_costs"),
            )

            def _apply(p: Project) -> Project:
                p.working_capital.items.append(item)
                return p

            self._state.mutate_project(_apply, label=f"Add WC {wc_id}")

        cards: list[ft.Control] = [
            ft.Container(
                padding=14,
                border_radius=8,
                bgcolor=tokens.surface,
                border=ft.Border.all(1, tokens.grid_border),
                content=ft.ResponsiveRow(
                    spacing=8,
                    run_spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(col={"xs": 12, "sm": 4}, content=new_label),
                        ft.Container(col={"xs": 6, "sm": 2}, content=new_side),
                        ft.Container(col={"xs": 6, "sm": 2}, content=new_mdc),
                        ft.Container(col={"xs": 8, "sm": 3}, content=new_base),
                        ft.Container(
                            col={"xs": 4, "sm": 1},
                            content=ft.FilledButton(
                                content=t("common.add"),
                                on_click=_add_wc,
                                style=ft.ButtonStyle(
                                    bgcolor=tokens.action_accent,
                                    color=tokens.on_primary,
                                ),
                            ),
                        ),
                    ],
                ),
            )
        ]

        for wc_item in proj.working_capital.items:

            def _update_mdc(
                e: ft.Event[ft.TextField],
                wid: str = wc_item.id,
            ) -> None:
                try:
                    mdc_val = max(0.0, min(360.0, parse_localized_number(e.control.value or "0")))
                except ValueError:
                    return

                def _apply_mdc(p: Project) -> Project:
                    for it in p.working_capital.items:
                        if it.id == wid:
                            it.mdc = mdc_val
                    return p

                self._state.mutate_project(_apply_mdc, label=f"Edit WC MDC {wid}")

            def _delete_wc(_e: ft.Event[ft.IconButton], wid: str = wc_item.id) -> None:
                self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={
                            "working_capital": p.working_capital.model_copy(
                                update={
                                    "items": [i for i in p.working_capital.items if i.id != wid]
                                }
                            )
                        }
                    ),
                    label=f"Delete WC {wid}",
                )

            cards.append(
                ft.Container(
                    padding=12,
                    border_radius=8,
                    bgcolor=tokens.surface,
                    border=ft.Border.all(1, tokens.grid_border),
                    content=ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(
                                        wc_item.label.get(lang),
                                        size=13,
                                        weight=ft.FontWeight.W_600,
                                        color=tokens.text_primary,
                                    ),
                                    ft.Text(
                                        f"{t(f'wc.side.{wc_item.side}')} · "
                                        f"{t(f'wc.base.{wc_item.base_flow}')} · "
                                        f"CoT = {wc_item.coefficient_of_turnover:.2f}",
                                        size=11,
                                        color=tokens.text_secondary,
                                    ),
                                ],
                            ),
                            ft.TextField(
                                label=t("wc.mdc_days"),
                                value=f"{wc_item.mdc:g}",
                                width=110,
                                dense=True,
                                color=tokens.text_primary,
                                border_color=tokens.grid_border,
                                on_submit=_update_mdc,
                                on_blur=_update_mdc,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color=tokens.negative,
                                on_click=_delete_wc,
                            ),
                        ],
                    ),
                )
            )

        self._extra_panel.controls = cards
        self._body.controls = [self._header_row, self._extra_panel]

    def _build_financing(self) -> None:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        lang = self._state.language

        def _open_new_loan(_e: ft.Event[ft.Button]) -> None:
            def _save_loan(loan: LoanFacility) -> None:
                def _apply(p: Project) -> Project:
                    p.financing.loans.append(loan)
                    return p

                self._state.mutate_project(_apply, label=f"Add loan {loan.id}")

            open_loan_wizard_dialog(self._page, self._state, on_save=_save_loan)

        self._header_row.controls = [
            ft.Text(
                t("nav.node.financing"),
                size=18,
                weight=ft.FontWeight.BOLD,
                color=tokens.text_primary,
            ),
            ft.FilledButton(
                content=t("dialog.loan.add_title"),
                icon=ft.Icons.ADD,
                on_click=_open_new_loan,
                style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
            ),
        ]

        init_cash = ft.TextField(
            label=t("financing.initial_cash"),
            value=f"{proj.financing.equity.initial_cash:g}",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "financing": p.financing.model_copy(
                            update={
                                "equity": p.financing.equity.model_copy(
                                    update={
                                        "initial_cash": max(
                                            0.0, parse_localized_number(e.control.value or "0")
                                        )
                                    }
                                )
                            }
                        )
                    }
                ),
                label="Edit initial cash",
            ),
        )
        od_rate = ft.TextField(
            label=t("financing.od_rate_pct"),
            value=f"{proj.financing.overdraft_interest_rate * 100.0:g}",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "financing": p.financing.model_copy(
                            update={
                                "overdraft_interest_rate": max(
                                    0.0, parse_localized_number(e.control.value or "0") / 100.0
                                )
                            }
                        )
                    }
                ),
                label="Edit OD rate",
            ),
        )
        min_cash = ft.TextField(
            label=t("financing.min_cash"),
            value=f"{proj.financing.minimum_cash_balance:g}",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "financing": p.financing.model_copy(
                            update={
                                "minimum_cash_balance": max(
                                    0.0, parse_localized_number(e.control.value or "0")
                                )
                            }
                        )
                    }
                ),
                label="Edit min cash",
            ),
        )

        loan_cards: list[ft.Control] = [
            ft.Container(
                padding=14,
                border_radius=8,
                bgcolor=tokens.surface,
                border=ft.Border.all(1, tokens.grid_border),
                content=ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(col={"xs": 12, "sm": 4}, content=init_cash),
                        ft.Container(col={"xs": 12, "sm": 4}, content=od_rate),
                        ft.Container(col={"xs": 12, "sm": 4}, content=min_cash),
                    ],
                ),
            )
        ]

        for loan in proj.financing.loans:

            def _edit_loan(_e: ft.Event[ft.IconButton], target: LoanFacility = loan) -> None:
                def _save_edited(updated: LoanFacility) -> None:
                    self._state.mutate_project(
                        lambda p: p.model_copy(
                            update={
                                "financing": p.financing.model_copy(
                                    update={
                                        "loans": [
                                            updated if x.id == updated.id else x
                                            for x in p.financing.loans
                                        ]
                                    }
                                )
                            }
                        ),
                        label=f"Edit loan {updated.id}",
                    )

                open_loan_wizard_dialog(
                    self._page,
                    self._state,
                    existing=target,
                    on_save=_save_edited,
                )

            def _delete_loan(_e: ft.Event[ft.IconButton], lid: str = loan.id) -> None:
                self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={
                            "financing": p.financing.model_copy(
                                update={"loans": [x for x in p.financing.loans if x.id != lid]}
                            )
                        }
                    ),
                    label=f"Delete loan {lid}",
                )

            loan_cards.append(
                ft.Container(
                    padding=12,
                    border_radius=8,
                    bgcolor=tokens.surface,
                    border=ft.Border.all(1, tokens.grid_border),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(
                                        loan.label.get(lang),
                                        size=13,
                                        weight=ft.FontWeight.W_600,
                                        color=tokens.text_primary,
                                    ),
                                    ft.Text(
                                        f"{loan.principal:,.0f} {loan.currency} · "
                                        f"{loan.interest_rate * 100:.2f}% · "
                                        f"{t(f'loan.repay.{loan.repayment_type}')} · "
                                        f"{t(f'loan.idc.{loan.idc_mode}')}",
                                        size=11,
                                        color=tokens.text_secondary,
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=4,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT_OUTLINED,
                                        icon_color=tokens.primary,
                                        on_click=_edit_loan,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        icon_color=tokens.negative,
                                        on_click=_delete_loan,
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
            )

        self._extra_panel.controls = loan_cards

        eq_values = [
            proj.financing.equity.contributions_by_period.get(idx + 1, 0.0)
            for idx in range(proj.horizon.total_periods)
        ]
        self._grid = self._new_grid()
        self._grid.set_data(
            headers=self._period_headers(),
            rows=[
                GridRowSpec(
                    id="equity_contributions",
                    label=t("financing.equity_contributions"),
                    values=eq_values,
                    editable=True,
                    decimals=2,
                )
            ],
            show_total=True,
        )
        self._body.controls = [self._header_row, self._extra_panel, self._grid.control]

    def _build_scenarios(self) -> None:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project
        lang = self._state.language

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

        def _add_scenario(_e: ft.Event[ft.Button]) -> None:
            title = (name_field.value or "").strip() or "Scenario"
            try:
                p_m = max(0.01, parse_localized_number(price_field.value or "1"))
                v_m = max(0.01, parse_localized_number(vol_field.value or "1"))
                c_m = max(0.01, parse_localized_number(capex_field.value or "1"))
                o_m = max(0.01, parse_localized_number(opex_field.value or "1"))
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
            )
            self._state.mutate_project(
                lambda p: p.model_copy(update={"scenarios": [*p.scenarios, scen]}),
                label=f"Add scenario {sid}",
            )

        self._header_row.controls = [
            ft.Text(
                t("nav.node.scenarios"),
                size=18,
                weight=ft.FontWeight.BOLD,
                color=tokens.text_primary,
            )
        ]

        cards: list[ft.Control] = [
            ft.Container(
                padding=14,
                border_radius=8,
                bgcolor=tokens.surface,
                border=ft.Border.all(1, tokens.grid_border),
                content=ft.ResponsiveRow(
                    spacing=8,
                    run_spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(col={"xs": 12, "sm": 3}, content=name_field),
                        ft.Container(col={"xs": 6, "sm": 2}, content=price_field),
                        ft.Container(col={"xs": 6, "sm": 2}, content=vol_field),
                        ft.Container(col={"xs": 6, "sm": 2}, content=capex_field),
                        ft.Container(col={"xs": 6, "sm": 2}, content=opex_field),
                        ft.Container(
                            col={"xs": 12, "sm": 1},
                            content=ft.FilledButton(
                                content=t("common.add"),
                                on_click=_add_scenario,
                                style=ft.ButtonStyle(
                                    bgcolor=tokens.action_accent,
                                    color=tokens.on_primary,
                                ),
                            ),
                        ),
                    ],
                ),
            )
        ]

        for scen in proj.scenarios:

            def _del_scen(_e: ft.Event[ft.IconButton], sid: str = scen.id) -> None:
                self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={"scenarios": [s for s in p.scenarios if s.id != sid]}
                    ),
                    label=f"Delete scenario {sid}",
                )

            cards.append(
                ft.Container(
                    padding=12,
                    border_radius=8,
                    bgcolor=tokens.surface,
                    border=ft.Border.all(1, tokens.grid_border),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text(
                                        scen.name.get(lang),
                                        size=13,
                                        weight=ft.FontWeight.W_600,
                                        color=tokens.text_primary,
                                    ),
                                    ft.Text(
                                        f"Price x{scen.price_multiplier:g} · "
                                        f"Vol x{scen.volume_multiplier:g} · "
                                        f"CapEx x{scen.capex_multiplier:g} · "
                                        f"OpEx x{scen.opex_multiplier:g}",
                                        size=11,
                                        color=tokens.text_secondary,
                                    ),
                                ],
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color=tokens.negative,
                                on_click=_del_scen,
                            ),
                        ],
                    ),
                )
            )

        self._extra_panel.controls = cards
        self._body.controls = [self._header_row, self._extra_panel]

    def update_state(self) -> None:
        """Rebuild workspace controls for the active module."""
        self.control.bgcolor = self._state.tokens.app_bg
        mod = self._state.selected_node_id
        if mod in ("capex", "sales", "opex"):
            self._build_capex_sales_opex(mod)
        elif mod == "working_capital":
            self._build_working_capital()
        elif mod == "financing":
            self._build_financing()
        elif mod == "scenarios":
            self._build_scenarios()
