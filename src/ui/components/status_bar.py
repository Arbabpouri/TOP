"""Bottom status bar showing calculation state, balance check, persistence, and locale."""

from __future__ import annotations

import flet as ft

from ui.state.app_state import AppState


class StatusBar:
    """Persistent bottom status bar for shell metadata and model health indicators."""

    def __init__(self, state: AppState, *, version: str) -> None:
        self._state = state
        self._version = version

        self._calc_icon = ft.Icon(ft.Icons.INFO_OUTLINE, size=14)
        self._calc_text = ft.Text(size=12, max_lines=1, no_wrap=True)
        self._balance_icon = ft.Icon(ft.Icons.BALANCE, size=14)
        self._balance_text = ft.Text(size=12, max_lines=1, no_wrap=True)
        self._storage_icon = ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=14)
        self._storage_text = ft.Text(size=12, max_lines=1, no_wrap=True)
        self._calendar_text = ft.Text(size=12, max_lines=1, no_wrap=True)
        self._locale_text = ft.Text(size=12, max_lines=1, no_wrap=True)
        self._version_text = ft.Text(size=12, max_lines=1, no_wrap=True)

        self.control = ft.Container(
            height=32,
            padding=ft.Padding.symmetric(horizontal=12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=14,
                        expand=True,
                        scroll=ft.ScrollMode.AUTO,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=4,
                                tight=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[self._calc_icon, self._calc_text],
                            ),
                            ft.Row(
                                spacing=4,
                                tight=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[self._balance_icon, self._balance_text],
                            ),
                            ft.Row(
                                spacing=4,
                                tight=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[self._storage_icon, self._storage_text],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=12,
                        tight=True,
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
        """Refresh status bar labels and semantic colors from `AppState`."""
        t = self._state.i18n.t
        tokens = self._state.tokens

        self.control.bgcolor = tokens.statusbar_bg
        self.control.border = ft.Border(
            top=ft.BorderSide(1.2, ft.Colors.with_opacity(0.55, tokens.brand_gold))
        )

        # 1) Calculation state
        calc_state = self._state.calc_state
        if calc_state == "up_to_date":
            self._calc_text.value = t("statusbar.calc_up_to_date")
            self._calc_text.color = tokens.status_dots.valid
            self._calc_icon.icon = ft.Icons.VERIFIED_OUTLINED
            self._calc_icon.color = tokens.status_dots.valid
        elif calc_state == "stale":
            self._calc_text.value = t("statusbar.calc_stale")
            self._calc_text.color = tokens.status_dots.warning
            self._calc_icon.icon = ft.Icons.UPDATE
            self._calc_icon.color = tokens.status_dots.warning
        elif calc_state == "error":
            self._calc_text.value = t("statusbar.calc_error")
            self._calc_text.color = tokens.negative
            self._calc_icon.icon = ft.Icons.ERROR_OUTLINE
            self._calc_icon.color = tokens.negative
        else:
            self._calc_text.value = t("statusbar.calc_idle")
            self._calc_text.color = tokens.text_secondary
            self._calc_icon.icon = ft.Icons.INFO_OUTLINE
            self._calc_icon.color = tokens.text_secondary

        # 2) Balance sheet verification state
        if calc_state == "error" and self._state.calc_error_period is not None:
            var_val = self._state.calc_error_variance or 0.0
            self._balance_text.value = t(
                "statusbar.balance_fail",
                period=self._state.calc_error_period,
                variance=f"{var_val:.2e}",
            )
            self._balance_text.color = tokens.negative
            self._balance_icon.color = tokens.negative
        elif self._state.calc_results is not None:
            res = self._state.calc_results
            var_str = f"{res.max_balance_variance:.2e}"
            if res.balance_verified:
                self._balance_text.value = t("statusbar.balance_ok", variance=var_str)
                self._balance_text.color = tokens.status_dots.valid
                self._balance_icon.color = tokens.status_dots.valid
            else:
                self._balance_text.value = t(
                    "statusbar.balance_fail",
                    period=1,
                    variance=var_str,
                )
                self._balance_text.color = tokens.negative
                self._balance_icon.color = tokens.negative
        else:
            self._balance_text.value = t("statusbar.balance_pending")
            self._balance_text.color = tokens.text_secondary
            self._balance_icon.color = tokens.text_secondary

        # 3) Storage status
        if self._state.storage_error:
            self._storage_text.value = self._state.storage_error
            self._storage_text.color = tokens.negative
            self._storage_icon.color = tokens.negative
        elif self._state.saving:
            self._storage_text.value = t("statusbar.saving")
            self._storage_text.color = tokens.text_secondary
            self._storage_icon.color = tokens.text_secondary
        elif self._state.dirty:
            self._storage_text.value = t("statusbar.unsaved")
            self._storage_text.color = tokens.status_dots.warning
            self._storage_icon.color = tokens.status_dots.warning
        elif self._state.last_saved_at is not None:
            self._storage_text.value = t("statusbar.saved")
            self._storage_text.color = tokens.status_dots.valid
            self._storage_icon.color = tokens.status_dots.valid
        else:
            self._storage_text.value = t("statusbar.balance_pending")
            self._storage_text.color = tokens.text_secondary
            self._storage_icon.color = tokens.text_secondary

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
