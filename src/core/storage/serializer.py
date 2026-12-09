"""Portable `.cmf.json` and `.cmftemplate.json` serialization and schema migrations."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from core.domain import Project
from core.storage.base import StorageError
from core.templates import TemplateDefinition

CURRENT_SCHEMA_VERSION = 1
PROJECT_FILE_EXTENSION = ".cmf.json"
TEMPLATE_FILE_EXTENSION = ".cmftemplate.json"

MigrationHook = Callable[[dict[str, Any]], dict[str, Any]]

_PROJECT_MIGRATIONS: dict[int, MigrationHook] = {}
_TEMPLATE_MIGRATIONS: dict[int, MigrationHook] = {}


class SerializationError(StorageError):
    """Raised when reading/migrating an invalid `.cmf.json` or `.cmftemplate.json` file."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="invalid_data")


def register_project_migration(from_version: int, hook: MigrationHook) -> None:
    """Register a migration hook transforming a project payload from `from_version` to `+1`."""
    _PROJECT_MIGRATIONS[from_version] = hook


def register_template_migration(from_version: int, hook: MigrationHook) -> None:
    """Register a migration hook transforming a template payload from `from_version` to `+1`."""
    _TEMPLATE_MIGRATIONS[from_version] = hook


def _parse_json_dict(raw: str | bytes | dict[str, Any]) -> dict[str, Any]:
    if isinstance(raw, dict):
        return dict(raw)
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    try:
        parsed = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SerializationError(f"Invalid JSON payload: {exc}") from exc
    if not isinstance(parsed, dict):
        raise SerializationError("Top-level JSON payload must be an object")
    return parsed


def _apply_migrations(
    payload: dict[str, Any],
    migrations: dict[int, MigrationHook],
    *,
    target_version: int = CURRENT_SCHEMA_VERSION,
) -> dict[str, Any]:
    version = payload.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise SerializationError(f"Invalid or missing schema_version: {version!r}")
    if version > target_version:
        raise SerializationError(
            f"Unsupported future schema_version {version} (max supported: {target_version})"
        )

    current = dict(payload)
    while version < target_version:
        hook = migrations.get(version)
        if hook is None:
            raise SerializationError(f"No migration path from schema_version {version}")
        current = hook(current)
        current["schema_version"] = version + 1
        version += 1
    return current


def migrate_project_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Migrate a raw `.cmf.json` dictionary up to `CURRENT_SCHEMA_VERSION`."""
    return _apply_migrations(payload, _PROJECT_MIGRATIONS)


def migrate_template_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Migrate a raw `.cmftemplate.json` dictionary up to `CURRENT_SCHEMA_VERSION`."""
    return _apply_migrations(payload, _TEMPLATE_MIGRATIONS)


def serialize_project(project: Project, *, indent: int | None = 2) -> str:
    """Serialize a `Project` to portable `.cmf.json` text."""
    return project.model_dump_json(indent=indent)


def deserialize_project(raw: str | bytes | dict[str, Any]) -> Project:
    """Parse, migrate, and validate a `.cmf.json` payload into a `Project`."""
    payload = _parse_json_dict(raw)
    migrated = migrate_project_payload(payload)
    try:
        return Project.model_validate(migrated)
    except ValidationError as exc:
        raise SerializationError(f"Project validation failed: {exc}") from exc


def serialize_template(template: TemplateDefinition, *, indent: int | None = 2) -> str:
    """Serialize a `TemplateDefinition` to portable `.cmftemplate.json` text."""
    return template.model_dump_json(indent=indent)


def deserialize_template(raw: str | bytes | dict[str, Any]) -> TemplateDefinition:
    """Parse, migrate, and validate a `.cmftemplate.json` payload into a `TemplateDefinition`."""
    payload = _parse_json_dict(raw)
    migrated = migrate_template_payload(payload)
    try:
        return TemplateDefinition.model_validate(migrated)
    except ValidationError as exc:
        raise SerializationError(f"Template validation failed: {exc}") from exc
