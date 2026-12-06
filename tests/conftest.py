"""
Provide isolated archive fixtures shared by boundary and contract checks.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from kinship.storage.json import write_json as research_write_json


@pytest.fixture
def archive(tmp_path: Path) -> Path:
    """
    Build a synthetic household and separate unresolved candidate.

    Args:
        tmp_path (Path): Isolated pytest directory.

    Returns:
        Path: Minimal archive root with three independent people.
    """
    documents = {
        "family.json": {
            "branches": [
                {
                    "id": "example",
                    "people": [
                        {"id": "household", "label": "Parents", "folder": "trees/parents", "status": "documented"},
                        {
                            "id": "child",
                            "label": "Casey Example",
                            "folder": "trees/parents/child",
                            "status": "documented",
                            "parent": "household",
                        },
                    ],
                }
            ]
        },
        "studies/network-overrides.json": {"couples": {"household": [["parent-a", "Alex Example"], ["parent-b", "Bailey Example"]]}},
        "studies/fackler-leads/relationships.json": {"nodes": {}, "edges": []},
        "timelines.json": {},
        "research/people.json": [{"person_id": key} for key in ("parent-a", "parent-b", "child")],
    }
    for name, content in documents.items():
        research_write_json(tmp_path / name, content)
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources/README.md").write_text("| S01 | [Example record](https://example.org/record) |\n")
    for folder in ("trees/parents", "trees/parents/child"):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
        (tmp_path / folder / "README.md").write_text("# Example profile\n")
    return tmp_path
