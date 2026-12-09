"""Dialog for adding or renaming an analytical tree node or sub-group."""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

import flet as ft

from core.domain import BilingualText, DirectDriver, DriverType, NodeGroup
from ui.state.app_state import AppState


def open_custom_node_dialog(
    page: ft.Page,
    state: AppState,
    *,
    mode: str = "add",
    default_group: NodeGroup = "capex",
    parent_id: str | None = None,
    initial_en: str = "",
    initial_fa: str = "",
    on_submit_add: Callable[[BilingualText, NodeGroup, bool, DriverType], None] | None = None,
    on_submit_rename: Callable[[BilingualText], None] | None = None,
) -> None:
    """Open modal dialog to add a custom node/sub-group or rename an existing node."""
    t = state.i18n.t
    tokens = state.tokens
    is_rename = mode == "rename"

    en_field = ft.TextField(
        label=t("dialog.node.label_en"),
        value=initial_en,
        border_color=tokens.grid_border,
        color=tokens.text_primary,
    )
    fa_field = ft.TextField(
        label=t("dialog.node.label_fa"),
        value=initial_fa,
        border_color=tokens.grid_border,
        color=tokens.text_primary,
    )
    group_dropdown = ft.Dropdown(
        label=t("dialog.node.group"),
        value=default_group,
        visible=not is_rename and parent_id is None,
        options=[
            ft.DropdownOption(key="capex", text=t("nav.node.capex")),
            ft.DropdownOption(key="revenue", text=t("nav.node.sales")),
            ft.DropdownOption(key="opex", text=t("nav.node.opex")),
        ],
    )
    is_group_switch = ft.Switch(
        label=t("dialog.node.is_subgroup"),
        value=False,
        visible=not is_rename,
    )
    driver_dropdown = ft.Dropdown(
        label=t("inspector.driver_mode"),
        value="direct",
        visible=not is_rename,
        options=[
            ft.DropdownOption(key="direct", text=t("driver.direct")),
            ft.DropdownOption(key="unit", text=t("driver.unit")),
            ft.DropdownOption(key="percent", text=t("driver.percent")),
            ft.DropdownOption(key="formula", text=t("driver.formula")),
        ],
    )
    error_text = ft.Text(size=12, color=tokens.negative, visible=False)

    def handle_toggle_subgroup(_event: ft.Event[ft.Switch]) -> None:
        driver_dropdown.visible = not bool(is_group_switch.value)
        page.update()

    is_group_switch.on_change = handle_toggle_subgroup

    def handle_cancel(_event: ft.Event[ft.TextButton]) -> None:
        page.pop_dialog()

    def handle_save(_event: ft.Event[ft.Button]) -> None:
        en_val = (en_field.value or "").strip()
        fa_val = (fa_field.value or "").strip() or en_val
        en_final = en_val or fa_val
        if not en_final:
            error_text.value = t("dialog.node.name_required")
            error_text.visible = True
            page.update()
            return
        label = BilingualText(en=en_final, fa=fa_val)
        page.pop_dialog()
        if is_rename and on_submit_rename is not None:
            on_submit_rename(label)
        elif not is_rename and on_submit_add is not None:
            grp = cast(NodeGroup, group_dropdown.value or default_group)
            drv = cast(DriverType, driver_dropdown.value or "direct")
            on_submit_add(label, grp, bool(is_group_switch.value), drv)

    title_key = "dialog.node.rename_title" if is_rename else "dialog.node.add_title"
    dialog = ft.AlertDialog(
        modal=True,
        bgcolor=tokens.surface,
        title=ft.Text(t(title_key), color=tokens.text_primary, weight=ft.FontWeight.BOLD),
        content=ft.Container(
            width=420,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    en_field,
                    fa_field,
                    group_dropdown,
                    is_group_switch,
                    driver_dropdown,
                    error_text,
                ],
            ),
        ),
        actions=[
            ft.TextButton(content=t("common.cancel"), on_click=handle_cancel),
            ft.FilledButton(
                content=t("common.save"),
                on_click=handle_save,
                style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
            ),
        ],
    )
    page.show_dialog(dialog)
    _ = DirectDriver
