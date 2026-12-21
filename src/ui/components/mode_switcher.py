"""COMFAR-style primary mode switcher (Data Input / Calculate / Results / Charts)."""

from __future__ import annotations

from typing import cast

import flet as ft

from ui.state.app_state import AppMode, AppState

_MODES: tuple[tuple[AppMode, str, ft.IconData], ...] = (
    ("data_input", "mode.data_input", ft.Icons.EDIT_NOTE),
    ("calculate", "mode.calculate", ft.Icons.PLAY_ARROW),
    ("results", "mode.results", ft.Icons.TABLE_CHART),
    ("charts", "mode.charts", ft.Icons.SHOW_CHART),
)


class ModeSwitcher:
    """Horizontal mode switcher bar for the four main application workflows."""

    def __init__(self, state: AppState) -> None:
        self._state = state
        self._buttons: dict[AppMode, ft.Container] = {}
        self._row = ft.Row(
            spacing=6,
            scroll=ft.ScrollMode.AUTO,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        for mode_id, _, icon_data in _MODES:
            icon = ft.Icon(icon_data, size=18)
            label = ft.Text(
                size=13,
                weight=ft.FontWeight.W_600,
                max_lines=1,
                no_wrap=True,
            )
            btn = ft.Container(
                data=mode_id,
                ink=True,
                border_radius=6,
                padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                on_click=self._handle_click,
                content=ft.Row(
                    spacing=6,
                    tight=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[icon, label],
                ),
            )
            self._buttons[mode_id] = btn
            self._row.controls.append(btn)

        self.control = ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            content=self._row,
        )
        self.update_state()

    def _handle_click(self, event: ft.Event[ft.Container]) -> None:
        mode = cast(AppMode, event.control.data)
        self._state.set_mode(mode)

    def update_state(self) -> None:
        """Refresh active button styling and localized mode labels."""
        t = self._state.i18n.t
        tokens = self._state.tokens

        self.control.bgcolor = tokens.surface
        self.control.border = ft.Border(bottom=ft.BorderSide(1, tokens.grid_border))

        for mode_id, title_key, _ in _MODES:
            btn = self._buttons[mode_id]
            active = self._state.mode == mode_id
            row = cast(ft.Row, btn.content)
            icon = cast(ft.Icon, row.controls[0])
            label = cast(ft.Text, row.controls[1])

            label.value = t(title_key)
            btn.bgcolor = tokens.selected_bg if active else tokens.surface_subtle
            btn.border = ft.Border.all(
                1.5 if active else 1,
                tokens.brand_gold if active else tokens.grid_border,
            )
            fg = tokens.brand_emerald if active else tokens.text_secondary
            icon.color = fg
            label.color = tokens.brand_gold_text if active else tokens.text_secondary
