"""
Verify bundled resource lookup and explicit ownership of archive writes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from kinship.cli.research import main
from kinship.research.inventory import inventory
from kinship.storage.paths import bundled_root, data_root, repository_root


def test_bundled_inventory_outside_checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """
    Read installed evidence from an unrelated directory without source writes.

    Args:
        tmp_path (Path): Empty directory outside the source checkout.
        monkeypatch (pytest.MonkeyPatch): Restored working-directory override.
        capsys (pytest.CaptureFixture[str]): Captured machine-readable output.

    Returns:
        None: Asserts full inventory, unchanged resources and write rejection.
    """
    resource = bundled_root()
    source = resource / "research/people.json"
    before = source.read_bytes()
    monkeypatch.chdir(tmp_path)
    assert main(["inventory"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert {row["id"] for row in rows} == {person.id for person in inventory(resource)}
    assert main(["render"]) == 2
    assert source.read_bytes() == before
    assert list(tmp_path.iterdir()) == []


def test_explicit_roots_do_not_fall_back_to_bundled_data(tmp_path: Path) -> None:
    """
    Diagnose missing explicit archives instead of operating on another dataset.

    Args:
        tmp_path (Path): Empty directory with no archive or package manifests.

    Returns:
        None: Asserts both source-root errors and the actual workspace mapping.
    """
    with pytest.raises(ValueError, match="No Kinship archive"):
        data_root(tmp_path)
    with pytest.raises(ValueError, match="existing Kinship checkout"):
        repository_root(tmp_path)
    workspace = Path(__file__).resolve().parents[1]
    assert data_root(workspace) == bundled_root()
    assert repository_root(workspace / "pkg/kinship/src") == workspace
