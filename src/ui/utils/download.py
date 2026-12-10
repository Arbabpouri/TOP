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
    """Trigger a client-side file download in Pyodide via a DOM Blob URL (zero server)."""
    js = js_module
    if js is None:
        if sys.platform != "emscripten":
            return False
        try:
            import js as runtime_js  # type: ignore[import-not-found]
        except ImportError:
            return False
        js = runtime_js

    b64_str = base64.b64encode(data).decode("ascii")
    raw_bin = js.atob(b64_str)
    length = len(raw_bin)
    byte_array = js.Uint8Array.new(length)
    for idx in range(length):
        byte_array[idx] = ord(raw_bin[idx])

    blob_opts = js.Object.fromEntries([["type", mime_type]])
    blob = js.Blob.new([byte_array], blob_opts)
    url = js.URL.createObjectURL(blob)

    anchor = js.document.createElement("a")
    anchor.href = url
    anchor.download = file_name
    anchor.style.display = "none"
    js.document.body.appendChild(anchor)
    anchor.click()
    js.document.body.removeChild(anchor)
    js.URL.revokeObjectURL(url)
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
    """Download `data` client-side (Blob in Pyodide WASM, or FilePicker save dialog)."""
    if trigger_browser_blob_download(file_name, data, mime_type):
        return True

    picker = ft.FilePicker()
    ext = Path(file_name).suffix.lstrip(".")
    exts = allowed_extensions if allowed_extensions is not None else ([ext] if ext else None)
    await picker.save_file(
        dialog_title=dialog_title,
        file_name=file_name,
        allowed_extensions=exts,
        src_bytes=data,
    )
    return True
