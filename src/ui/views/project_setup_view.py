"""Views for modules `setup` (Project & Horizon) and `currency` (Currency, FX & Escalation)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import cast

import flet as ft

from core.domain import (
    BilingualText,
    CalendarMode,
    Horizon,
    PriceBasis,
    Project,
    ProjectMode,
    SecondaryCurrency,
    UnitScale,
)
from i18n.manager import format_period_year, parse_localized_number
from ui.components.spreadsheet_grid import GridRowSpec, SpreadsheetGrid
from ui.state.app_state import AppState


class ProjectSetupView:
    """Renders Project Setup & Horizon (`setup`) or Currency & Escalation (`currency`)."""

    def __init__(self, state: AppState, *, page: ft.Page) -> None:
        self._state = state
        self._page = page
        self._grid = self._new_grid()
        self.control = ft.Container(
            expand=True,
            padding=20,
        )
        self.update_state()

    def _new_grid(self) -> SpreadsheetGrid:
        return SpreadsheetGrid(
            self._state,
            page=self._page,
            on_cell_change=self._handle_grid_cell,
            on_row_replace=self._handle_grid_replace,
        )

    async def _deferred_mutate(
        self,
        mutator: Callable[[Project], Project],
        label: str,
    ) -> None:
        await asyncio.sleep(0.20)
        self._state.mutate_project(mutator, label=label)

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

    def _handle_grid_cell(self, row_id: str, p_idx: int, value: float) -> None:
        n_c = self._state.project.horizon.construction_periods
        if row_id == "capacity_utilization":
            if p_idx < n_c:
                return
            prod_idx = p_idx - n_c
            clamped = max(0.0, min(1.0, value / 100.0))

            def _apply_util(proj: Project) -> Project:
                utils = list(proj.horizon.capacity_utilization)
                if 0 <= prod_idx < len(utils):
                    utils[prod_idx] = clamped
                    proj.horizon = Horizon(
                        construction_periods=proj.horizon.construction_periods,
                        production_periods=proj.horizon.production_periods,
                        start_year=proj.horizon.start_year,
                        calendar=proj.horizon.calendar,
                        capacity_utilization=utils,
                    )
                return proj

            self._state.mutate_project(_apply_util, label="Edit capacity utilization")
        elif row_id == "escalation_rate":
            clamped_rate = max(-0.5, min(5.0, value / 100.0))

            def _apply_esc(proj: Project) -> Project:
                proj.currency.escalation_by_period[p_idx + 1] = clamped_rate
                return proj

            self._state.mutate_project(_apply_esc, label="Edit escalation rate")

    def _handle_grid_replace(self, row_id: str, values: list[float]) -> None:
        n_c = self._state.project.horizon.construction_periods
        if row_id == "capacity_utilization":
            new_utils = [max(0.0, min(1.0, v / 100.0)) for v in values[n_c:]]

            def _apply_utils(proj: Project) -> Project:
                if len(new_utils) == proj.horizon.production_periods:
                    proj.horizon = Horizon(
                        construction_periods=proj.horizon.construction_periods,
                        production_periods=proj.horizon.production_periods,
                        start_year=proj.horizon.start_year,
                        calendar=proj.horizon.calendar,
                        capacity_utilization=new_utils,
                    )
                return proj

            self._state.mutate_project(_apply_utils, label="Update utilization row")
        elif row_id == "escalation_rate":

            def _apply_escs(proj: Project) -> Project:
                for idx, val in enumerate(values):
                    proj.currency.escalation_by_period[idx + 1] = max(-0.5, min(5.0, val / 100.0))
                return proj

            self._state.mutate_project(_apply_escs, label="Update escalation row")

    def _card(self, title: str, content: list[ft.Control]) -> ft.Container:
        tokens = self._state.tokens
        return ft.Container(
            padding=18,
            border_radius=8,
            bgcolor=tokens.surface,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Text(title, size=15, weight=ft.FontWeight.BOLD, color=tokens.text_primary),
                    *content,
                ],
            ),
        )

    def _build_setup_body(self) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project

        def _commit_horizon(
            *,
            c_periods: int | None = None,
            p_periods: int | None = None,
            start_year: int | None = None,
            cal: CalendarMode | None = None,
        ) -> None:
            def _apply(p: Project) -> Project:
                raw_c = c_periods if c_periods is not None else p.horizon.construction_periods
                raw_p = p_periods if p_periods is not None else p.horizon.production_periods
                new_c = max(1, min(10, raw_c))
                new_p = max(1, min(40, raw_p))
                old_u = list(p.horizon.capacity_utilization)
                if len(old_u) >= new_p:
                    new_u = old_u[:new_p]
                else:
                    fill = old_u[-1] if old_u else 1.0
                    new_u = old_u + [fill] * (new_p - len(old_u))
                resolved_start = start_year if start_year is not None else p.horizon.start_year
                p.horizon = Horizon(
                    construction_periods=new_c,
                    production_periods=new_p,
                    start_year=max(1900, min(2200, resolved_start)),
                    calendar=cal if cal is not None else p.horizon.calendar,
                    capacity_utilization=new_u,
                )
                return p

            self._state.mutate_project(_apply, label="Update horizon")

        name_en = ft.TextField(
            label=t("setup.name_en"),
            value=proj.name.en,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "name": BilingualText(en=(e.control.value or "Study").strip(), fa=p.name.fa)
                    }
                ),
                label="Rename EN",
            ),
            on_blur=lambda e: (
                self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={
                            "name": BilingualText(
                                en=(e.control.value or "Study").strip(), fa=p.name.fa
                            )
                        }
                    ),
                    label="Rename EN",
                )
                if (e.control.value or "").strip() != proj.name.en
                else None
            ),
        )
        name_fa = ft.TextField(
            label=t("setup.name_fa"),
            value=proj.name.fa,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "name": BilingualText(en=p.name.en, fa=(e.control.value or "طرح").strip())
                    }
                ),
                label="Rename FA",
            ),
            on_blur=lambda e: (
                self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={
                            "name": BilingualText(
                                en=p.name.en, fa=(e.control.value or "طرح").strip()
                            )
                        }
                    ),
                    label="Rename FA",
                )
                if (e.control.value or "").strip() != proj.name.fa
                else None
            ),
        )

        def _on_mode_select(e: ft.Event[ft.Dropdown]) -> None:
            mode_val = cast(ProjectMode, e.control.value or "new")

            def _apply_mode(p: Project) -> Project:
                return p.model_copy(update={"mode": mode_val})

            self._page.run_task(self._deferred_mutate, _apply_mode, "Change mode")

        def _on_scale_select(e: ft.Event[ft.Dropdown]) -> None:
            scale_val = cast(UnitScale, e.control.value or "ones")

            def _apply_scale(p: Project) -> Project:
                return p.model_copy(update={"unit_scale": scale_val})

            self._page.run_task(self._deferred_mutate, _apply_scale, "Change unit scale")

        mode_dd = ft.Dropdown(
            label=t("dialog.pm.project_mode"),
            value=proj.mode,
            options=[
                ft.DropdownOption(key="new", text=t("project.mode.new")),
                ft.DropdownOption(key="expansion", text=t("project.mode.expansion")),
            ],
            on_select=_on_mode_select,
        )
        scale_dd = ft.Dropdown(
            label=t("setup.unit_scale"),
            value=proj.unit_scale,
            options=[
                ft.DropdownOption(key=s, text=t(f"scale.{s}"))
                for s in ("ones", "thousands", "millions", "billions")
            ],
            on_select=_on_scale_select,
        )

        def _int_handler(setter: Callable[[int], None]) -> Callable[[ft.Event[ft.TextField]], None]:
            def _handle(e: ft.Event[ft.TextField]) -> None:
                try:
                    val = int(parse_localized_number(e.control.value or "1"))
                    setter(val)
                except ValueError:
                    pass

            return _handle

        c_field = ft.TextField(
            label=t("setup.construction_periods"),
            value=str(proj.horizon.construction_periods),
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=_int_handler(lambda v: _commit_horizon(c_periods=v)),
            on_blur=_int_handler(lambda v: _commit_horizon(c_periods=v)),
        )
        p_field = ft.TextField(
            label=t("setup.production_periods"),
            value=str(proj.horizon.production_periods),
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=_int_handler(lambda v: _commit_horizon(p_periods=v)),
            on_blur=_int_handler(lambda v: _commit_horizon(p_periods=v)),
        )
        year_field = ft.TextField(
            label=t("setup.start_year"),
            value=str(proj.horizon.start_year),
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=_int_handler(lambda v: _commit_horizon(start_year=v)),
            on_blur=_int_handler(lambda v: _commit_horizon(start_year=v)),
        )

        util_values = [0.0] * proj.horizon.construction_periods + [
            u * 100.0 for u in proj.horizon.capacity_utilization
        ]
        self._grid = self._new_grid()
        self._grid.set_data(
            headers=self._period_headers(),
            rows=[
                GridRowSpec(
                    id="capacity_utilization",
                    label=t("setup.capacity_utilization_pct"),
                    values=util_values,
                    editable=True,
                    decimals=1,
                )
            ],
            show_total=False,
        )

        return [
            self._card(
                t("nav.node.setup"),
                [
                    ft.ResponsiveRow(
                        spacing=10,
                        run_spacing=10,
                        controls=[
                            ft.Container(col={"xs": 12, "sm": 6}, content=name_en),
                            ft.Container(col={"xs": 12, "sm": 6}, content=name_fa),
                            ft.Container(col={"xs": 12, "sm": 6}, content=mode_dd),
                            ft.Container(col={"xs": 12, "sm": 6}, content=scale_dd),
                            ft.Container(col={"xs": 12, "sm": 4}, content=c_field),
                            ft.Container(col={"xs": 12, "sm": 4}, content=p_field),
                            ft.Container(col={"xs": 12, "sm": 4}, content=year_field),
                        ],
                    )
                ],
            ),
            self._card(t("setup.capacity_schedule"), [self._grid.control]),
        ]

    def _build_currency_body(self) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        proj = self._state.project

        ref_ccy_field = ft.TextField(
            label=t("currency.reference"),
            value=proj.currency.reference_currency,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "currency": p.currency.model_copy(
                            update={
                                "reference_currency": (e.control.value or "USD").strip().upper()[:6]
                            }
                        )
                    }
                ),
                label="Set reference currency",
            ),
        )
        basis_dd = ft.Dropdown(
            label=t("currency.price_basis"),
            value=proj.currency.price_basis,
            options=[
                ft.DropdownOption(key="constant", text=t("currency.basis.constant")),
                ft.DropdownOption(key="current", text=t("currency.basis.current")),
            ],
            on_select=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "currency": p.currency.model_copy(
                            update={"price_basis": cast(PriceBasis, e.control.value or "constant")}
                        )
                    }
                ),
                label="Set price basis",
            ),
        )
        def_esc_field = ft.TextField(
            label=t("currency.default_escalation_pct"),
            value=f"{proj.currency.default_escalation_rate * 100.0:g}",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=lambda e: self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "currency": p.currency.model_copy(
                            update={
                                "default_escalation_rate": parse_localized_number(
                                    e.control.value or "0"
                                )
                                / 100.0
                            }
                        )
                    }
                ),
                label="Set default escalation",
            ),
        )

        # Secondary currency quick-add
        new_code = ft.TextField(
            label=t("currency.code"),
            hint_text="EUR",
            width=110,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        new_rate = ft.TextField(
            label=t("currency.fx_rate"),
            hint_text="1.10",
            width=140,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )

        def _add_fx(_e: ft.Event[ft.Button]) -> None:
            code = (new_code.value or "").strip().upper()
            if len(code) < 3 or code == proj.currency.reference_currency:
                return
            try:
                rate = parse_localized_number(new_rate.value or "1")
            except ValueError:
                return
            if rate <= 0:
                return

            def _apply(p: Project) -> Project:
                existing = [c for c in p.currency.secondary_currencies if c.code != code]
                existing.append(SecondaryCurrency(code=code, rate_to_reference=rate))
                p.currency.secondary_currencies = existing
                return p

            self._state.mutate_project(_apply, label=f"Add currency {code}")

        fx_chips: list[ft.Control] = []
        for sc in proj.currency.secondary_currencies:

            def _del_fx(_e: ft.Event[ft.IconButton], code: str = sc.code) -> None:
                self._state.mutate_project(
                    lambda p: p.model_copy(
                        update={
                            "currency": p.currency.model_copy(
                                update={
                                    "secondary_currencies": [
                                        c for c in p.currency.secondary_currencies if c.code != code
                                    ]
                                }
                            )
                        }
                    ),
                    label=f"Remove currency {code}",
                )

            fx_chips.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                    border_radius=6,
                    bgcolor=tokens.surface_subtle,
                    border=ft.Border.all(1, tokens.grid_border),
                    content=ft.Row(
                        tight=True,
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                f"1 {sc.code} = {sc.rate_to_reference:g} "
                                f"{proj.currency.reference_currency}",
                                size=12,
                                color=tokens.text_primary,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_size=15,
                                icon_color=tokens.negative,
                                on_click=_del_fx,
                            ),
                        ],
                    ),
                )
            )

        esc_values = [
            proj.currency.escalation_by_period.get(idx + 1, proj.currency.default_escalation_rate)
            * 100.0
            for idx in range(proj.horizon.total_periods)
        ]
        self._grid = self._new_grid()
        self._grid.set_data(
            headers=self._period_headers(),
            rows=[
                GridRowSpec(
                    id="escalation_rate",
                    label=t("currency.period_escalation_pct"),
                    values=esc_values,
                    editable=True,
                    decimals=2,
                )
            ],
            show_total=False,
        )

        return [
            self._card(
                t("nav.node.currency"),
                [
                    ft.ResponsiveRow(
                        spacing=10,
                        run_spacing=10,
                        controls=[
                            ft.Container(col={"xs": 12, "sm": 4}, content=ref_ccy_field),
                            ft.Container(col={"xs": 12, "sm": 4}, content=basis_dd),
                            ft.Container(col={"xs": 12, "sm": 4}, content=def_esc_field),
                        ],
                    ),
                    ft.Divider(height=1, color=tokens.grid_border),
                    ft.Text(
                        t("currency.secondary_title"),
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color=tokens.text_primary,
                    ),
                    ft.Row(
                        spacing=8,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            new_code,
                            new_rate,
                            ft.FilledButton(
                                content=t("common.add"),
                                icon=ft.Icons.ADD,
                                on_click=_add_fx,
                                style=ft.ButtonStyle(
                                    bgcolor=tokens.action_accent,
                                    color=tokens.on_primary,
                                ),
                            ),
                        ],
                    ),
                    ft.Row(spacing=8, wrap=True, controls=fx_chips),
                ],
            ),
            self._card(t("currency.escalation_schedule"), [self._grid.control]),
        ]

    def update_state(self) -> None:
        """Refresh view contents for `setup` or `currency`."""
        self.control.bgcolor = self._state.tokens.app_bg
        children = (
            self._build_currency_body()
            if self._state.selected_node_id == "currency"
            else self._build_setup_body()
        )
        self.control.content = ft.Column(
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            controls=children,
        )
