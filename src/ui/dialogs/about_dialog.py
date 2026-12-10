"""About TOP modal dialog featuring the full TOP wordmark logo."""

from __future__ import annotations

import flet as ft

from ui.state.app_state import AppState
from ui.theme import get_logo_asset


def open_about_dialog(page: ft.Page, state: AppState, *, version: str) -> None:
    """Open the modal About TOP dialog displaying the full wordmark and metadata."""
    t = state.i18n.t
    tokens = state.tokens

    wordmark = ft.Image(
        src=get_logo_asset("wordmark", state.theme_mode),
        height=190,
        fit=ft.BoxFit.CONTAIN,
        semantics_label="TOP Logo",
    )

    def _close(_event: ft.Event[ft.TextButton]) -> None:
        page.pop_dialog()

    dialog = ft.AlertDialog(
        modal=True,
        bgcolor=tokens.surface,
        content=ft.Container(
            width=440,
            padding=ft.Padding.only(top=8),
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                controls=[
                    wordmark,
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                        border_radius=12,
                        bgcolor=tokens.selected_bg,
                        content=ft.Text(
                            t("dialog.about.version", version=version),
                            size=11.5,
                            weight=ft.FontWeight.W_600,
                            color=tokens.primary,
                        ),
                    ),
                    ft.Text(
                        t("dialog.about.tagline"),
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color=tokens.text_primary,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        t("dialog.about.desc"),
                        size=12,
                        color=tokens.text_secondary,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        ),
        actions=[
            ft.TextButton(content=t("common.close"), on_click=_close),
        ],
    )
    page.show_dialog(dialog)
