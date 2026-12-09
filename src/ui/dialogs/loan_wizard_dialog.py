"""Loan facility wizard dialog for configuring debt terms and disbursements."""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

import flet as ft

from core.domain import (
    BilingualText,
    IDCMode,
    LoanFacility,
    RepaymentType,
    collect_node_ids,
)
from i18n.manager import parse_localized_number
from ui.state.app_state import AppState
from ui.state.undo import slugify_node_id


def open_loan_wizard_dialog(
    page: ft.Page,
    state: AppState,
    *,
    existing: LoanFacility | None = None,
    on_save: Callable[[LoanFacility], None],
) -> None:
    """Open modal wizard to create or edit a `LoanFacility`."""
    t = state.i18n.t
    tokens = state.tokens
    project = state.project

    currencies = [project.currency.reference_currency] + [
        c.code for c in project.currency.secondary_currencies
    ]

    en_field = ft.TextField(
        label=t("dialog.loan.name_en"),
        value=existing.label.en if existing else t("dialog.loan.default_name_en"),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    fa_field = ft.TextField(
        label=t("dialog.loan.name_fa"),
        value=existing.label.fa if existing else t("dialog.loan.default_name_fa"),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    ccy_dropdown = ft.Dropdown(
        label=t("inspector.currency"),
        value=existing.currency if existing else project.currency.reference_currency,
        options=[ft.DropdownOption(key=code, text=code) for code in currencies],
    )
    principal_field = ft.TextField(
        label=t("dialog.loan.principal"),
        value=str(existing.principal if existing else 500000),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    rate_field = ft.TextField(
        label=t("dialog.loan.interest_pct"),
        value=f"{(existing.interest_rate if existing else 0.08) * 100:.2f}",
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    upfront_field = ft.TextField(
        label=t("dialog.loan.upfront_pct"),
        value=f"{(existing.upfront_fee_rate if existing else 0.0) * 100:.2f}",
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    commit_field = ft.TextField(
        label=t("dialog.loan.commitment_pct"),
        value=f"{(existing.commitment_fee_rate if existing else 0.0) * 100:.2f}",
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    grace_field = ft.TextField(
        label=t("dialog.loan.grace_periods"),
        value=str(existing.grace_periods if existing else 1),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    repay_periods_field = ft.TextField(
        label=t("dialog.loan.repayment_periods"),
        value=str(existing.repayment_periods if existing else 5),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    repay_type_dropdown = ft.Dropdown(
        label=t("dialog.loan.repayment_type"),
        value=existing.repayment_type if existing else "equal_principal",
        options=[
            ft.DropdownOption(key="equal_principal", text=t("loan.repay.equal_principal")),
            ft.DropdownOption(key="annuity", text=t("loan.repay.annuity")),
            ft.DropdownOption(key="bullet", text=t("loan.repay.bullet")),
            ft.DropdownOption(key="custom", text=t("loan.repay.custom")),
        ],
    )
    idc_dropdown = ft.Dropdown(
        label=t("dialog.loan.idc_mode"),
        value=existing.idc_mode if existing else "capitalize",
        options=[
            ft.DropdownOption(key="capitalize", text=t("loan.idc.capitalize")),
            ft.DropdownOption(key="expense", text=t("loan.idc.expense")),
        ],
    )
    disb_text = (
        ", ".join(f"{p}:{amt:g}" for p, amt in sorted(existing.disbursement_by_period.items()))
        if existing and existing.disbursement_by_period
        else ""
    )
    disb_field = ft.TextField(
        label=t("dialog.loan.disbursements"),
        hint_text="1:250000, 2:250000",
        value=disb_text,
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    error_label = ft.Text(size=12, color=tokens.negative, visible=False)

    def handle_cancel(_event: ft.Event[ft.TextButton]) -> None:
        page.pop_dialog()

    def handle_save(_event: ft.Event[ft.Button]) -> None:
        try:
            principal = parse_localized_number(principal_field.value or "0")
            interest_rate = parse_localized_number(rate_field.value or "0") / 100.0
            upfront = parse_localized_number(upfront_field.value or "0") / 100.0
            commit = parse_localized_number(commit_field.value or "0") / 100.0
            grace = int(parse_localized_number(grace_field.value or "0"))
            repay_periods = int(parse_localized_number(repay_periods_field.value or "1"))

            disb_map: dict[int, float] = {}
            raw_disb = (disb_field.value or "").strip()
            if raw_disb:
                for chunk in raw_disb.split(","):
                    if ":" not in chunk:
                        raise ValueError("Invalid disbursement format")
                    p_str, amt_str = chunk.split(":", 1)
                    disb_map[int(parse_localized_number(p_str))] = parse_localized_number(amt_str)
            elif principal > 0:
                disb_map = {1: principal}

            existing_ids = {loan.id for loan in project.financing.loans}
            existing_ids.update(collect_node_ids(project.tree))
            loan_id = (
                existing.id
                if existing is not None
                else slugify_node_id(en_field.value or "loan", existing_ids, prefix="loan")
            )
            en_name = (en_field.value or "").strip() or "Loan"
            fa_name = (fa_field.value or "").strip() or en_name

            repay_type = cast(RepaymentType, repay_type_dropdown.value or "equal_principal")
            custom_repays = existing.custom_repayments if existing else {}
            if repay_type == "custom" and principal > 0 and not custom_repays:
                n_c = project.horizon.construction_periods
                custom_repays = {n_c + 1: principal}

            loan = LoanFacility(
                id=loan_id,
                label=BilingualText(en=en_name, fa=fa_name),
                currency=ccy_dropdown.value or project.currency.reference_currency,
                enabled=existing.enabled if existing else True,
                principal=principal,
                disbursement_by_period=disb_map,
                interest_rate=interest_rate,
                upfront_fee_rate=upfront,
                commitment_fee_rate=commit,
                grace_periods=grace,
                repayment_periods=repay_periods,
                repayment_type=repay_type,
                custom_repayments=custom_repays,
                idc_mode=cast(IDCMode, idc_dropdown.value or "capitalize"),
            )
        except Exception as exc:
            error_label.value = f"{t('dialog.loan.invalid')}: {exc}"
            error_label.visible = True
            page.update()
            return

        page.pop_dialog()
        on_save(loan)

    dialog = ft.AlertDialog(
        modal=True,
        scrollable=True,
        bgcolor=tokens.surface,
        title=ft.Text(
            t("dialog.loan.edit_title" if existing else "dialog.loan.add_title"),
            color=tokens.text_primary,
            weight=ft.FontWeight.BOLD,
        ),
        content=ft.Container(
            width=480,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, content=en_field),
                            ft.Container(expand=True, content=fa_field),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, content=ccy_dropdown),
                            ft.Container(expand=True, content=principal_field),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, content=rate_field),
                            ft.Container(expand=True, content=upfront_field),
                            ft.Container(expand=True, content=commit_field),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, content=grace_field),
                            ft.Container(expand=True, content=repay_periods_field),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, content=repay_type_dropdown),
                            ft.Container(expand=True, content=idc_dropdown),
                        ],
                    ),
                    disb_field,
                    error_label,
                ],
            ),
        ),
        actions=[
            ft.TextButton(content=t("common.cancel"), on_click=handle_cancel),
            ft.FilledButton(
                content=t("common.save"),
                on_click=handle_save,
                style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
            ),
        ],
    )
    page.show_dialog(dialog)
