"""Bottom status bar showing calculation state, direction, calendar, and version."""

from __future__ import annotations

import flet as ft

from ui.state.app_state import AppState


class StatusBar:
    """Persistent bottom status bar for shell metadata and model health indicators."""

    def __init__(self, state: AppState, *, version: str) -> None:
        self._state = state
        self._version = version

        self._calc_text = ft.Text(size=12)
        self._balance_text = ft.Text(size=12)
        self._calendar_text = ft.Text(size=12)
        self._locale_text = ft.Text(size=12)
        self._version_text = ft.Text(size=12)

        self.control = ft.Container(
            height=32,
            padding=ft.Padding.symmetric(horizontal=12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=14,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=4,
                                tight=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Icon(ft.Icons.INFO_OUTLINE, size=14),
                                    self._calc_text,
                                ],
                            ),
                            ft.Row(
                                spacing=4,
                                tight=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=14),
                                    self._balance_text,
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self._calendar_text,
                            self._locale_text,
                            self._version_text,
                        ],
                    ),
                ],
            ),
        )
        self.update_state()

    def update_state(self) -> None:
        """Refresh status bar labels and colors from `AppState`."""
        t = self._state.i18n.t
        tokens = self._state.tokens

        self.control.bgcolor = tokens.statusbar_bg
        self.control.border = ft.Border(top=ft.BorderSide(1, tokens.grid_border))

        row = self.control.content
        assert isinstance(row, ft.Row)
        left_group = row.controls[0]
        assert isinstance(left_group, ft.Row)
        for item in left_group.controls:
            if isinstance(item, ft.Row) and isinstance(item.controls[0], ft.Icon):
                item.controls[0].color = tokens.text_secondary

        self._calc_text.value = t("statusbar.calc_idle")
        self._calc_text.color = tokens.text_secondary

        if self._state.storage_error:
            self._balance_text.value = self._state.storage_error
            self._balance_text.color = tokens.negative
        elif self._state.saving:
            self._balance_text.value = t("statusbar.saving")
            self._balance_text.color = tokens.text_secondary
        elif self._state.dirty:
            self._balance_text.value = t("statusbar.unsaved")
            self._balance_text.color = tokens.status_dots.warning
        elif self._state.last_saved_at is not None:
            self._balance_text.value = t("statusbar.saved")
            self._balance_text.color = tokens.status_dots.valid
        else:
            self._balance_text.value = t("statusbar.balance_pending")
            self._balance_text.color = tokens.text_secondary

        self._calendar_text.value = t(
            "topbar.calendar_jalali"
            if self._state.calendar == "jalali"
            else "topbar.calendar_gregorian"
        )
        self._calendar_text.color = tokens.text_secondary

        direction_key = "statusbar.direction_rtl" if self._state.rtl else "statusbar.direction_ltr"
        self._locale_text.value = f"{self._state.language.upper()} · {t(direction_key)}"
        self._locale_text.color = tokens.text_secondary

        self._version_text.value = t("statusbar.version", version=self._version)
        self._version_text.color = tokens.text_secondary
