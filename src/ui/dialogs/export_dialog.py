"""Export center dialog supporting Excel (`.xlsx`), HTML Report, PDF Summary, and JSON."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from core.export import (
    export_project_to_excel_bytes,
    generate_html_report_bytes,
    generate_summary_pdf_bytes,
)
from core.storage import PROJECT_FILE_EXTENSION, serialize_project
from ui.state.app_state import AppState
from ui.theme import get_logo_asset
from ui.utils import download_bytes


def open_export_dialog(page: ft.Page, state: AppState) -> None:
    """Open modal export center for `.xlsx`, `.html`, `.pdf`, and `.cmf.json`."""
    t = state.i18n.t
    tokens = state.tokens
    proj = state.project
    lang = state.language
    cal = state.calendar
    persian = state.persian_digits
    stem = f"{proj.sector_id}_{proj.id[:8]}"

    status_text = ft.Text(size=12, color=tokens.negative, visible=False)

    async def _export_with(
        *,
        file_name: str,
        mime_type: str,
        dialog_title: str,
        allowed_extensions: list[str],
        toast_msg: str,
        builder: Callable[[], bytes],
    ) -> None:
        status_text.visible = False
        try:
            payload = builder()
            await download_bytes(
                page,
                file_name=file_name,
                data=payload,
                mime_type=mime_type,
                dialog_title=dialog_title,
                allowed_extensions=allowed_extensions,
            )
            page.pop_dialog()
            state.notify_toast(toast_msg)
        except Exception as exc:
            status_text.value = str(exc)
            status_text.visible = True
            page.update()

    async def _export_excel(_e: ft.Event[ft.OutlinedButton]) -> None:
        res = state.calc_results if state.calc_state == "up_to_date" else None
        await _export_with(
            file_name=f"{stem}.xlsx",
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            dialog_title=t("dialog.export.excel"),
            allowed_extensions=["xlsx"],
            toast_msg=t("dialog.export.done", fmt="Excel (.xlsx)"),
            builder=lambda: export_project_to_excel_bytes(
                proj,
                res,
                language=lang,
                calendar=cal,
                persian_digits=persian,
            ),
        )

    async def _export_html(_e: ft.Event[ft.OutlinedButton]) -> None:
        res = state.calc_results if state.calc_state == "up_to_date" else None
        await _export_with(
            file_name=f"{stem}_report.html",
            mime_type="text/html;charset=utf-8",
            dialog_title=t("dialog.export.html"),
            allowed_extensions=["html"],
            toast_msg=t("dialog.export.done", fmt="HTML Report (.html)"),
            builder=lambda: generate_html_report_bytes(
                proj,
                res,
                language=lang,
                calendar=cal,
                persian_digits=persian,
            ),
        )

    async def _export_pdf(_e: ft.Event[ft.OutlinedButton]) -> None:
        res = state.calc_results if state.calc_state == "up_to_date" else None
        await _export_with(
            file_name=f"{stem}_summary.pdf",
            mime_type="application/pdf",
            dialog_title=t("dialog.export.pdf"),
            allowed_extensions=["pdf"],
            toast_msg=t("dialog.export.done", fmt="PDF Summary (.pdf)"),
            builder=lambda: generate_summary_pdf_bytes(proj, res, language=lang),
        )

    async def _export_json(_e: ft.Event[ft.OutlinedButton]) -> None:
        await _export_with(
            file_name=f"{stem}{PROJECT_FILE_EXTENSION}",
            mime_type="application/json;charset=utf-8",
            dialog_title=t("dialog.pm.export"),
            allowed_extensions=["json"],
            toast_msg=t("dialog.pm.exported"),
            builder=lambda: serialize_project(proj).encode("utf-8"),
        )

    def _option_row(
        title_key: str,
        desc_key: str,
        icon: ft.IconData,
        on_click: object,
    ) -> ft.Container:
        return ft.Container(
            padding=12,
            border_radius=8,
            bgcolor=tokens.surface_subtle,
            border=ft.Border.all(1, tokens.grid_border),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Row(
                        spacing=10,
                        expand=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(icon, size=22, color=tokens.primary),
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(
                                        t(title_key),
                                        size=13,
                                        weight=ft.FontWeight.W_600,
                                        color=tokens.text_primary,
                                    ),
                                    ft.Text(
                                        t(desc_key),
                                        size=11,
                                        color=tokens.text_secondary,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.OutlinedButton(
                        content=t("dialog.export.download_btn"),
                        icon=ft.Icons.DOWNLOAD,
                        on_click=on_click,  # type: ignore[arg-type]
                    ),
                ],
            ),
        )

    def _close(_e: ft.Event[ft.TextButton]) -> None:
        page.pop_dialog()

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
                ft.Text(
                    t("dialog.export.title"),
                    color=tokens.text_primary,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
        ),
        content=ft.Container(
            width=520,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Text(t("dialog.export.desc"), size=12, color=tokens.text_secondary),
                    _option_row(
                        "dialog.export.excel",
                        "dialog.export.excel_desc",
                        ft.Icons.TABLE_VIEW,
                        _export_excel,
                    ),
                    _option_row(
                        "dialog.export.html",
                        "dialog.export.html_desc",
                        ft.Icons.PRINT,
                        _export_html,
                    ),
                    _option_row(
                        "dialog.export.pdf",
                        "dialog.export.pdf_desc",
                        ft.Icons.PICTURE_AS_PDF,
                        _export_pdf,
                    ),
                    _option_row(
                        "dialog.pm.export",
                        "dialog.export.json_desc",
                        ft.Icons.CODE,
                        _export_json,
                    ),
                    status_text,
                ],
            ),
        ),
        actions=[ft.TextButton(content=t("common.close"), on_click=_close)],
    )
    page.show_dialog(dialog)
