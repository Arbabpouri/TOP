"""Collapsible model navigation tree (280 px desktop panel + responsive drawer)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import flet as ft

from ui.state.app_state import AppState, NavGroup, NavNode

_ICON_MAP: dict[str, ft.IconData] = {
    "tune": ft.Icons.TUNE,
    "currency_exchange": ft.Icons.CURRENCY_EXCHANGE,
    "precision_manufacturing": ft.Icons.PRECISION_MANUFACTURING,
    "trending_up": ft.Icons.TRENDING_UP,
    "receipt_long": ft.Icons.RECEIPT_LONG,
    "account_balance_wallet": ft.Icons.ACCOUNT_BALANCE_WALLET,
    "account_balance": ft.Icons.ACCOUNT_BALANCE,
    "percent": ft.Icons.PERCENT,
    "calculate": ft.Icons.CALCULATE,
    "analytics": ft.Icons.ANALYTICS,
}


class NavTree:
    """Collapsible 280 px COMFAR model tree with semantic status dots."""

    def __init__(
        self,
        state: AppState,
        *,
        on_drawer_select: Callable[[str], Any] | None = None,
    ) -> None:
        self._state = state
        self._on_drawer_select = on_drawer_select

        self._header_title = ft.Text(size=13, weight=ft.FontWeight.BOLD)
        self._collapse_btn = ft.IconButton(
            icon_size=18,
            on_click=self._handle_toggle_collapse,
        )
        self._header = ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[self._header_title, self._collapse_btn],
            ),
        )
        self._tree_column = ft.Column(
            spacing=4,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        self.control = ft.Container(
            padding=ft.Padding.only(bottom=8),
            content=ft.Column(
                spacing=0,
                expand=True,
                controls=[self._header, self._tree_column],
            ),
        )
        self.drawer = ft.NavigationDrawer(controls=[])
        self.update_state()

    def _handle_toggle_collapse(self, _event: ft.Event[ft.IconButton]) -> None:
        self._state.toggle_nav_collapsed()

    def _handle_toggle_group(self, event: ft.Event[ft.Container]) -> None:
        group_id = cast(str, event.control.data)
        self._state.toggle_group_collapsed(group_id)

    def _handle_select_node(self, event: ft.Event[ft.Container]) -> None:
        node_id = cast(str, event.control.data)
        self._state.select_node(node_id)

    def _handle_drawer_node_click(self, event: ft.Event[ft.Container]) -> None:
        node_id = cast(str, event.control.data)
        self._state.select_node(node_id)
        if self._on_drawer_select is not None:
            self._on_drawer_select(node_id)

    def _collapse_icon(self) -> ft.IconData:
        if self._state.rtl:
            return ft.Icons.CHEVRON_LEFT if self._state.nav_collapsed else ft.Icons.CHEVRON_RIGHT
        return ft.Icons.CHEVRON_RIGHT if self._state.nav_collapsed else ft.Icons.CHEVRON_LEFT

    def _group_arrow_icon(self, collapsed: bool) -> ft.IconData:
        if not collapsed:
            return ft.Icons.KEYBOARD_ARROW_DOWN
        return ft.Icons.KEYBOARD_ARROW_LEFT if self._state.rtl else ft.Icons.KEYBOARD_ARROW_RIGHT

    def _build_node_tile(
        self,
        node: NavNode,
        *,
        compact_icons_only: bool,
        in_drawer: bool,
    ) -> ft.Container:
        t = self._state.i18n.t
        tokens = self._state.tokens
        selected = self._state.selected_node_id == node.id
        dot_color = tokens.status_dots.for_status(node.status)
        icon_data = _ICON_MAP.get(node.icon_name, ft.Icons.TUNE)
        click_handler = self._handle_drawer_node_click if in_drawer else self._handle_select_node

        status_dot = ft.Container(
            width=8,
            height=8,
            border_radius=4,
            bgcolor=dot_color,
            tooltip=t(f"status.dot.{node.status}"),
        )

        if compact_icons_only:
            return ft.Container(
                data=node.id,
                ink=True,
                border_radius=6,
                padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                margin=ft.Margin.symmetric(horizontal=6, vertical=2),
                bgcolor=tokens.selected_bg if selected else None,
                tooltip=t(node.title_key),
                on_click=click_handler,
                content=ft.Row(
                    spacing=4,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(
                            icon_data,
                            size=18,
                            color=tokens.primary if selected else tokens.text_secondary,
                        ),
                        status_dot,
                    ],
                ),
            )

        return ft.Container(
            data=node.id,
            ink=True,
            border_radius=6,
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            margin=ft.Margin.symmetric(horizontal=8, vertical=1),
            bgcolor=tokens.selected_bg if selected else None,
            border=ft.Border.all(1, tokens.primary if selected else tokens.surface),
            on_click=click_handler,
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    status_dot,
                    ft.Icon(
                        icon_data,
                        size=17,
                        color=tokens.primary if selected else tokens.text_secondary,
                    ),
                    ft.Text(
                        value=t(node.title_key),
                        size=13,
                        weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                        color=tokens.text_primary if selected else tokens.text_secondary,
                        expand=True,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
            ),
        )

    def _build_group_controls(self, group: NavGroup, *, in_drawer: bool) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        collapsed = group.id in self._state.collapsed_groups

        group_header = ft.Container(
            data=group.id,
            ink=True,
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            margin=ft.Margin.only(top=6),
            on_click=self._handle_toggle_group,
            content=ft.Row(
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(
                        self._group_arrow_icon(collapsed),
                        size=16,
                        color=tokens.text_secondary,
                    ),
                    ft.Text(
                        value=t(group.title_key),
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_secondary,
                        expand=True,
                    ),
                ],
            ),
        )

        controls: list[ft.Control] = [group_header]
        if not collapsed:
            for node in group.nodes:
                controls.append(
                    self._build_node_tile(
                        node,
                        compact_icons_only=False,
                        in_drawer=in_drawer,
                    )
                )
        return controls

    def update_state(self) -> None:
        """Synchronize tree panel, collapsed width, and drawer items from `AppState`."""
        t = self._state.i18n.t
        tokens = self._state.tokens
        collapsed = self._state.nav_collapsed

        self.control.visible = not self._state.is_compact
        self.control.width = tokens.nav_collapsed_width if collapsed else tokens.nav_width
        self.control.bgcolor = tokens.surface

        self._header.border = ft.Border(bottom=ft.BorderSide(1, tokens.grid_border))
        self._header_title.visible = not collapsed
        self._header_title.value = t("nav.title")
        self._header_title.color = tokens.text_primary

        self._collapse_btn.icon = self._collapse_icon()
        self._collapse_btn.icon_color = tokens.text_secondary
        self._collapse_btn.tooltip = t(
            "nav.expand_tooltip" if collapsed else "nav.collapse_tooltip"
        )

        tree_controls: list[ft.Control] = []
        if collapsed:
            for group in self._state.nav_groups:
                for node in group.nodes:
                    tree_controls.append(
                        self._build_node_tile(node, compact_icons_only=True, in_drawer=False)
                    )
        else:
            for group in self._state.nav_groups:
                tree_controls.extend(self._build_group_controls(group, in_drawer=False))
        self._tree_column.controls = tree_controls

        drawer_controls: list[ft.Control] = [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                border=ft.Border(bottom=ft.BorderSide(1, tokens.grid_border)),
                content=ft.Text(
                    value=t("app.drawer_title"),
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.text_primary,
                ),
            )
        ]
        for group in self._state.nav_groups:
            drawer_controls.extend(self._build_group_controls(group, in_drawer=True))
        self.drawer.bgcolor = tokens.surface
        self.drawer.controls = drawer_controls
