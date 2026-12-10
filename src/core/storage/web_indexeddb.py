"""Browser IndexedDB `ProjectRepository` adapter using lazy Pyodide `js` imports."""

from __future__ import annotations

import asyncio
import importlib
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from core.domain import Project
from core.storage.base import ProjectRepository, ProjectSummary, SnapshotRecord, StorageError
from core.storage.serializer import (
    deserialize_project,
    deserialize_template,
    serialize_project,
    serialize_template,
)
from core.templates import TemplateDefinition

DB_NAME = "top"
DB_VERSION = 1
STORE_PROJECTS = "projects"
STORE_TEMPLATES = "templates"
STORE_SNAPSHOTS = "snapshots"


def _load_js_module() -> Any:
    """Lazily import Pyodide's `js` module so non-browser environments never fail on import."""
    try:
        return importlib.import_module("js")
    except ImportError as exc:
        raise StorageError(
            "IndexedDBRepository requires a Pyodide browser runtime ('js' module unavailable)",
            code="unavailable",
        ) from exc


def _load_pyodide_ffi() -> Any | None:
    try:
        return importlib.import_module("pyodide.ffi")
    except ImportError:
        return None


def _to_js(value: Any, js_mod: Any) -> Any:
    """Convert Python dicts/lists to plain JS objects when running under Pyodide."""
    ffi = _load_pyodide_ffi()
    if ffi is None:
        return value
    to_js = ffi.to_js
    obj_ctor = getattr(js_mod, "Object", None)
    converter = getattr(obj_ctor, "fromEntries", None) if obj_ctor is not None else None
    return to_js(value, dict_converter=converter) if converter is not None else to_js(value)


def _once_callable(fn: Any) -> Any:
    """Wrap JS event handlers with `pyodide.ffi.create_once_callable` when available."""
    ffi = _load_pyodide_ffi()
    if ffi is None:
        return fn
    return ffi.create_once_callable(fn)


def _classify_js_error(error: Any) -> StorageError:
    name = str(getattr(error, "name", "") or "")
    message = str(getattr(error, "message", "") or error)
    lowered = f"{name} {message}".lower()
    if "quota" in lowered:
        return StorageError(f"Browser storage quota exceeded: {message}", code="quota_exceeded")
    if "security" in lowered or "invalidstate" in lowered or "private" in lowered:
        return StorageError(
            f"Browser IndexedDB unavailable (private browsing or blocked storage): {message}",
            code="private_mode",
        )
    return StorageError(f"IndexedDB error: {message}", code="io_error")


async def _await_idb_request(request: Any) -> Any:
    """Await a browser `IDBRequest` using an `asyncio.Future`."""
    loop = asyncio.get_running_loop()
    future: asyncio.Future[Any] = loop.create_future()

    def on_success(event: Any) -> None:
        if not future.done():
            target = getattr(event, "target", None)
            result = getattr(target, "result", getattr(request, "result", None))
            future.set_result(result)

    def on_error(event: Any) -> None:
        if not future.done():
            err = getattr(getattr(event, "target", None), "error", getattr(request, "error", None))
            future.set_exception(_classify_js_error(err))

    request.onsuccess = _once_callable(on_success)
    request.onerror = _once_callable(on_error)
    return await future


class IndexedDBRepository(ProjectRepository):
    """Client-side browser storage backed by IndexedDB (`top` db)."""

    def __init__(
        self,
        *,
        db_name: str = DB_NAME,
        js_module: Any | None = None,
    ) -> None:
        self._db_name = db_name
        self._js = js_module

    def _get_js(self) -> Any:
        if self._js is not None:
            return self._js
        return _load_js_module()

    async def _open_db(self) -> Any:
        js_mod = self._get_js()
        idb_factory = getattr(js_mod, "indexedDB", None)
        if idb_factory is None:
            raise StorageError("window.indexedDB is not available", code="private_mode")

        try:
            request = idb_factory.open(self._db_name, DB_VERSION)
        except Exception as exc:
            raise _classify_js_error(exc) from exc

        def on_upgrade(event: Any) -> None:
            db = event.target.result
            for store_name in (STORE_PROJECTS, STORE_TEMPLATES, STORE_SNAPSHOTS):
                if not db.objectStoreNames.contains(store_name):
                    db.createObjectStore(store_name, keyPath="id")

        request.onupgradeneeded = _once_callable(on_upgrade)
        return await _await_idb_request(request)

    async def _run_tx(
        self,
        store_name: str,
        mode: str,
        operation: Any,
    ) -> Any:
        db = await self._open_db()
        try:
            tx = db.transaction(store_name, mode)
            store = tx.objectStore(store_name)
            request = operation(store)
            return await _await_idb_request(request)
        except StorageError:
            raise
        except Exception as exc:
            raise _classify_js_error(exc) from exc
        finally:
            close_fn = getattr(db, "close", None)
            if callable(close_fn):
                close_fn()

    @staticmethod
    def _to_py(value: Any) -> Any:
        to_py = getattr(value, "to_py", None)
        return to_py() if callable(to_py) else value

    async def list_projects(self) -> list[ProjectSummary]:
        raw_items = await self._run_tx(STORE_PROJECTS, "readonly", lambda s: s.getAll())
        items = self._to_py(raw_items) or []
        summaries: list[ProjectSummary] = []
        for entry in items:
            payload = entry["payload"] if isinstance(entry, dict) else entry
            project = deserialize_project(payload)
            summaries.append(
                ProjectSummary(
                    id=project.id,
                    name=project.name,
                    sector_id=project.sector_id,
                    mode=project.mode,
                    updated_at=project.updated_at,
                )
            )
        summaries.sort(key=lambda item: item.updated_at, reverse=True)
        return summaries

    async def get(self, project_id: str) -> Project:
        raw = await self._run_tx(STORE_PROJECTS, "readonly", lambda s: s.get(project_id))
        entry = self._to_py(raw)
        if not entry:
            raise StorageError(f"Project not found: {project_id}", code="not_found")
        payload = entry["payload"] if isinstance(entry, dict) else entry
        return deserialize_project(payload)

    async def save(self, project: Project) -> Project:
        stored = project.model_copy(deep=True)
        stored.touch()
        record = {
            "id": stored.id,
            "updated_at": stored.updated_at,
            "payload": serialize_project(stored, indent=None),
        }
        js_record = _to_js(record, self._get_js())
        await self._run_tx(STORE_PROJECTS, "readwrite", lambda s: s.put(js_record))
        return stored

    async def delete(self, project_id: str) -> None:
        snapshots = await self.list_snapshots(project_id)
        for snap in snapshots:
            await self.delete_snapshot(snap.id)
        await self._run_tx(STORE_PROJECTS, "readwrite", lambda s: s.delete(project_id))

    async def list_templates(self) -> list[TemplateDefinition]:
        raw_items = await self._run_tx(STORE_TEMPLATES, "readonly", lambda s: s.getAll())
        items = self._to_py(raw_items) or []
        templates: list[TemplateDefinition] = []
        for entry in items:
            payload = entry["payload"] if isinstance(entry, dict) else entry
            templates.append(deserialize_template(payload))
        templates.sort(key=lambda tpl: tpl.id)
        return templates

    async def get_template(self, template_id: str) -> TemplateDefinition:
        raw = await self._run_tx(STORE_TEMPLATES, "readonly", lambda s: s.get(template_id))
        entry = self._to_py(raw)
        if not entry:
            raise StorageError(f"Template not found: {template_id}", code="not_found")
        payload = entry["payload"] if isinstance(entry, dict) else entry
        return deserialize_template(payload)

    async def save_template(self, template: TemplateDefinition) -> TemplateDefinition:
        stored = template.model_copy(update={"is_builtin": False}, deep=True)
        record = {
            "id": stored.id,
            "payload": serialize_template(stored, indent=None),
        }
        js_record = _to_js(record, self._get_js())
        await self._run_tx(STORE_TEMPLATES, "readwrite", lambda s: s.put(js_record))
        return stored

    async def delete_template(self, template_id: str) -> None:
        await self._run_tx(STORE_TEMPLATES, "readwrite", lambda s: s.delete(template_id))

    async def list_snapshots(self, project_id: str) -> list[SnapshotRecord]:
        raw_items = await self._run_tx(STORE_SNAPSHOTS, "readonly", lambda s: s.getAll())
        items = self._to_py(raw_items) or []
        records: list[SnapshotRecord] = []
        for entry in items:
            if not isinstance(entry, dict) or entry.get("project_id") != project_id:
                continue
            records.append(
                SnapshotRecord(
                    id=str(entry["id"]),
                    project_id=str(entry["project_id"]),
                    label=str(entry.get("label", "")),
                    created_at=str(entry["created_at"]),
                    project=deserialize_project(entry["payload"]),
                )
            )
        records.sort(key=lambda item: item.created_at, reverse=True)
        return records

    async def save_snapshot(self, project: Project, *, label: str = "") -> SnapshotRecord:
        snap_id = uuid4().hex
        created_at = datetime.now(UTC).isoformat()
        stored = project.model_copy(deep=True)
        record = {
            "id": snap_id,
            "project_id": stored.id,
            "label": label,
            "created_at": created_at,
            "payload": serialize_project(stored, indent=None),
        }
        js_record = _to_js(record, self._get_js())
        await self._run_tx(STORE_SNAPSHOTS, "readwrite", lambda s: s.put(js_record))
        return SnapshotRecord(
            id=snap_id,
            project_id=stored.id,
            label=label,
            created_at=created_at,
            project=stored,
        )

    async def delete_snapshot(self, snapshot_id: str) -> None:
        await self._run_tx(STORE_SNAPSHOTS, "readwrite", lambda s: s.delete(snapshot_id))
