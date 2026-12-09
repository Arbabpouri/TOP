"""SQLite `ProjectRepository` adapter for desktop/server/Linux tests."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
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


def default_sqlite_path() -> Path:
    """Return default per-user SQLite file location."""
    return Path.home() / ".local" / "share" / "top" / "top.db"


class SQLiteRepository(ProjectRepository):
    """Local SQLite persistence adapter maintaining parity with `IndexedDBRepository`."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self._db_path = Path(db_path) if db_path is not None else default_sqlite_path()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        try:
            conn = sqlite3.connect(self._db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to open SQLite database: {exc}", code="io_error") from exc

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    updated_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS templates (
                    id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS snapshots (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    label TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_snapshots_project
                    ON snapshots(project_id, created_at DESC);
                """
            )

    async def list_projects(self) -> list[ProjectSummary]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload FROM projects ORDER BY updated_at DESC"
            ).fetchall()
        summaries: list[ProjectSummary] = []
        for row in rows:
            project = deserialize_project(row["payload"])
            summaries.append(
                ProjectSummary(
                    id=project.id,
                    name=project.name,
                    sector_id=project.sector_id,
                    mode=project.mode,
                    updated_at=project.updated_at,
                )
            )
        return summaries

    async def get(self, project_id: str) -> Project:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        if row is None:
            raise StorageError(f"Project not found: {project_id}", code="not_found")
        return deserialize_project(row["payload"])

    async def save(self, project: Project) -> Project:
        stored = project.model_copy(deep=True)
        stored.touch()
        payload = serialize_project(stored, indent=None)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO projects (id, updated_at, payload)
                VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    updated_at = excluded.updated_at,
                    payload = excluded.payload
                """,
                (stored.id, stored.updated_at, payload),
            )
        return stored

    async def delete(self, project_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM snapshots WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    async def list_templates(self) -> list[TemplateDefinition]:
        with self._connect() as conn:
            rows = conn.execute("SELECT payload FROM templates ORDER BY id ASC").fetchall()
        return [deserialize_template(row["payload"]) for row in rows]

    async def get_template(self, template_id: str) -> TemplateDefinition:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM templates WHERE id = ?", (template_id,)
            ).fetchone()
        if row is None:
            raise StorageError(f"Template not found: {template_id}", code="not_found")
        return deserialize_template(row["payload"])

    async def save_template(self, template: TemplateDefinition) -> TemplateDefinition:
        stored = template.model_copy(update={"is_builtin": False}, deep=True)
        payload = serialize_template(stored, indent=None)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO templates (id, payload)
                VALUES (?, ?)
                ON CONFLICT(id) DO UPDATE SET payload = excluded.payload
                """,
                (stored.id, payload),
            )
        return stored

    async def delete_template(self, template_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))

    async def list_snapshots(self, project_id: str) -> list[SnapshotRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, label, created_at, payload
                FROM snapshots
                WHERE project_id = ?
                ORDER BY created_at DESC
                """,
                (project_id,),
            ).fetchall()
        return [
            SnapshotRecord(
                id=row["id"],
                project_id=row["project_id"],
                label=row["label"],
                created_at=row["created_at"],
                project=deserialize_project(row["payload"]),
            )
            for row in rows
        ]

    async def save_snapshot(self, project: Project, *, label: str = "") -> SnapshotRecord:
        snap_id = uuid4().hex
        created_at = datetime.now(UTC).isoformat()
        stored = project.model_copy(deep=True)
        payload = serialize_project(stored, indent=None)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO snapshots (id, project_id, label, created_at, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (snap_id, stored.id, label, created_at, payload),
            )
        return SnapshotRecord(
            id=snap_id,
            project_id=stored.id,
            label=label,
            created_at=created_at,
            project=stored,
        )

    async def delete_snapshot(self, snapshot_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM snapshots WHERE id = ?", (snapshot_id,))
