"""Views for `taxes` (Corporate Tax & Reserves) and `discounting` (Rates & WACC Helper)."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from core.domain import Project, TaxBracket
from i18n.manager import parse_localized_number
from ui.state.app_state import AppState


class TaxesDiscountView:
    """Renders Taxes & Incentives (`taxes`) and Discounting & WACC Helper (`discounting`)."""

    def __init__(self, state: AppState) -> None:
        self._state = state
        self._body = ft.Column(spacing=16)
        self.control = ft.Container(
            expand=True,
            padding=20,
            content=ft.Column(
                spacing=16,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                controls=[self._body],
            ),
        )
        self.update_state()

    def _card(self, title: str, controls: list[ft.Control]) -> ft.Container:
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
                    *controls,
                ],
            ),
        )

    def _rate_field(
        self,
        label: str,
        value: float,
        on_commit: Callable[[float], None],
        *,
        is_pct: bool = True,
        integer: bool = False,
    ) -> ft.TextField:
        tokens = self._state.tokens
        shown = int(value) if integer else (value * 100.0 if is_pct else value)

        def _handle(e: ft.Event[ft.TextField]) -> None:
            try:
                parsed = parse_localized_number(e.control.value or "0")
                on_commit(float(int(parsed)) if integer else (parsed / 100.0 if is_pct else parsed))
            except ValueError:
                pass

        return ft.TextField(
            label=label,
            value=str(shown) if integer else f"{shown:g}",
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
            on_submit=_handle,
            on_blur=_handle,
        )

    def _build_taxes(self) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        tax = self._state.project.tax

        def _set_tax(field_name: str, val: float | int) -> None:
            self._state.mutate_project(
                lambda p: p.model_copy(update={"tax": p.tax.model_copy(update={field_name: val})}),
                label=f"Edit tax {field_name}",
            )

        upper_field = ft.TextField(
            label=t("tax.bracket_upper"),
            hint_text="50000",
            width=150,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )
        rate_field = ft.TextField(
            label=t("tax.bracket_rate_pct"),
            hint_text="15",
            width=130,
            dense=True,
            color=tokens.text_primary,
            border_color=tokens.grid_border,
        )

        def _add_bracket(_e: ft.Event[ft.Button]) -> None:
            try:
                rate = max(0.0, min(1.0, parse_localized_number(rate_field.value or "0") / 100.0))
                raw_up = (upper_field.value or "").strip()
                upper = parse_localized_number(raw_up) if raw_up else None
                new_list = [*tax.brackets, TaxBracket(upper_bound=upper, rate=rate)]
                # Validate via TaxConfig before committing
                validated = tax.model_copy(update={"brackets": new_list})
                self._state.mutate_project(
                    lambda p: p.model_copy(update={"tax": validated}),
                    label="Add tax bracket",
                )
            except Exception as exc:
                self._state.notify_toast(str(exc))

        bracket_rows: list[ft.Control] = []
        for idx, br in enumerate(tax.brackets):

            def _del_bracket(_e: ft.Event[ft.IconButton], index: int = idx) -> None:
                def _apply(p: Project) -> Project:
                    p.tax.brackets = [b for i, b in enumerate(p.tax.brackets) if i != index]
                    return p

                self._state.mutate_project(_apply, label="Delete tax bracket")

            upper_lbl = (
                f"<= {br.upper_bound:,.0f}" if br.upper_bound is not None else t("tax.bracket_open")
            )
            bracket_rows.append(
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            f"{upper_lbl}  ->  {br.rate * 100:.1f}%",
                            size=12,
                            color=tokens.text_primary,
                            expand=True,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_size=16,
                            icon_color=tokens.negative,
                            on_click=_del_bracket,
                        ),
                    ],
                )
            )

        return [
            self._card(
                t("nav.node.taxes"),
                [
                    ft.ResponsiveRow(
                        spacing=10,
                        run_spacing=10,
                        controls=[
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.corporate_rate_pct"),
                                    tax.corporate_tax_rate,
                                    lambda v: _set_tax("corporate_tax_rate", max(0.0, min(1.0, v))),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.holiday_periods"),
                                    float(tax.tax_holiday_periods),
                                    lambda v: _set_tax(
                                        "tax_holiday_periods", max(0, min(40, int(v)))
                                    ),
                                    integer=True,
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.loss_carry_periods"),
                                    float(tax.loss_carry_forward_periods),
                                    lambda v: _set_tax(
                                        "loss_carry_forward_periods", max(0, min(40, int(v)))
                                    ),
                                    integer=True,
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.investment_credit_pct"),
                                    tax.investment_tax_credit_rate,
                                    lambda v: _set_tax(
                                        "investment_tax_credit_rate", max(0.0, min(1.0, v))
                                    ),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.legal_reserve_pct"),
                                    tax.legal_reserve_rate,
                                    lambda v: _set_tax("legal_reserve_rate", max(0.0, min(1.0, v))),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.legal_reserve_cap_pct"),
                                    tax.legal_reserve_cap_ratio,
                                    lambda v: _set_tax(
                                        "legal_reserve_cap_ratio", max(0.0, min(1.0, v))
                                    ),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 4},
                                content=self._rate_field(
                                    t("tax.dividend_payout_pct"),
                                    tax.dividend_payout_ratio,
                                    lambda v: _set_tax(
                                        "dividend_payout_ratio", max(0.0, min(1.0, v))
                                    ),
                                ),
                            ),
                        ],
                    )
                ],
            ),
            self._card(
                t("tax.brackets_title"),
                [
                    ft.Row(
                        spacing=8,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            upper_field,
                            rate_field,
                            ft.FilledButton(
                                content=t("common.add"),
                                icon=ft.Icons.ADD,
                                on_click=_add_bracket,
                                style=ft.ButtonStyle(
                                    bgcolor=tokens.action_accent,
                                    color=tokens.on_primary,
                                ),
                            ),
                        ],
                    ),
                    *bracket_rows,
                ],
            ),
        ]

    def _build_discounting(self) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        disc = self._state.project.discounting
        tax_rate = self._state.project.tax.corporate_tax_rate

        def _set_disc(field_name: str, val: float) -> None:
            self._state.mutate_project(
                lambda p: p.model_copy(
                    update={"discounting": p.discounting.model_copy(update={field_name: val})}
                ),
                label=f"Edit discounting {field_name}",
            )

        ke = disc.cost_of_equity if disc.cost_of_equity is not None else 0.18
        kd = disc.cost_of_debt if disc.cost_of_debt is not None else 0.08
        ew = disc.equity_weight if disc.equity_weight is not None else 0.60
        dw = 1.0 - ew

        wacc_val = ew * ke + dw * kd * (1.0 - tax_rate)

        def _update_wacc_inputs(
            *,
            new_ke: float | None = None,
            new_kd: float | None = None,
            new_ew: float | None = None,
        ) -> None:
            eq_w = max(0.0, min(1.0, new_ew if new_ew is not None else ew))
            debt_w = 1.0 - eq_w
            self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "discounting": p.discounting.model_copy(
                            update={
                                "cost_of_equity": max(0.0, new_ke if new_ke is not None else ke),
                                "cost_of_debt": max(0.0, new_kd if new_kd is not None else kd),
                                "equity_weight": eq_w,
                                "debt_weight": debt_w,
                            }
                        )
                    }
                ),
                label="Update WACC helper",
            )

        def _apply_wacc(_e: ft.Event[ft.Button]) -> None:
            self._state.mutate_project(
                lambda p: p.model_copy(
                    update={
                        "discounting": p.discounting.model_copy(
                            update={
                                "cost_of_equity": ke,
                                "cost_of_debt": kd,
                                "equity_weight": ew,
                                "debt_weight": dw,
                                "discount_rate_total_inv": wacc_val,
                            }
                        )
                    }
                ),
                label="Apply WACC to Total Investment rate",
            )

        return [
            self._card(
                t("nav.node.discounting"),
                [
                    ft.ResponsiveRow(
                        spacing=10,
                        run_spacing=10,
                        controls=[
                            ft.Container(
                                col={"xs": 12, "sm": 6},
                                content=self._rate_field(
                                    t("discounting.total_inv_pct"),
                                    disc.discount_rate_total_inv,
                                    lambda v: _set_disc("discount_rate_total_inv", max(0.0, v)),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 6},
                                content=self._rate_field(
                                    t("discounting.equity_pct"),
                                    disc.discount_rate_equity,
                                    lambda v: _set_disc("discount_rate_equity", max(0.0, v)),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 6},
                                content=self._rate_field(
                                    t("discounting.economic_pct"),
                                    disc.economic_discount_rate,
                                    lambda v: _set_disc("economic_discount_rate", max(0.0, v)),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "sm": 6},
                                content=self._rate_field(
                                    t("discounting.reinvestment_pct"),
                                    disc.reinvestment_rate
                                    if disc.reinvestment_rate is not None
                                    else disc.discount_rate_total_inv,
                                    lambda v: _set_disc("reinvestment_rate", max(0.0, v)),
                                ),
                            ),
                        ],
                    )
                ],
            ),
            self._card(
                t("discounting.wacc_helper"),
                [
                    ft.ResponsiveRow(
                        spacing=10,
                        run_spacing=10,
                        controls=[
                            ft.Container(
                                col={"xs": 6, "sm": 3},
                                content=self._rate_field(
                                    t("discounting.cost_of_equity_pct"),
                                    ke,
                                    lambda v: _update_wacc_inputs(new_ke=v),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 6, "sm": 3},
                                content=self._rate_field(
                                    t("discounting.cost_of_debt_pct"),
                                    kd,
                                    lambda v: _update_wacc_inputs(new_kd=v),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 6, "sm": 3},
                                content=self._rate_field(
                                    t("discounting.equity_weight_pct"),
                                    ew,
                                    lambda v: _update_wacc_inputs(new_ew=v),
                                ),
                            ),
                            ft.Container(
                                col={"xs": 6, "sm": 3},
                                content=ft.Container(
                                    padding=10,
                                    border_radius=6,
                                    bgcolor=tokens.surface_subtle,
                                    border=ft.Border.all(1, tokens.grid_border),
                                    content=ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text(
                                                t("discounting.computed_wacc"),
                                                size=11,
                                                color=tokens.text_secondary,
                                            ),
                                            ft.Text(
                                                f"{wacc_val * 100:.2f}%",
                                                size=15,
                                                weight=ft.FontWeight.BOLD,
                                                color=tokens.primary,
                                            ),
                                        ],
                                    ),
                                ),
                            ),
                        ],
                    ),
                    ft.FilledButton(
                        content=t("discounting.apply_wacc"),
                        icon=ft.Icons.CHECK,
                        on_click=_apply_wacc,
                        style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
                    ),
                ],
            ),
        ]

    def update_state(self) -> None:
        """Rebuild Taxes or Discounting controls."""
        self.control.bgcolor = self._state.tokens.app_bg
        if self._state.selected_node_id == "discounting":
            self._body.controls = self._build_discounting()
        else:
            self._body.controls = self._build_taxes()
