"""Node inspector panel for editing driver mode, currency, depreciation, life, and v."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import flet as ft

from core.domain import (
    BilingualText,
    CapExCategory,
    CapExItem,
    DepreciationMethod,
    DirectDriver,
    DriverSpec,
    DriverType,
    FormulaDriver,
    FormulaFactor,
    OpExCategory,
    OpExItem,
    PercentageDriver,
    Project,
    RevenueItem,
    UnitDriver,
)
from i18n.manager import parse_localized_number
from ui.state.app_state import AppState


def _switch_driver(existing: DriverSpec, new_mode: DriverType) -> DriverSpec:
    if existing.mode == new_mode:
        return existing
    if new_mode == "direct":
        return DirectDriver()
    if new_mode == "unit":
        return UnitDriver()
    if new_mode == "percent":
        return PercentageDriver(base_ref="capex.total", ratio=0.05)
    return FormulaDriver(
        factor_a=FormulaFactor(
            label=BilingualText(en="Factor A", fa="عامل الف"),
            default_value=1.0,
        ),
        factor_b=FormulaFactor(
            label=BilingualText(en="Factor B", fa="عامل ب"),
            default_value=1.0,
        ),
        factor_c=FormulaFactor(
            label=BilingualText(en="Factor C", fa="عامل ج"),
            default_value=1.0,
        ),
        multiplier=1.0,
    )


class NodeInspector:
    """Inspector card editing the selected `CapExItem`, `OpExItem`, or `RevenueItem`."""

    def __init__(self, state: AppState) -> None:
        self._state = state
        self._body = ft.Column(spacing=10)
        self.control = ft.Container(
            padding=16,
            border_radius=8,
            content=self._body,
        )
        self.update_state()

    def _find_active_item(self) -> tuple[str, CapExItem | OpExItem | RevenueItem] | None:
        proj = self._state.project
        item_id = self._state.selected_item_id
        mod = self._state.selected_node_id

        if mod == "capex":
            for c_item in proj.capex:
                if c_item.id == item_id:
                    return ("capex", c_item)
            return ("capex", proj.capex[0]) if proj.capex else None
        if mod == "sales":
            for r_item in proj.revenues:
                if r_item.id == item_id:
                    return ("sales", r_item)
            return ("sales", proj.revenues[0]) if proj.revenues else None
        if mod == "opex":
            for o_item in proj.opex:
                if o_item.id == item_id:
                    return ("opex", o_item)
            return ("opex", proj.opex[0]) if proj.opex else None
        return None

    def _update_item(
        self,
        kind: str,
        item_id: str,
        updater: Callable[[Any], Any],
    ) -> None:
        def _apply(proj: Project) -> Project:
            if kind == "capex":
                proj.capex = [updater(i) if i.id == item_id else i for i in proj.capex]
            elif kind == "sales":
                proj.revenues = [updater(i) if i.id == item_id else i for i in proj.revenues]
            elif kind == "opex":
                proj.opex = [updater(i) if i.id == item_id else i for i in proj.opex]
            return proj

        self._state.mutate_project(_apply, label=f"Inspect {item_id}")

    def update_state(self) -> None:
        """Rebuild inspector controls for the selected domain item."""
        t = self._state.i18n.t
        tokens = self._state.tokens
        self.control.bgcolor = tokens.surface
        self.control.border = ft.Border.all(1, tokens.grid_border)

        found = self._find_active_item()
        if found is None:
            self.control.visible = False
            self._body.controls = []
            return

        self.control.visible = True
        kind, item = found
        proj = self._state.project
        currencies = [proj.currency.reference_currency] + [
            c.code for c in proj.currency.secondary_currencies
        ]

        def _num_field(
            label: str,
            value: float,
            on_commit: Callable[[float], None],
            *,
            integer: bool = False,
        ) -> ft.TextField:
            def _handle(event: ft.Event[ft.TextField]) -> None:
                try:
                    parsed = parse_localized_number(event.control.value or "0")
                    on_commit(float(int(parsed)) if integer else parsed)
                except ValueError:
                    pass

            return ft.TextField(
                label=label,
                value=str(int(value) if integer else f"{value:g}"),
                dense=True,
                text_size=12,
                color=tokens.text_primary,
                border_color=tokens.grid_border,
                on_submit=_handle,
                on_blur=_handle,
            )

        def _toggle_enabled(e: ft.Event[ft.Switch]) -> None:
            val = bool(e.control.value)
            self._update_item(kind, item.id, lambda it: it.model_copy(update={"enabled": val}))

        def _select_currency(e: ft.Event[ft.Dropdown]) -> None:
            ccy = e.control.value or proj.currency.reference_currency
            self._update_item(kind, item.id, lambda it: it.model_copy(update={"currency": ccy}))

        def _select_driver(e: ft.Event[ft.Dropdown]) -> None:
            mode = cast(DriverType, e.control.value or "direct")
            new_drv = _switch_driver(item.driver, mode)
            self._update_item(kind, item.id, lambda it: it.model_copy(update={"driver": new_drv}))

        controls: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(
                        f"{t('inspector.title')} — {item.label.get(self._state.language)}",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Switch(
                        label=t("inspector.enabled"),
                        value=item.enabled,
                        on_change=_toggle_enabled,
                    ),
                ],
            ),
            ft.ResponsiveRow(
                spacing=10,
                run_spacing=10,
                controls=[
                    ft.Container(
                        col={"xs": 12, "sm": 4},
                        content=ft.Dropdown(
                            label=t("inspector.driver_mode"),
                            value=item.driver.mode,
                            expand=True,
                            options=[
                                ft.DropdownOption(key="direct", text=t("driver.direct")),
                                ft.DropdownOption(key="unit", text=t("driver.unit")),
                                ft.DropdownOption(key="percent", text=t("driver.percent")),
                                ft.DropdownOption(key="formula", text=t("driver.formula")),
                            ],
                            on_select=_select_driver,
                        ),
                    ),
                    ft.Container(
                        col={"xs": 12, "sm": 4},
                        content=ft.Dropdown(
                            label=t("inspector.currency"),
                            value=item.currency,
                            options=[ft.DropdownOption(key=c, text=c) for c in currencies],
                            on_select=_select_currency,
                        ),
                    ),
                    ft.Container(
                        col={"xs": 12, "sm": 4},
                        content=_num_field(
                            t("inspector.shadow_factor"),
                            item.shadow_factor,
                            lambda v: self._update_item(
                                kind,
                                item.id,
                                lambda it: it.model_copy(update={"shadow_factor": max(0.01, v)}),
                            ),
                        ),
                    ),
                ],
            ),
        ]

        # Driver-specific fields
        drv = item.driver
        if isinstance(drv, UnitDriver):
            controls.append(
                ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(
                            col={"xs": 12, "sm": 4},
                            content=ft.TextField(
                                label=t("inspector.unit_label"),
                                value=drv.unit_label.get(self._state.language),
                                dense=True,
                                text_size=12,
                                color=tokens.text_primary,
                                border_color=tokens.grid_border,
                                on_submit=lambda e: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={
                                                    "unit_label": BilingualText(
                                                        en=(
                                                            e.control.value
                                                            if self._state.language == "en"
                                                            else drv.unit_label.en
                                                        )
                                                        or "unit",
                                                        fa=(
                                                            e.control.value
                                                            if self._state.language == "fa"
                                                            else drv.unit_label.fa
                                                        )
                                                        or "واحد",
                                                    )
                                                }
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "sm": 4},
                            content=_num_field(
                                t("inspector.unit_price"),
                                drv.unit_price,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={"unit_price": max(0.0, v)}
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "sm": 4},
                            content=_num_field(
                                t("inspector.price_escalation_pct"),
                                drv.price_escalation * 100.0,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={"price_escalation": v / 100.0}
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                    ],
                )
            )
        elif isinstance(drv, PercentageDriver):
            ref_options = [
                "capex.total",
                "revenue.total",
                "opex.total",
                *(c.id for c in proj.capex if c.id != item.id),
                *(r.id for r in proj.revenues if r.id != item.id),
                *(o.id for o in proj.opex if o.id != item.id),
            ]
            if drv.base_ref not in ref_options:
                ref_options.insert(0, drv.base_ref)
            controls.append(
                ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(
                            col={"xs": 12, "sm": 6},
                            content=ft.Dropdown(
                                label=t("inspector.base_ref"),
                                value=drv.base_ref,
                                options=[
                                    ft.DropdownOption(key=ref, text=ref) for ref in ref_options
                                ],
                                on_select=lambda e: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={
                                                    "base_ref": e.control.value or "capex.total"
                                                }
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "sm": 6},
                            content=_num_field(
                                t("inspector.ratio_pct"),
                                drv.ratio * 100.0,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={"ratio": max(0.0, v / 100.0)}
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                    ],
                )
            )
        elif isinstance(drv, FormulaDriver):
            controls.append(
                ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(
                            col={"xs": 6, "sm": 3},
                            content=_num_field(
                                drv.factor_a.label.get(self._state.language),
                                drv.factor_a.default_value,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={
                                                    "factor_a": drv.factor_a.model_copy(
                                                        update={"default_value": max(0.0, v)}
                                                    )
                                                }
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 6, "sm": 3},
                            content=_num_field(
                                drv.factor_b.label.get(self._state.language),
                                drv.factor_b.default_value,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={
                                                    "factor_b": drv.factor_b.model_copy(
                                                        update={"default_value": max(0.0, v)}
                                                    )
                                                }
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 6, "sm": 3},
                            content=_num_field(
                                drv.factor_c.label.get(self._state.language),
                                drv.factor_c.default_value,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={
                                                    "factor_c": drv.factor_c.model_copy(
                                                        update={"default_value": max(0.0, v)}
                                                    )
                                                }
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 6, "sm": 3},
                            content=_num_field(
                                drv.multiplier_label.get(self._state.language),
                                drv.multiplier,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "driver": drv.model_copy(
                                                update={"multiplier": max(0.0, v)}
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                    ],
                )
            )

        # Item-type-specific properties
        if isinstance(item, CapExItem):
            controls.append(
                ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(
                            col={"xs": 12, "sm": 6, "md": 4},
                            content=ft.Dropdown(
                                label=t("inspector.category"),
                                value=item.category,
                                expand=True,
                                options=[
                                    ft.DropdownOption(key=k, text=t(f"capex.cat.{k}"))
                                    for k in (
                                        "land",
                                        "civil_works",
                                        "machinery_equipment",
                                        "pre_production",
                                        "intangibles",
                                        "other",
                                    )
                                ],
                                on_select=lambda e: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "category": cast(
                                                CapExCategory, e.control.value or "other"
                                            ),
                                            "depreciation_method": (
                                                "none"
                                                if e.control.value == "land"
                                                else it.depreciation_method
                                            ),
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "sm": 6, "md": 4},
                            content=ft.Dropdown(
                                label=t("inspector.depreciation"),
                                value=item.depreciation_method,
                                disabled=item.category == "land",
                                expand=True,
                                options=[
                                    ft.DropdownOption(key=m, text=t(f"dep.method.{m}"))
                                    for m in (
                                        "straight_line",
                                        "declining_balance",
                                        "ddb_to_sl",
                                        "sum_of_years_digits",
                                        "custom",
                                        "none",
                                    )
                                ],
                                on_select=lambda e: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "depreciation_method": cast(
                                                DepreciationMethod,
                                                e.control.value or "straight_line",
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 6, "sm": 6, "md": 2},
                            content=_num_field(
                                t("inspector.useful_life"),
                                float(item.useful_life),
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={"useful_life": max(1, min(50, int(v)))}
                                    ),
                                ),
                                integer=True,
                            ),
                        ),
                        ft.Container(
                            col={"xs": 6, "sm": 6, "md": 2},
                            content=_num_field(
                                t("inspector.salvage_pct"),
                                item.salvage_value_pct * 100.0,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={"salvage_value_pct": max(0.0, min(1.0, v / 100.0))}
                                    ),
                                ),
                            ),
                        ),
                    ],
                )
            )
        elif isinstance(item, OpExItem):
            controls.append(
                ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(
                            col={"xs": 12, "sm": 6},
                            content=ft.Dropdown(
                                label=t("inspector.category"),
                                value=item.category,
                                options=[
                                    ft.DropdownOption(key=k, text=t(f"opex.cat.{k}"))
                                    for k in (
                                        "raw_materials",
                                        "utilities",
                                        "labor",
                                        "maintenance",
                                        "overhead",
                                        "marketing",
                                        "other",
                                    )
                                ],
                                on_select=lambda e: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={
                                            "category": cast(
                                                OpExCategory, e.control.value or "other"
                                            )
                                        }
                                    ),
                                ),
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "sm": 6},
                            content=_num_field(
                                t("inspector.variable_share_pct"),
                                item.variable_share * 100.0,
                                lambda v: self._update_item(
                                    kind,
                                    item.id,
                                    lambda it: it.model_copy(
                                        update={"variable_share": max(0.0, min(1.0, v / 100.0))}
                                    ),
                                ),
                            ),
                        ),
                    ],
                )
            )
        elif isinstance(item, RevenueItem):
            controls.append(
                ft.Switch(
                    label=t("inspector.capacity_linked"),
                    value=item.capacity_linked,
                    on_change=lambda e: self._update_item(
                        kind,
                        item.id,
                        lambda it: it.model_copy(update={"capacity_linked": bool(e.control.value)}),
                    ),
                )
            )

        self._body.controls = controls
