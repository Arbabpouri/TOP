"""Application top bar with brand, responsive drawer button, and quick toggles."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import flet as ft

from ui.state.app_state import AppState
from ui.theme import get_logo_asset


class TopBar:
    """Top application bar displaying project identity and global shell controls."""

    def __init__(
        self,
        state: AppState,
        *,
        on_open_drawer: Callable[[Any], Any],
        on_open_about: Callable[[Any], Any] | None = None,
        on_open_projects: Callable[[Any], Any] | None = None,
        on_open_export: Callable[[Any], Any] | None = None,
        on_undo: Callable[[Any], Any] | None = None,
        on_redo: Callable[[Any], Any] | None = None,
        on_toggle_language: Callable[[Any], Any],
        on_toggle_theme: Callable[[Any], Any],
        on_toggle_calendar: Callable[[Any], Any],
        on_toggle_digits: Callable[[Any], Any],
    ) -> None:
        self._state = state
        self._on_open_drawer = on_open_drawer
        self._on_open_about = on_open_about
        self._on_open_projects = on_open_projects
        self._on_open_export = on_open_export
        self._on_undo = on_undo
        self._on_redo = on_redo
        self._on_toggle_language = on_toggle_language
        self._on_toggle_theme = on_toggle_theme
        self._on_toggle_calendar = on_toggle_calendar
        self._on_toggle_digits = on_toggle_digits

        self._menu_btn = ft.IconButton(
            icon=ft.Icons.MENU,
            on_click=self._on_open_drawer,
        )
        self._brand_logo = ft.Image(
            src=get_logo_asset("mark", "dark"),
            width=28,
            height=28,
            fit=ft.BoxFit.CONTAIN,
            semantics_label="TOP Logo",
        )
        self._brand_text = ft.Text(
            weight=ft.FontWeight.BOLD,
            size=14,
            max_lines=1,
            no_wrap=True,
        )
        self._brand_badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            border_radius=8,
            ink=self._on_open_about is not None,
            on_click=self._on_open_about,
            content=ft.Row(
                spacing=7,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[self._brand_logo, self._brand_text],
            ),
        )
        self._project_title = ft.Text(
            size=14,
            weight=ft.FontWeight.W_500,
            max_lines=1,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
        )
        self._projects_btn = ft.TextButton(
            icon=ft.Icons.FOLDER_OPEN,
            on_click=self._on_open_projects,
        )
        self._export_btn = ft.TextButton(
            icon=ft.Icons.DOWNLOAD_OUTLINED,
            on_click=self._on_open_export,
        )
        self._undo_btn = ft.IconButton(icon=ft.Icons.UNDO, on_click=self._on_undo)
        self._redo_btn = ft.IconButton(icon=ft.Icons.REDO, on_click=self._on_redo)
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

        self._action_divider = ft.Container(width=1, height=20)

        self.control = ft.Container(
            height=54,
            padding=ft.Padding.symmetric(horizontal=14),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=10,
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
                        tight=True,
                        scroll=ft.ScrollMode.AUTO,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self._projects_btn,
                            self._export_btn,
                            self._undo_btn,
                            self._redo_btn,
                            self._action_divider,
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
        self.control.border = ft.Border(bottom=ft.BorderSide(2.5, tokens.brand_gold))
        self._action_divider.bgcolor = ft.Colors.with_opacity(0.32, tokens.brand_gold)

        self._menu_btn.visible = self._state.is_compact
        self._menu_btn.icon_color = tokens.topbar_text
        self._menu_btn.tooltip = t("topbar.menu_tooltip")

        self._brand_logo.src = get_logo_asset("mark", "dark")
        self._brand_text.value = t("app.title")
        self._brand_text.color = (
            tokens.brand_gold if self._state.theme_mode == "dark" else "#FCD34D"
        )
        self._brand_badge.bgcolor = ft.Colors.with_opacity(0.10, tokens.brand_gold)
        self._brand_badge.border = ft.Border.all(1, ft.Colors.with_opacity(0.50, tokens.brand_gold))
        self._brand_badge.tooltip = (
            t("topbar.about_tooltip") if self._on_open_about is not None else None
        )

        dirty_mark = " *" if self._state.dirty else ""
        title_text = self._state.project.name.get(self._state.language)
        self._project_title.value = f"{title_text}{dirty_mark}"
        self._project_title.color = tokens.topbar_text

        btn_style = ft.ButtonStyle(
            color=tokens.topbar_text,
            padding=ft.Padding.symmetric(horizontal=8, vertical=0),
            visual_density=ft.VisualDensity.COMPACT,
            text_style=ft.TextStyle(size=12.5, weight=ft.FontWeight.W_500),
        )
        disabled_topbar_fg = ft.Colors.with_opacity(0.38, tokens.topbar_text)

        self._projects_btn.visible = self._on_open_projects is not None
        self._projects_btn.content = ft.Text(t("topbar.projects"), max_lines=1, no_wrap=True)
        self._projects_btn.tooltip = t("topbar.projects_tooltip")
        self._projects_btn.style = btn_style

        self._export_btn.visible = self._on_open_export is not None
        self._export_btn.content = ft.Text(t("topbar.export"), max_lines=1, no_wrap=True)
        self._export_btn.tooltip = t("topbar.export_tooltip")
        self._export_btn.style = btn_style

        self._undo_btn.visible = self._on_undo is not None
        self._undo_btn.disabled = not self._state.undo.can_undo
        self._undo_btn.icon_color = (
            tokens.topbar_text if self._state.undo.can_undo else disabled_topbar_fg
        )
        self._undo_btn.tooltip = t("topbar.undo_tooltip")

        self._redo_btn.visible = self._on_redo is not None
        self._redo_btn.disabled = not self._state.undo.can_redo
        self._redo_btn.icon_color = (
            tokens.topbar_text if self._state.undo.can_redo else disabled_topbar_fg
        )
        self._redo_btn.tooltip = t("topbar.redo_tooltip")

        self._digits_btn.content = ft.Text(
            t("topbar.digits_persian" if self._state.persian_digits else "topbar.digits_latin"),
            max_lines=1,
            no_wrap=True,
        )
        self._digits_btn.tooltip = t("topbar.digits_tooltip")
        self._digits_btn.style = btn_style

        self._calendar_btn.content = ft.Text(
            t(
                "topbar.calendar_jalali"
                if self._state.calendar == "jalali"
                else "topbar.calendar_gregorian"
            ),
            max_lines=1,
            no_wrap=True,
        )
        self._calendar_btn.tooltip = t("topbar.calendar_tooltip")
        self._calendar_btn.style = btn_style

        self._lang_btn.content = ft.Text(t("topbar.language_toggle"), max_lines=1, no_wrap=True)
        self._lang_btn.tooltip = t("topbar.language_tooltip")
        self._lang_btn.style = btn_style

        self._theme_btn.icon = (
            ft.Icons.LIGHT_MODE if self._state.theme_mode == "dark" else ft.Icons.DARK_MODE
        )
        self._theme_btn.icon_color = tokens.topbar_text
        self._theme_btn.tooltip = t("topbar.theme_tooltip")
