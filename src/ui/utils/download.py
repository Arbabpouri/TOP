"""Client-side Blob download helper (Pyodide browser) with Flet FilePicker fallback."""

from __future__ import annotations

import base64
import sys
from pathlib import Path
from typing import Any

import flet as ft


def trigger_browser_blob_download(
    file_name: str,
    data: bytes,
    mime_type: str,
    *,
    js_module: Any | None = None,
) -> bool:
    """Trigger a client-side file download when a browser DOM (`document`) is accessible."""
    js = js_module
    if js is None:
        if sys.platform != "emscripten":
            return False
        try:
            import js as runtime_js  # type: ignore[import-not-found]
        except ImportError:
            return False
        js = runtime_js

    # Pyodide inside Flet executes inside a Web Worker where `js.document` is absent;
    # cleanly return False so callers fall back to `ft.FilePicker.save_file`.
    doc = getattr(js, "document", None)
    url_api = getattr(js, "URL", None)
    blob_ctor = getattr(js, "Blob", None)
    body = getattr(doc, "body", None) if doc is not None else None
    if doc is None or body is None or url_api is None or blob_ctor is None:
        return False

    b64_str = base64.b64encode(data).decode("ascii")
    raw_bin = js.atob(b64_str)
    length = len(raw_bin)
    byte_array = js.Uint8Array.new(length)
    for idx in range(length):
        byte_array[idx] = ord(raw_bin[idx])

    blob_opts = js.Object.fromEntries([["type", mime_type]])
    blob = blob_ctor.new([byte_array], blob_opts)
    url = url_api.createObjectURL(blob)

    anchor = doc.createElement("a")
    anchor.href = url
    anchor.download = file_name
    anchor.style.display = "none"
    body.appendChild(anchor)
    try:
        anchor.click()
    finally:
        body.removeChild(anchor)
        url_api.revokeObjectURL(url)
    return True


async def download_bytes(
    page: ft.Page,
    *,
    file_name: str,
    data: bytes,
    mime_type: str,
    dialog_title: str,
    allowed_extensions: list[str] | None = None,
) -> bool:
    """Download `data` client-side (DOM Blob if available, else Flet `FilePicker.save_file`)."""
    if trigger_browser_blob_download(file_name, data, mime_type):
        return True

    picker = ft.FilePicker()
    ext = Path(file_name).suffix.lstrip(".")
    exts = allowed_extensions if allowed_extensions is not None else ([ext] if ext else None)
    file_type = ft.FilePickerFileType.CUSTOM if exts else ft.FilePickerFileType.ANY
    await picker.save_file(
        dialog_title=dialog_title,
        file_name=file_name,
        file_type=file_type,
        allowed_extensions=exts,
        src_bytes=data,
    )
    return True
