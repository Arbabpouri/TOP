"""TSV paste dialog supporting Excel/Sheets tabular paste and Persian/Latin digits."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from ui.state.app_state import AppState
from ui.state.undo import parse_tsv_matrix


def open_paste_tsv_dialog(
    page: ft.Page,
    state: AppState,
    *,
    on_apply: Callable[[list[list[float]]], None],
) -> None:
    """Open a modal dialog to paste tab-separated numbers into the active grid."""
    t = state.i18n.t
    tokens = state.tokens

    input_field = ft.TextField(
        multiline=True,
        min_lines=6,
        max_lines=10,
        hint_text=t("dialog.paste_tsv.hint"),
        border_color=tokens.grid_border,
        color=tokens.text_primary,
        bgcolor=tokens.surface_subtle,
    )
    error_label = ft.Text(size=12, color=tokens.negative, visible=False)

    def handle_cancel(_event: ft.Event[ft.TextButton]) -> None:
        page.pop_dialog()

    def handle_apply(_event: ft.Event[ft.Button]) -> None:
        raw = input_field.value or ""
        try:
            matrix = parse_tsv_matrix(raw)
        except ValueError:
            error_label.value = t("dialog.paste_tsv.invalid")
            error_label.visible = True
            page.update()
            return
        if not matrix:
            error_label.value = t("dialog.paste_tsv.empty")
            error_label.visible = True
            page.update()
            return
        page.pop_dialog()
        on_apply(matrix)

    dialog = ft.AlertDialog(
        modal=True,
        bgcolor=tokens.surface,
        title=ft.Text(
            t("dialog.paste_tsv.title"),
            color=tokens.text_primary,
            weight=ft.FontWeight.BOLD,
        ),
        content=ft.Container(
            width=460,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Text(t("dialog.paste_tsv.desc"), size=12, color=tokens.text_secondary),
                    input_field,
                    error_label,
                ],
            ),
        ),
        actions=[
            ft.TextButton(content=t("common.cancel"), on_click=handle_cancel),
            ft.FilledButton(
                content=t("dialog.paste_tsv.apply"),
                on_click=handle_apply,
                style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
            ),
        ],
    )
    page.show_dialog(dialog)
