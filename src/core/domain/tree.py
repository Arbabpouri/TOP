"""Hierarchical bilingual model node tree."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from core.domain.common import BilingualText, DomainModel
from core.domain.drivers import DriverSpec

NodeGroup = Literal[
    "capex",
    "opex",
    "revenue",
    "working_capital",
    "financing",
    "other",
]


class TreeNode(DomainModel):
    """Recursive group or leaf node in a project's analytical tree."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    label: BilingualText
    group: NodeGroup
    enabled: bool = True
    driver: DriverSpec | None = None
    children: list[TreeNode] = Field(default_factory=list)
    notes: str = ""

    @property
    def is_leaf(self) -> bool:
        """True when the node has no child nodes."""
        return len(self.children) == 0

    @model_validator(mode="after")
    def _validate_leaf_or_group(self) -> TreeNode:
        if self.children and self.driver is not None:
            raise ValueError(
                f"Group node '{self.id}' cannot define both children and a leaf driver"
            )
        return self


def collect_node_ids(nodes: list[TreeNode]) -> list[str]:
    """Flatten all node IDs in pre-order traversal."""
    ids: list[str] = []
    for node in nodes:
        ids.append(node.id)
        if node.children:
            ids.extend(collect_node_ids(node.children))
    return ids


def validate_unique_node_ids(nodes: list[TreeNode]) -> None:
    """Raise `ValueError` if duplicate node IDs appear anywhere in `nodes`."""
    seen: set[str] = set()
    for node_id in collect_node_ids(nodes):
        if node_id in seen:
            raise ValueError(f"Duplicate node id in tree: '{node_id}'")
        seen.add(node_id)
