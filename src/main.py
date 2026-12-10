"""Flet application entrypoint for TOP (توجیه اقتصادی پروژه)."""

from __future__ import annotations

import contextlib
import datetime
import sys
from pathlib import Path

import flet as ft

from core import __version__
from core.domain import Project
from core.storage import StorageError, get_repository
from i18n.manager import format_jalali_date, format_number, format_period_year
from ui.components import ModeSwitcher, NavTree, StatusBar, TopBar
from ui.dialogs import open_about_dialog, open_export_dialog, open_project_manager_dialog
from ui.state.app_state import (
    PREF_CALENDAR,
    PREF_LANGUAGE,
    PREF_LAST_PROJECT_ID,
    PREF_PERSIAN_DIGITS,
    PREF_THEME,
    AppState,
)
from ui.theme import FONT_ASSETS, NodeStatus, build_flet_theme
from ui.views import ChartsView, DataInputView, ProjectSetupView, ResultsView, TaxesDiscountView

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_STATUS_ORDER: tuple[NodeStatus, ...] = ("empty", "populated", "valid", "warning", "error")
_SAMPLE_DATE = datetime.date(2026, 3, 21)


class WorkspacePlaceholder:
    """Placeholder panel for modes not yet connected (`calculate`, `results`, `charts`)."""

    def __init__(self, state: AppState) -> None:
        self._state = state
        self._badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=4),
            border_radius=12,
            content=ft.Text(size=12, weight=ft.FontWeight.W_600),
        )
        self._title = ft.Text(size=20, weight=ft.FontWeight.BOLD)
        self._subtitle = ft.Text(size=13)
        self._description = ft.Text(size=14)
        self._header_card = ft.Container(
            padding=20,
            border_radius=8,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[self._title, self._badge],
                    ),
                    self._subtitle,
                    ft.Divider(height=1),
                    self._description,
                ],
            ),
        )

        self._preview_title = ft.Text(size=14, weight=ft.FontWeight.BOLD)
        self._preview_grid = ft.ResponsiveRow(spacing=12, run_spacing=12)
        self._preview_card = ft.Container(
            padding=20,
            border_radius=8,
            content=ft.Column(
                spacing=12,
                controls=[self._preview_title, self._preview_grid],
            ),
        )

        self._legend_title = ft.Text(size=14, weight=ft.FontWeight.BOLD)
        self._legend_row = ft.Row(wrap=True, spacing=16, run_spacing=8)
        self._legend_card = ft.Container(
            padding=16,
            border_radius=8,
            content=ft.Column(
                spacing=10,
                controls=[self._legend_title, self._legend_row],
            ),
        )

        self.control = ft.Container(
            expand=True,
            padding=20,
            content=ft.Column(
                spacing=16,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                controls=[self._header_card, self._preview_card, self._legend_card],
            ),
        )
        self.update_state()

    def _preview_tile(self, label: str, value: str, *, is_negative: bool = False) -> ft.Container:
        tokens = self._state.tokens
        return ft.Container(
            col={"xs": 12, "sm": 6, "lg": 3},
            padding=12,
            border_radius=6,
            bgcolor=tokens.surface_subtle,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Text(label, size=12, color=tokens.text_secondary),
                    ft.Text(
                        value,
                        size=15,
                        weight=ft.FontWeight.W_600,
                        color=tokens.negative if is_negative else tokens.text_primary,
                    ),
                ],
            ),
        )

    def update_state(self) -> None:
        """Refresh placeholder cards, preview values, and colors from `AppState`."""
        t = self._state.i18n.t
        tokens = self._state.tokens

        self.control.bgcolor = tokens.app_bg

        for card in (self._header_card, self._preview_card, self._legend_card):
            card.bgcolor = tokens.surface
            card.border = ft.Border.all(1, tokens.grid_border)

        self._badge.bgcolor = tokens.selected_bg
        badge_text = self._badge.content
        assert isinstance(badge_text, ft.Text)
        badge_text.value = t("workspace.placeholder_badge")
        badge_text.color = tokens.primary

        selected = self._state.selected_node()
        node_label = t(selected.title_key) if selected is not None else self._state.selected_node_id
        mode_label = t(f"mode.{self._state.mode}")

        self._title.value = node_label if self._state.mode == "data_input" else mode_label
        self._title.color = tokens.text_primary

        self._subtitle.value = (
            f"{t('workspace.active_mode')}: {mode_label}  ·  "
            f"{t('workspace.selected_module')}: {node_label}"
        )
        self._subtitle.color = tokens.text_secondary

        self._description.value = t(f"workspace.placeholder_desc.{self._state.mode}")
        self._description.color = tokens.text_primary

        date_str = (
            format_jalali_date(
                _SAMPLE_DATE,
                persian_digits=self._state.persian_digits,
                month_names=self._state.language == "fa",
            )
            if self._state.calendar == "jalali"
            else (
                format_number(2026, persian_digits=self._state.persian_digits).replace(",", "")
                + "-03-21"
            )
        )
        period_str = format_period_year(
            2026,
            calendar=self._state.calendar,
            persian_digits=self._state.persian_digits,
        )
        positive_str = format_number(
            123456.78,
            decimals=2,
            persian_digits=self._state.persian_digits,
        )
        negative_str = format_number(
            -1250.0,
            decimals=2,
            persian_digits=self._state.persian_digits,
            accounting_negative=True,
        )

        self._preview_title.value = t("workspace.preview_title")
        self._preview_title.color = tokens.text_primary
        self._preview_grid.controls = [
            self._preview_tile(t("workspace.preview_date_label"), date_str),
            self._preview_tile(t("workspace.preview_period_label"), period_str),
            self._preview_tile(t("workspace.preview_number_label"), positive_str),
            self._preview_tile(
                t("workspace.preview_negative_label"),
                negative_str,
                is_negative=True,
            ),
        ]

        self._legend_title.value = t("workspace.legend_title")
        self._legend_title.color = tokens.text_primary
        self._legend_row.controls = [
            ft.Row(
                spacing=6,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=10,
                        height=10,
                        border_radius=5,
                        bgcolor=tokens.status_dots.for_status(status),
                    ),
                    ft.Text(
                        t(f"status.dot.{status}"),
                        size=12,
                        color=tokens.text_secondary,
                    ),
                ],
            )
            for status in _STATUS_ORDER
        ]


async def _load_preferences(page: ft.Page, state: AppState) -> str | None:
    """Restore persisted language, theme, calendar, numeral prefs, and last project ID."""
    try:
        saved_lang = await page.shared_preferences.get(PREF_LANGUAGE)
        saved_theme = await page.shared_preferences.get(PREF_THEME)
        saved_calendar = await page.shared_preferences.get(PREF_CALENDAR)
        saved_digits = await page.shared_preferences.get(PREF_PERSIAN_DIGITS)
        last_project_id = await page.shared_preferences.get(PREF_LAST_PROJECT_ID)
    except Exception:
        return None

    if isinstance(saved_lang, str):
        state.set_language(saved_lang, sync_defaults=False)
    if isinstance(saved_theme, str):
        state.set_theme_mode(saved_theme)
    if isinstance(saved_calendar, str):
        state.set_calendar(saved_calendar)
    elif isinstance(saved_lang, str):
        state.set_calendar("jalali" if saved_lang == "fa" else "gregorian")
    if isinstance(saved_digits, bool):
        state.set_persian_digits(saved_digits)
    elif isinstance(saved_lang, str):
        state.set_persian_digits(saved_lang == "fa")

    return last_project_id if isinstance(last_project_id, str) else None


async def _save_pref(page: ft.Page, key: str, value: str | bool) -> None:
    with contextlib.suppress(Exception):
        await page.shared_preferences.set(key, value)


async def main(page: ft.Page) -> None:
    """Configure the Flet page and mount the TOP application shell."""
    state = AppState()
    repository = get_repository(is_web=bool(page.web and sys.platform == "emscripten"))

    def handle_resize(event: ft.PageResizeEvent) -> None:
        if state.set_viewport_width(event.width) and not state.is_compact:
            page.run_task(page.close_drawer)

    # Register resize listener before any `await` so initial connect events are not missed.
    page.on_resize = handle_resize
    if page.width:
        state.set_viewport_width(page.width)

    page.fonts = FONT_ASSETS
    page.theme = build_flet_theme("light")
    page.dark_theme = build_flet_theme("dark")

    last_project_id = await _load_preferences(page, state)
    if page.width:
        state.set_viewport_width(page.width)

    # Restore last project or persist initial default study
    if last_project_id:
        try:
            loaded = await repository.get(last_project_id)
            state.load_project(loaded, mark_clean=True)
            state.mark_saved(loaded.updated_at)
        except StorageError:
            last_project_id = None

    if not last_project_id:
        try:
            summaries = await repository.list_projects()
            if summaries:
                loaded = await repository.get(summaries[0].id)
                state.load_project(loaded, mark_clean=True)
                state.mark_saved(loaded.updated_at)
                await _save_pref(page, PREF_LAST_PROJECT_ID, loaded.id)
            else:
                saved = await repository.save(state.project)
                state.mark_saved(saved.updated_at)
                await _save_pref(page, PREF_LAST_PROJECT_ID, saved.id)
        except StorageError as err:
            state.set_storage_error(str(err))

    async def _autosave_async(proj: Project) -> None:
        state.mark_saving(True)
        try:
            saved = await repository.save(proj)
            await _save_pref(page, PREF_LAST_PROJECT_ID, saved.id)
            state.mark_saved(saved.updated_at)
        except StorageError as err:
            state.set_storage_error(str(err))

    def schedule_autosave(proj: Project) -> None:
        page.run_task(_autosave_async, proj)

    def show_toast(message: str) -> None:
        tokens = state.tokens
        page.show_dialog(
            ft.SnackBar(
                content=ft.Text(message, color=tokens.on_primary),
                bgcolor=tokens.primary,
                behavior=ft.SnackBarBehavior.FLOATING,
                width=380,
            )
        )

    state.on_autosave = schedule_autosave
    state.on_toast = show_toast

    async def handle_open_drawer(_event: ft.Event[ft.IconButton]) -> None:
        await page.show_drawer()  # type: ignore[no-untyped-call]

    def handle_drawer_select(_node_id: str) -> None:
        page.run_task(page.close_drawer)

    def handle_open_projects(_event: ft.Event[ft.TextButton]) -> None:
        open_project_manager_dialog(
            page,
            state,
            repository,
            on_project_activated=lambda pid: page.run_task(
                _save_pref, page, PREF_LAST_PROJECT_ID, pid
            ),
        )

    def handle_open_about(_event: ft.Event[ft.Container]) -> None:
        open_about_dialog(page, state, version=__version__)

    def handle_open_export(_event: ft.Event[ft.TextButton]) -> None:
        open_export_dialog(page, state)

    def handle_undo(_event: ft.Event[ft.IconButton] | None = None) -> None:
        state.perform_undo()

    def handle_redo(_event: ft.Event[ft.IconButton] | None = None) -> None:
        state.perform_redo()

    def handle_keyboard(event: ft.KeyboardEvent) -> None:
        if not (event.ctrl or event.meta):
            return
        key = (event.key or "").lower()
        if key == "z" and event.shift:
            state.perform_redo()
        elif key == "z":
            state.perform_undo()
        elif key == "y":
            state.perform_redo()

    page.on_keyboard_event = handle_keyboard

    def handle_toggle_language(_event: ft.ControlEvent) -> None:
        lang = state.toggle_language()
        page.run_task(_save_pref, page, PREF_LANGUAGE, lang)
        page.run_task(_save_pref, page, PREF_CALENDAR, state.calendar)
        page.run_task(_save_pref, page, PREF_PERSIAN_DIGITS, state.persian_digits)

    def handle_toggle_theme(_event: ft.ControlEvent) -> None:
        theme = state.toggle_theme()
        page.run_task(_save_pref, page, PREF_THEME, theme)

    def handle_toggle_calendar(_event: ft.ControlEvent) -> None:
        cal = state.toggle_calendar()
        page.run_task(_save_pref, page, PREF_CALENDAR, cal)

    def handle_toggle_digits(_event: ft.ControlEvent) -> None:
        digits = state.toggle_persian_digits()
        page.run_task(_save_pref, page, PREF_PERSIAN_DIGITS, digits)

    top_bar = TopBar(
        state,
        on_open_drawer=handle_open_drawer,
        on_open_about=handle_open_about,
        on_open_projects=handle_open_projects,
        on_open_export=handle_open_export,
        on_undo=handle_undo,
        on_redo=handle_redo,
        on_toggle_language=handle_toggle_language,
        on_toggle_theme=handle_toggle_theme,
        on_toggle_calendar=handle_toggle_calendar,
        on_toggle_digits=handle_toggle_digits,
    )
    mode_switcher = ModeSwitcher(state)
    nav_tree = NavTree(state, page=page, on_drawer_select=handle_drawer_select)
    setup_view = ProjectSetupView(state, page=page)
    data_input_view = DataInputView(state, page=page)
    taxes_discount_view = TaxesDiscountView(state)
    results_view = ResultsView(state, page=page)
    charts_view = ChartsView(state, page=page)
    placeholder_view = WorkspacePlaceholder(state)
    workspace_host = ft.Container(expand=True, content=setup_view.control)
    status_bar = StatusBar(state, version=__version__)
    vertical_divider = ft.VerticalDivider(width=1, thickness=1)

    def apply_state() -> None:
        t = state.i18n.t
        tokens = state.tokens

        page.title = f"{t('app.title')} — {t('app.subtitle')}"
        page.rtl = state.rtl
        page.theme_mode = ft.ThemeMode.DARK if state.theme_mode == "dark" else ft.ThemeMode.LIGHT
        page.bgcolor = tokens.app_bg
        page.drawer = nav_tree.drawer

        top_bar.update_state()
        mode_switcher.update_state()
        nav_tree.update_state()
        status_bar.update_state()

        if state.mode == "data_input":
            mod = state.selected_node_id
            if mod in ("setup", "currency"):
                setup_view.update_state()
                workspace_host.content = setup_view.control
            elif mod in ("taxes", "discounting"):
                taxes_discount_view.update_state()
                workspace_host.content = taxes_discount_view.control
            else:
                data_input_view.update_state()
                workspace_host.content = data_input_view.control
        elif state.mode == "results":
            results_view.update_state()
            workspace_host.content = results_view.control
        elif state.mode == "charts":
            charts_view.update_state()
            workspace_host.content = charts_view.control
        else:
            placeholder_view.update_state()
            workspace_host.content = placeholder_view.control

        vertical_divider.visible = not state.is_compact
        vertical_divider.color = tokens.grid_border
        page.update()

    state.subscribe(apply_state)

    page.padding = 0
    page.spacing = 0
    page.add(
        ft.Column(
            spacing=0,
            expand=True,
            controls=[
                top_bar.control,
                mode_switcher.control,
                ft.Row(
                    spacing=0,
                    expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        nav_tree.control,
                        vertical_divider,
                        workspace_host,
                    ],
                ),
                status_bar.control,
            ],
        )
    )
    apply_state()


if __name__ == "__main__":
    assets_dir = str(_ASSETS_DIR) if _ASSETS_DIR.exists() else "assets"
    ft.run(main, assets_dir=assets_dir)
