"""Application top bar with brand, responsive drawer button, and quick toggles."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import flet as ft

from ui.state.app_state import AppState


class TopBar:
    """Top application bar displaying project identity and global shell controls."""

    def __init__(
        self,
        state: AppState,
        *,
        on_open_drawer: Callable[[Any], Any],
        on_toggle_language: Callable[[Any], Any],
        on_toggle_theme: Callable[[Any], Any],
        on_toggle_calendar: Callable[[Any], Any],
        on_toggle_digits: Callable[[Any], Any],
    ) -> None:
        self._state = state
        self._on_open_drawer = on_open_drawer
        self._on_toggle_language = on_toggle_language
        self._on_toggle_theme = on_toggle_theme
        self._on_toggle_calendar = on_toggle_calendar
        self._on_toggle_digits = on_toggle_digits

        self._menu_btn = ft.IconButton(
            icon=ft.Icons.MENU,
            on_click=self._on_open_drawer,
        )
        self._brand_badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
            border_radius=4,
            content=ft.Text(weight=ft.FontWeight.BOLD, size=13),
        )
        self._project_title = ft.Text(
            size=14,
            weight=ft.FontWeight.W_500,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._digits_btn = ft.TextButton(on_click=self._on_toggle_digits)
        self._calendar_btn = ft.TextButton(
            icon=ft.Icons.CALENDAR_MONTH,
            on_click=self._on_toggle_calendar,
        )
        self._lang_btn = ft.TextButton(
            icon=ft.Icons.LANGUAGE,
            on_click=self._on_toggle_language,
        )
        self._theme_btn = ft.IconButton(on_click=self._on_toggle_theme)

        self.control = ft.Container(
            height=52,
            padding=ft.Padding.symmetric(horizontal=12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        expand=True,
                        controls=[
                            self._menu_btn,
                            self._brand_badge,
                            self._project_title,
                        ],
                    ),
                    ft.Row(
                        spacing=2,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self._digits_btn,
                            self._calendar_btn,
                            self._lang_btn,
                            self._theme_btn,
                        ],
                    ),
                ],
            ),
        )
        self.update_state()

    def update_state(self) -> None:
        """Synchronize top bar labels, visibility, and colors from `AppState`."""
        t = self._state.i18n.t
        tokens = self._state.tokens

        self.control.bgcolor = tokens.topbar_bg
        self.control.border = ft.Border(bottom=ft.BorderSide(1, tokens.grid_border))

        self._menu_btn.visible = self._state.is_compact
        self._menu_btn.icon_color = tokens.topbar_text
        self._menu_btn.tooltip = t("topbar.menu_tooltip")

        self._brand_badge.bgcolor = tokens.action_accent
        brand_text = self._brand_badge.content
        assert isinstance(brand_text, ft.Text)
        brand_text.value = t("app.title")
        brand_text.color = tokens.on_primary

        self._project_title.value = t("app.untitled_project")
        self._project_title.color = tokens.topbar_text

        self._digits_btn.content = t(
            "topbar.digits_persian" if self._state.persian_digits else "topbar.digits_latin"
        )
        self._digits_btn.tooltip = t("topbar.digits_tooltip")
        self._digits_btn.style = ft.ButtonStyle(color=tokens.topbar_text)

        self._calendar_btn.content = t(
            "topbar.calendar_jalali"
            if self._state.calendar == "jalali"
            else "topbar.calendar_gregorian"
        )
        self._calendar_btn.tooltip = t("topbar.calendar_tooltip")
        self._calendar_btn.style = ft.ButtonStyle(color=tokens.topbar_text)

        self._lang_btn.content = t("topbar.language_toggle")
        self._lang_btn.tooltip = t("topbar.language_tooltip")
        self._lang_btn.style = ft.ButtonStyle(color=tokens.topbar_text)

        self._theme_btn.icon = (
            ft.Icons.LIGHT_MODE if self._state.theme_mode == "dark" else ft.Icons.DARK_MODE
        )
        self._theme_btn.icon_color = tokens.topbar_text
        self._theme_btn.tooltip = t("topbar.theme_tooltip")
