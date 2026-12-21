"""Collapsible model navigation tree (280 px desktop panel + responsive drawer)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import flet as ft

from core.domain import BilingualText, DirectDriver, DriverType, NodeGroup, TreeNode
from ui.dialogs.custom_node_dialog import open_custom_node_dialog
from ui.state.app_state import AppState, NavGroup, NavNode
from ui.state.undo import find_tree_node
from ui.theme import get_logo_asset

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
        page: ft.Page | None = None,
        on_drawer_select: Callable[[str], Any] | None = None,
    ) -> None:
        self._state = state
        self._page = page
        self._on_drawer_select = on_drawer_select

        self._header_title = ft.Text(
            size=13,
            weight=ft.FontWeight.BOLD,
            max_lines=1,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
        )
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

        accent_edge = ft.BorderSide(3.5, tokens.brand_gold)
        sel_border = (
            ft.Border(
                right=accent_edge,
                top=ft.BorderSide(0.5, ft.Colors.with_opacity(0.45, tokens.brand_gold)),
                bottom=ft.BorderSide(0.5, ft.Colors.with_opacity(0.45, tokens.brand_gold)),
                left=ft.BorderSide(0.5, ft.Colors.with_opacity(0.45, tokens.brand_gold)),
            )
            if self._state.rtl
            else ft.Border(
                left=accent_edge,
                top=ft.BorderSide(0.5, ft.Colors.with_opacity(0.45, tokens.brand_gold)),
                bottom=ft.BorderSide(0.5, ft.Colors.with_opacity(0.45, tokens.brand_gold)),
                right=ft.BorderSide(0.5, ft.Colors.with_opacity(0.45, tokens.brand_gold)),
            )
        )
        return ft.Container(
            data=node.id,
            ink=True,
            border_radius=6,
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            margin=ft.Margin.symmetric(horizontal=8, vertical=1),
            bgcolor=tokens.selected_bg if selected else None,
            border=sel_border if selected else ft.Border.all(1, ft.Colors.TRANSPARENT),
            on_click=click_handler,
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    status_dot,
                    ft.Icon(
                        icon_data,
                        size=17,
                        color=tokens.brand_emerald if selected else tokens.text_secondary,
                    ),
                    ft.Text(
                        value=t(node.title_key),
                        size=13,
                        weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                        color=tokens.text_primary if selected else tokens.text_secondary,
                        expand=True,
                        max_lines=1,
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

    def _open_add_node(self, parent_id: str | None) -> None:
        if self._page is None:
            return
        parent = (
            find_tree_node(self._state.project.tree, parent_id) if parent_id is not None else None
        )
        default_group: NodeGroup = parent.group if parent is not None else "capex"

        def _submit(
            label: BilingualText,
            group: NodeGroup,
            is_sub: bool,
            drv_type: DriverType,
        ) -> None:
            from core.domain import (
                DriverSpec,
                FormulaDriver,
                FormulaFactor,
                PercentageDriver,
                UnitDriver,
            )

            driver: DriverSpec | None = None
            if not is_sub:
                if drv_type == "direct":
                    driver = DirectDriver()
                elif drv_type == "unit":
                    driver = UnitDriver()
                elif drv_type == "percent":
                    driver = PercentageDriver(base_ref="capex.total", ratio=0.05)
                else:
                    driver = FormulaDriver(
                        factor_a=FormulaFactor(
                            label=BilingualText(en="Factor A", fa="عامل الف"),
                            default_value=1.0,
                        ),
                        factor_b=FormulaFactor(
                            label=BilingualText(en="Factor B", fa="عامل ب"),
                            default_value=1.0,
                        ),
                        factor_c=FormulaFactor(
                            label=BilingualText(en="Factor C", fa="عامل ج"),
                            default_value=1.0,
                        ),
                    )
            self._state.add_analytical_node(
                parent_id=parent_id,
                label=label,
                group=group,
                is_group=is_sub,
                driver=driver,
            )

        open_custom_node_dialog(
            self._page,
            self._state,
            mode="add",
            default_group=default_group,
            parent_id=parent_id,
            on_submit_add=_submit,
        )

    def _open_rename_node(self, node: TreeNode) -> None:
        if self._page is None:
            return
        open_custom_node_dialog(
            self._page,
            self._state,
            mode="rename",
            initial_en=node.label.en,
            initial_fa=node.label.fa,
            on_submit_rename=lambda lbl: self._state.rename_analytical_node(node.id, lbl),
        )

    def _build_analytical_tree_controls(self, *, in_drawer: bool) -> list[ft.Control]:
        t = self._state.i18n.t
        tokens = self._state.tokens
        lang = self._state.language

        selected_id = self._state.selected_tree_node_id
        selected_node = (
            find_tree_node(self._state.project.tree, selected_id)
            if selected_id is not None
            else None
        )

        crud_btn_style = ft.ButtonStyle(
            padding=ft.Padding.all(4),
            visual_density=ft.VisualDensity.COMPACT,
        )
        crud_bar = ft.Row(
            spacing=0,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.ADD,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.add"),
                    icon_color=tokens.primary,
                    on_click=lambda _e: self._open_add_node(
                        selected_node.id
                        if selected_node is not None and not selected_node.is_leaf
                        else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.CREATE_NEW_FOLDER_OUTLINED,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.add_root"),
                    icon_color=tokens.text_secondary,
                    on_click=lambda _e: self._open_add_node(None),
                ),
                ft.IconButton(
                    icon=ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.rename"),
                    disabled=selected_node is None,
                    icon_color=tokens.text_secondary if selected_node else tokens.grid_border,
                    on_click=lambda _e: (
                        self._open_rename_node(selected_node) if selected_node else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.COPY_ALL_OUTLINED,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.duplicate"),
                    disabled=selected_node is None,
                    icon_color=tokens.text_secondary if selected_node else tokens.grid_border,
                    on_click=lambda _e: (
                        self._state.duplicate_analytical_node(selected_node.id)
                        if selected_node
                        else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.ARROW_UPWARD,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.move_up"),
                    disabled=selected_node is None,
                    icon_color=tokens.text_secondary if selected_node else tokens.grid_border,
                    on_click=lambda _e: (
                        self._state.reorder_analytical_node(selected_node.id, -1)
                        if selected_node
                        else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.ARROW_DOWNWARD,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.move_down"),
                    disabled=selected_node is None,
                    icon_color=tokens.text_secondary if selected_node else tokens.grid_border,
                    on_click=lambda _e: (
                        self._state.reorder_analytical_node(selected_node.id, 1)
                        if selected_node
                        else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.VISIBILITY_OUTLINED,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.toggle"),
                    disabled=selected_node is None,
                    icon_color=tokens.text_secondary if selected_node else tokens.grid_border,
                    on_click=lambda _e: (
                        self._state.toggle_analytical_node(selected_node.id)
                        if selected_node
                        else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_size=15,
                    width=30,
                    height=30,
                    style=crud_btn_style,
                    tooltip=t("tree.crud.delete"),
                    disabled=selected_node is None,
                    icon_color=tokens.negative if selected_node else tokens.grid_border,
                    on_click=lambda _e: (
                        self._state.delete_analytical_node(selected_node.id)
                        if selected_node
                        else None
                    ),
                ),
            ],
        )

        controls: list[ft.Control] = [
            ft.Divider(height=1, color=tokens.grid_border),
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                content=ft.Text(
                    value=t("tree.analytical_title"),
                    size=11,
                    weight=ft.FontWeight.BOLD,
                    color=tokens.text_secondary,
                ),
            ),
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=6),
                content=crud_bar,
            ),
        ]

        def _render_nodes(nodes: list[TreeNode], depth: int) -> None:
            for item in nodes:
                is_sel = item.id == selected_id
                dot_color = (
                    tokens.status_dots.populated if item.enabled else tokens.status_dots.empty
                )

                def _click_tree(_e: ft.Event[ft.Container], tid: str = item.id) -> None:
                    self._state.select_tree_node(tid)
                    if in_drawer and self._on_drawer_select is not None:
                        self._on_drawer_select(tid)

                controls.append(
                    ft.Container(
                        ink=True,
                        border_radius=5,
                        padding=ft.Padding.only(
                            left=10 + depth * 12 if not self._state.rtl else 8,
                            right=10 + depth * 12 if self._state.rtl else 8,
                            top=5,
                            bottom=5,
                        ),
                        margin=ft.Margin.symmetric(horizontal=8, vertical=1),
                        bgcolor=tokens.selected_bg if is_sel else None,
                        on_click=_click_tree,
                        content=ft.Row(
                            spacing=6,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Container(
                                    width=7,
                                    height=7,
                                    border_radius=4,
                                    bgcolor=dot_color,
                                ),
                                ft.Icon(
                                    ft.Icons.FOLDER_OUTLINED
                                    if not item.is_leaf
                                    else ft.Icons.SUBDIRECTORY_ARROW_RIGHT,
                                    size=14,
                                    color=tokens.primary if is_sel else tokens.text_secondary,
                                ),
                                ft.Text(
                                    item.label.get(lang),
                                    size=12,
                                    weight=(
                                        ft.FontWeight.W_600 if is_sel else ft.FontWeight.NORMAL
                                    ),
                                    color=(
                                        tokens.text_primary
                                        if item.enabled
                                        else tokens.text_secondary
                                    ),
                                    expand=True,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                            ],
                        ),
                    )
                )
                if item.children:
                    _render_nodes(item.children, depth + 1)

        _render_nodes(self._state.project.tree, 0)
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
            tree_controls.extend(self._build_analytical_tree_controls(in_drawer=False))
        self._tree_column.controls = tree_controls

        drawer_controls: list[ft.Control] = [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                border=ft.Border(bottom=ft.BorderSide(1, tokens.grid_border)),
                content=ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Image(
                            src=get_logo_asset("mark", self._state.theme_mode),
                            width=28,
                            height=28,
                            fit=ft.BoxFit.CONTAIN,
                            semantics_label="TOP Logo",
                        ),
                        ft.Text(
                            value=t("app.drawer_title"),
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=tokens.text_primary,
                            expand=True,
                        ),
                    ],
                ),
            )
        ]
        for group in self._state.nav_groups:
            drawer_controls.extend(self._build_group_controls(group, in_drawer=True))
        drawer_controls.extend(self._build_analytical_tree_controls(in_drawer=True))
        self.drawer.bgcolor = tokens.surface
        self.drawer.controls = drawer_controls
