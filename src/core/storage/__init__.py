"""Storage repository factory and exports."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

from core.storage.base import (
    ProjectRepository,
    ProjectSummary,
    SnapshotRecord,
    StorageError,
    StorageErrorCode,
)
from core.storage.desktop_sqlite import SQLiteRepository
from core.storage.memory import MemoryRepository
from core.storage.serializer import (
    CURRENT_SCHEMA_VERSION,
    PROJECT_FILE_EXTENSION,
    TEMPLATE_FILE_EXTENSION,
    SerializationError,
    deserialize_project,
    deserialize_template,
    migrate_project_payload,
    migrate_template_payload,
    register_project_migration,
    register_template_migration,
    serialize_project,
    serialize_template,
)
from core.storage.web_indexeddb import IndexedDBRepository

RepositoryKind = Literal["auto", "web", "sqlite", "memory"]


def get_repository(
    kind: RepositoryKind = "auto",
    *,
    db_path: Path | str | None = None,
    is_web: bool | None = None,
) -> ProjectRepository:
    """Instantiate the appropriate `ProjectRepository` for web, desktop, or tests."""
    if kind == "memory":
        return MemoryRepository()
    if kind == "web":
        return IndexedDBRepository()
    if kind == "sqlite":
        return SQLiteRepository(db_path=db_path)

    running_in_browser = is_web if is_web is not None else (sys.platform == "emscripten")
    if running_in_browser:
        return IndexedDBRepository()
    return SQLiteRepository(db_path=db_path)


__all__ = [
    "CURRENT_SCHEMA_VERSION",
    "IndexedDBRepository",
    "MemoryRepository",
    "PROJECT_FILE_EXTENSION",
    "ProjectRepository",
    "ProjectSummary",
    "RepositoryKind",
    "SQLiteRepository",
    "SerializationError",
    "SnapshotRecord",
    "StorageError",
    "StorageErrorCode",
    "TEMPLATE_FILE_EXTENSION",
    "deserialize_project",
    "deserialize_template",
    "get_repository",
    "migrate_project_payload",
    "migrate_template_payload",
    "register_project_migration",
    "register_template_migration",
    "serialize_project",
    "serialize_template",
]
