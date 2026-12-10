"""Project manager dialog: create from template, open, delete, import/export, save template."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import flet as ft

from core.demo import list_demo_projects, load_demo_project
from core.domain import BilingualText, ProjectMode
from core.storage import (
    PROJECT_FILE_EXTENSION,
    TEMPLATE_FILE_EXTENSION,
    ProjectRepository,
    StorageError,
    deserialize_project,
    serialize_project,
    serialize_template,
)
from ui.state.app_state import AppState
from ui.theme import get_logo_asset
from ui.utils import download_bytes


def open_project_manager_dialog(
    page: ft.Page,
    state: AppState,
    repository: ProjectRepository,
    *,
    on_project_activated: Callable[[str], Any] | None = None,
) -> None:
    """Open modal project manager wired to `ProjectRepository` and `TemplateRegistry`."""
    t = state.i18n.t
    tokens = state.tokens
    lang = state.language

    templates = state.template_registry.list_templates()
    template_dropdown = ft.Dropdown(
        label=t("dialog.pm.template"),
        value=templates[0].id if templates else "blank_custom",
        options=[ft.DropdownOption(key=tpl.id, text=tpl.name.get(lang)) for tpl in templates],
    )
    mode_dropdown = ft.Dropdown(
        label=t("dialog.pm.project_mode"),
        value="new",
        options=[
            ft.DropdownOption(key="new", text=t("project.mode.new")),
            ft.DropdownOption(key="expansion", text=t("project.mode.expansion")),
        ],
    )
    new_name_en = ft.TextField(
        label=t("dialog.pm.new_name_en"),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    new_name_fa = ft.TextField(
        label=t("dialog.pm.new_name_fa"),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    tpl_save_name = ft.TextField(
        label=t("dialog.pm.custom_tpl_name"),
        value=state.project.name.get(lang),
        color=tokens.text_primary,
        border_color=tokens.grid_border,
    )
    status_label = ft.Text(size=12, color=tokens.negative, visible=False)
    saved_list_col = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, height=170)

    picker = ft.FilePicker()

    async def refresh_saved_list() -> None:
        try:
            custom_tpls = await repository.list_templates()
            for c_tpl in custom_tpls:
                if c_tpl.id not in {tpl.id for tpl in state.template_registry.list_templates()}:
                    state.template_registry.register_custom(c_tpl)
            all_tpls = state.template_registry.list_templates()
            template_dropdown.options = [
                ft.DropdownOption(key=tpl.id, text=tpl.name.get(lang)) for tpl in all_tpls
            ]

            summaries = await repository.list_projects()
            rows: list[ft.Control] = []
            if not summaries:
                rows.append(ft.Text(t("dialog.pm.no_saved"), size=12, color=tokens.text_secondary))
            for item in summaries:
                is_current = item.id == state.project.id

                async def _open_item(_e: ft.Event[ft.TextButton], pid: str = item.id) -> None:
                    try:
                        loaded = await repository.get(pid)
                    except StorageError as err:
                        status_label.value = str(err)
                        status_label.visible = True
                        page.update()
                        return
                    state.load_project(loaded, mark_clean=True)
                    page.pop_dialog()
                    if on_project_activated is not None:
                        on_project_activated(loaded.id)

                async def _del_item(_e: ft.Event[ft.IconButton], pid: str = item.id) -> None:
                    await repository.delete(pid)
                    await refresh_saved_list()

                rows.append(
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                        border_radius=6,
                        bgcolor=tokens.selected_bg if is_current else tokens.surface_subtle,
                        border=ft.Border.all(1, tokens.grid_border),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column(
                                    spacing=2,
                                    expand=True,
                                    controls=[
                                        ft.Text(
                                            item.name.get(lang),
                                            size=13,
                                            weight=ft.FontWeight.W_600,
                                            color=tokens.text_primary,
                                        ),
                                        ft.Text(
                                            f"{item.sector_id} · {item.mode}",
                                            size=11,
                                            color=tokens.text_secondary,
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.TextButton(
                                            content=t("dialog.pm.open"),
                                            on_click=_open_item,
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_size=18,
                                            icon_color=tokens.negative,
                                            on_click=_del_item,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )
            saved_list_col.controls = rows
        except StorageError as err:
            status_label.value = str(err)
            status_label.visible = True
        page.update()

    async def handle_create(_event: ft.Event[ft.Button]) -> None:
        tpl_id = template_dropdown.value or "industrial"
        mode = cast(ProjectMode, mode_dropdown.value or "new")
        en_val = (new_name_en.value or "").strip()
        fa_val = (new_name_fa.value or "").strip()
        custom_name: BilingualText | None = None
        if en_val or fa_val:
            custom_name = BilingualText(en=en_val or fa_val, fa=fa_val or en_val)
        created = state.create_project_from_template(tpl_id, mode=mode, name=custom_name)
        try:
            saved = await repository.save(created)
            state.mark_saved(saved.updated_at)
            if on_project_activated is not None:
                on_project_activated(saved.id)
        except StorageError as err:
            state.set_storage_error(str(err))
        page.pop_dialog()

    async def handle_export(_event: ft.Event[ft.OutlinedButton]) -> None:
        payload = serialize_project(state.project).encode("utf-8")
        await download_bytes(
            page,
            file_name=f"{state.project.sector_id}_{state.project.id[:8]}{PROJECT_FILE_EXTENSION}",
            data=payload,
            mime_type="application/json;charset=utf-8",
            dialog_title=t("dialog.pm.export"),
            allowed_extensions=["json"],
        )
        state.notify_toast(t("dialog.pm.exported"))

    async def handle_import(_event: ft.Event[ft.OutlinedButton]) -> None:
        files = await picker.pick_files(
            dialog_title=t("dialog.pm.import"),
            allowed_extensions=["json"],
            allow_multiple=False,
            with_data=True,
        )
        if not files:
            return
        picked = files[0]
        raw_bytes = picked.bytes
        if raw_bytes is None and picked.path:
            with open(picked.path, "rb") as handle:
                raw_bytes = handle.read()
        if not raw_bytes:
            return
        try:
            imported = deserialize_project(raw_bytes)
            saved = await repository.save(imported)
            state.load_project(saved, mark_clean=True)
            if on_project_activated is not None:
                on_project_activated(saved.id)
            page.pop_dialog()
        except Exception as exc:
            status_label.value = f"{t('dialog.pm.import_failed')}: {exc}"
            status_label.visible = True
            page.update()

    async def handle_save_template(_event: ft.Event[ft.OutlinedButton]) -> None:
        raw_name = (tpl_save_name.value or "").strip() or state.project.name.get(lang)
        tpl = state.build_custom_template_from_project(
            template_id=raw_name,
            name=BilingualText(en=raw_name, fa=raw_name),
        )
        try:
            await repository.save_template(tpl)
            payload = serialize_template(tpl).encode("utf-8")
            await download_bytes(
                page,
                file_name=f"{tpl.id}{TEMPLATE_FILE_EXTENSION}",
                data=payload,
                mime_type="application/json;charset=utf-8",
                dialog_title=t("dialog.pm.save_template"),
                allowed_extensions=["json"],
            )
            state.notify_toast(t("dialog.pm.template_saved"))
            await refresh_saved_list()
        except Exception as exc:
            status_label.value = str(exc)
            status_label.visible = True
            page.update()

    def handle_close(_event: ft.Event[ft.TextButton]) -> None:
        page.pop_dialog()

    demo_cards: list[ft.Control] = []
    for demo_spec in list_demo_projects():

        async def _load_demo(_e: ft.Event[ft.OutlinedButton], did: str = demo_spec.id) -> None:
            demo_proj = load_demo_project(did)
            try:
                saved = await repository.save(demo_proj)
                state.load_project(saved, mark_clean=True)
                state.mark_saved(saved.updated_at)
                if on_project_activated is not None:
                    on_project_activated(saved.id)
            except StorageError as err:
                state.load_project(demo_proj, mark_clean=False)
                state.set_storage_error(str(err))
            page.pop_dialog()
            state.notify_toast(t("dialog.pm.demo_loaded", name=demo_proj.name.get(lang)))

        demo_cards.append(
            ft.Container(
                padding=8,
                border_radius=6,
                bgcolor=tokens.surface_subtle,
                border=ft.Border.all(1, tokens.grid_border),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=2,
                            expand=True,
                            controls=[
                                ft.Text(
                                    demo_spec.title.get(lang),
                                    size=12.5,
                                    weight=ft.FontWeight.W_600,
                                    color=tokens.text_primary,
                                ),
                                ft.Text(
                                    demo_spec.subtitle.get(lang),
                                    size=10.5,
                                    color=tokens.text_secondary,
                                ),
                            ],
                        ),
                        ft.OutlinedButton(
                            content=t("dialog.pm.load_demo"),
                            icon=ft.Icons.ROCKET_LAUNCH_OUTLINED,
                            on_click=_load_demo,
                        ),
                    ],
                ),
            )
        )

    dialog = ft.AlertDialog(
        modal=True,
        scrollable=True,
        bgcolor=tokens.surface,
        title=ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Image(
                    src=get_logo_asset("mark", state.theme_mode),
                    width=26,
                    height=26,
                    fit=ft.BoxFit.CONTAIN,
                    semantics_label="TOP Logo",
                ),
                ft.Text(t("dialog.pm.title"), color=tokens.text_primary, weight=ft.FontWeight.BOLD),
            ],
        ),
        content=ft.Container(
            width=560,
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        t("dialog.pm.new_section"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=2, content=template_dropdown),
                            ft.Container(expand=1, content=mode_dropdown),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, content=new_name_en),
                            ft.Container(expand=True, content=new_name_fa),
                        ],
                    ),
                    ft.FilledButton(
                        content=t("dialog.pm.create_btn"),
                        icon=ft.Icons.ADD,
                        on_click=handle_create,
                        style=ft.ButtonStyle(bgcolor=tokens.action_accent, color=tokens.on_primary),
                    ),
                    ft.Divider(height=1, color=tokens.grid_border),
                    ft.Text(
                        t("dialog.pm.demos_section"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Column(spacing=6, controls=demo_cards),
                    ft.Divider(height=1, color=tokens.grid_border),
                    ft.Text(
                        t("dialog.pm.saved_section"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    saved_list_col,
                    ft.Divider(height=1, color=tokens.grid_border),
                    ft.Text(
                        t("dialog.pm.portability_section"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=tokens.text_primary,
                    ),
                    ft.Row(
                        spacing=8,
                        wrap=True,
                        controls=[
                            ft.OutlinedButton(
                                content=t("dialog.pm.import"),
                                icon=ft.Icons.UPLOAD_FILE,
                                on_click=handle_import,
                            ),
                            ft.OutlinedButton(
                                content=t("dialog.pm.export"),
                                icon=ft.Icons.DOWNLOAD,
                                on_click=handle_export,
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(expand=True, content=tpl_save_name),
                            ft.OutlinedButton(
                                content=t("dialog.pm.save_template"),
                                icon=ft.Icons.BOOKMARK_ADD_OUTLINED,
                                on_click=handle_save_template,
                            ),
                        ],
                    ),
                    status_label,
                ],
            ),
        ),
        actions=[
            ft.TextButton(content=t("common.close"), on_click=handle_close),
        ],
    )
    page.show_dialog(dialog)
    page.run_task(refresh_saved_list)
