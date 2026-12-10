"""Pure-Python Undo/Redo manager, spreadsheet row tools, TSV helpers, and tree CRUD."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from core.domain import BilingualText, Project, TreeNode, collect_node_ids
from i18n.manager import parse_localized_number, to_persian_digits


@dataclass
class UndoManager:
    """Bounded snapshot-based Undo/Redo stack for `Project` edits."""

    max_history: int = 50
    _undo_stack: list[tuple[Project, str]] = field(default_factory=list, repr=False)
    _redo_stack: list[tuple[Project, str]] = field(default_factory=list, repr=False)

    @property
    def can_undo(self) -> bool:
        """True when at least one undo snapshot exists."""
        return len(self._undo_stack) > 0

    @property
    def can_redo(self) -> bool:
        """True when at least one redo snapshot exists."""
        return len(self._redo_stack) > 0

    def record(self, project: Project, label: str = "") -> None:
        """Save `project` snapshot onto the undo stack and clear redo history."""
        self._undo_stack.append((project.model_copy(deep=True), label))
        if len(self._undo_stack) > self.max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self, current: Project) -> Project | None:
        """Pop the previous snapshot and push `current` onto the redo stack."""
        if not self._undo_stack:
            return None
        prev, label = self._undo_stack.pop()
        self._redo_stack.append((current.model_copy(deep=True), label))
        return prev.model_copy(deep=True)

    def redo(self, current: Project) -> Project | None:
        """Pop the next snapshot from redo stack and push `current` onto undo stack."""
        if not self._redo_stack:
            return None
        nxt, label = self._redo_stack.pop()
        self._undo_stack.append((current.model_copy(deep=True), label))
        return nxt.model_copy(deep=True)

    def clear(self) -> None:
        """Reset both undo and redo history stacks."""
        self._undo_stack.clear()
        self._redo_stack.clear()


# ---------------------------------------------------------------------------
# Pure spreadsheet row tools (unit-tested without Flet)
# ---------------------------------------------------------------------------


def fill_right(values: Sequence[float], start_index: int = 0) -> list[float]:
    """Copy `values[start_index]` across all subsequent columns."""
    out = [float(v) for v in values]
    if not out or not 0 <= start_index < len(out):
        return out
    seed = out[start_index]
    for idx in range(start_index + 1, len(out)):
        out[idx] = seed
    return out


def fill_production_only(
    values: Sequence[float],
    n_construction: int,
    fill_value: float | None = None,
) -> list[float]:
    """Zero construction periods and fill production periods with `fill_value` (or P1 value)."""
    out = [float(v) for v in values]
    if not out:
        return out
    start = max(0, min(n_construction, len(out)))
    for idx in range(start):
        out[idx] = 0.0
    if start < len(out):
        seed = float(fill_value) if fill_value is not None else out[start]
        for idx in range(start, len(out)):
            out[idx] = seed
    return out


def apply_growth(
    values: Sequence[float],
    start_index: int,
    growth_rate: float,
) -> list[float]:
    """Compound `values[start_index]` by `(1 + growth_rate)` across subsequent periods."""
    out = [float(v) for v in values]
    if not out or not 0 <= start_index < len(out):
        return out
    base = out[start_index]
    for offset, idx in enumerate(range(start_index, len(out))):
        out[idx] = base * ((1.0 + growth_rate) ** offset)
    return out


def interpolate_series(
    values: Sequence[float],
    start_index: int = 0,
    end_index: int | None = None,
) -> list[float]:
    """Linearly interpolate between `start_index` and `end_index` (inclusive)."""
    out = [float(v) for v in values]
    if len(out) < 2:
        return out
    end = len(out) - 1 if end_index is None else end_index
    if not 0 <= start_index < end < len(out):
        return out
    v0 = out[start_index]
    v1 = out[end]
    span = end - start_index
    for step in range(1, span):
        out[start_index + step] = v0 + (v1 - v0) * (step / span)
    return out


def scale_series(values: Sequence[float], factor: float) -> list[float]:
    """Multiply every cell in `values` by `factor`."""
    return [float(v) * factor for v in values]


def clear_series(length: int) -> list[float]:
    """Return a zeroed series of length `length`."""
    return [0.0] * max(0, length)


def parse_tsv_matrix(raw_text: str) -> list[list[float]]:
    """Parse tab-separated (or newline-separated) localized numbers into a 2D float matrix."""
    rows: list[list[float]] = []
    for raw_line in raw_text.splitlines():
        if not raw_line.strip():
            continue
        cells = raw_line.split("\t")
        parsed_row: list[float] = []
        for cell in cells:
            stripped = cell.strip()
            parsed_row.append(0.0 if stripped == "" else parse_localized_number(stripped))
        rows.append(parsed_row)
    return rows


def format_tsv_rows(
    rows: Sequence[Sequence[float]],
    *,
    decimals: int = 2,
    persian_digits: bool = False,
) -> str:
    """Serialize a 2D numeric matrix into clipboard-ready TSV text."""
    lines: list[str] = []
    for row in rows:
        formatted = [f"{val:.{decimals}f}" for val in row]
        line = "\t".join(formatted)
        lines.append(to_persian_digits(line) if persian_digits else line)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Pure tree CRUD operations (unit-tested without Flet)
# ---------------------------------------------------------------------------


def slugify_node_id(raw: str, existing_ids: set[str], *, prefix: str = "node") -> str:
    """Generate a unique valid `^[a-z][a-z0-9_]*$` identifier."""
    cleaned = re.sub(r"[^a-z0-9_]+", "_", raw.strip().lower()).strip("_")
    if not cleaned or not cleaned[0].isalpha():
        cleaned = f"{prefix}_{cleaned}" if cleaned else prefix
    candidate = cleaned
    counter = 2
    while candidate in existing_ids:
        candidate = f"{cleaned}_{counter}"
        counter += 1
    return candidate


def _clone_tree(tree: Sequence[TreeNode]) -> list[TreeNode]:
    return [node.model_copy(deep=True) for node in tree]


def find_tree_node(tree: Sequence[TreeNode], node_id: str) -> TreeNode | None:
    """Find a `TreeNode` recursively by ID."""
    for node in tree:
        if node.id == node_id:
            return node
        found = find_tree_node(node.children, node_id)
        if found is not None:
            return found
    return None


def add_tree_node(
    tree: Sequence[TreeNode],
    *,
    parent_id: str | None,
    node: TreeNode,
) -> list[TreeNode]:
    """Insert `node` under `parent_id` (or at root when `parent_id` is None)."""
    cloned = _clone_tree(tree)
    new_node = node.model_copy(deep=True)
    if parent_id is None:
        cloned.append(new_node)
        return cloned

    parent = find_tree_node(cloned, parent_id)
    if parent is None:
        raise KeyError(f"Parent node not found: {parent_id}")
    if parent.driver is not None:
        raise ValueError(f"Cannot add child under leaf node '{parent_id}'")
    parent.children.append(new_node)
    return cloned


def rename_tree_node(
    tree: Sequence[TreeNode],
    node_id: str,
    label: BilingualText,
) -> list[TreeNode]:
    """Rename `node_id` recursively."""
    cloned = _clone_tree(tree)
    target = find_tree_node(cloned, node_id)
    if target is None:
        raise KeyError(f"Tree node not found: {node_id}")
    target.label = label.model_copy(deep=True)
    return cloned


def _clone_subtree_with_unique_ids(node: TreeNode, used_ids: set[str]) -> TreeNode:
    new_id = slugify_node_id(f"{node.id}_copy", used_ids)
    used_ids.add(new_id)
    new_children = [_clone_subtree_with_unique_ids(ch, used_ids) for ch in node.children]
    return TreeNode(
        id=new_id,
        label=BilingualText(en=f"{node.label.en} (Copy)", fa=f"{node.label.fa} (کپی)"),
        group=node.group,
        enabled=node.enabled,
        driver=node.driver.model_copy(deep=True) if node.driver is not None else None,
        children=new_children,
        notes=node.notes,
    )


def duplicate_tree_node(
    tree: Sequence[TreeNode],
    node_id: str,
) -> tuple[list[TreeNode], str | None]:
    """Duplicate `node_id` (and any subtree) right after the original; return new tree + new ID."""
    cloned = _clone_tree(tree)
    used_ids = set(collect_node_ids(cloned))

    def _walk(siblings: list[TreeNode]) -> str | None:
        for idx, item in enumerate(siblings):
            if item.id == node_id:
                dup = _clone_subtree_with_unique_ids(item, used_ids)
                siblings.insert(idx + 1, dup)
                return dup.id
            if item.children:
                created = _walk(item.children)
                if created is not None:
                    return created
        return None

    new_id = _walk(cloned)
    return cloned, new_id


def reorder_tree_node(
    tree: Sequence[TreeNode],
    node_id: str,
    direction: int,
) -> list[TreeNode]:
    """Move `node_id` up (`direction < 0`) or down (`direction > 0`) among its siblings."""
    cloned = _clone_tree(tree)

    def _walk(siblings: list[TreeNode]) -> bool:
        for idx, item in enumerate(siblings):
            if item.id == node_id:
                target_idx = idx - 1 if direction < 0 else idx + 1
                if 0 <= target_idx < len(siblings):
                    siblings[idx], siblings[target_idx] = siblings[target_idx], siblings[idx]
                return True
            if item.children and _walk(item.children):
                return True
        return False

    _walk(cloned)
    return cloned


def toggle_tree_node(tree: Sequence[TreeNode], node_id: str) -> list[TreeNode]:
    """Toggle `enabled` state on `node_id`."""
    cloned = _clone_tree(tree)
    target = find_tree_node(cloned, node_id)
    if target is None:
        raise KeyError(f"Tree node not found: {node_id}")
    target.enabled = not target.enabled
    return cloned


def delete_tree_node(tree: Sequence[TreeNode], node_id: str) -> list[TreeNode]:
    """Remove `node_id` from `tree`."""
    cloned = _clone_tree(tree)

    def _walk(siblings: list[TreeNode]) -> bool:
        for idx, item in enumerate(siblings):
            if item.id == node_id:
                siblings.pop(idx)
                return True
            if item.children and _walk(item.children):
                return True
        return False

    _walk(cloned)
    return cloned
