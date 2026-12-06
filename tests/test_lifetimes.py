"""
Protect conflicting dates, complete coverage and reviewed lifetime updates.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from kinship.cli.research import main as research_main
from kinship.domain.events import Lifespan
from kinship.exceptions import ContractError
from kinship.research.lifetimes import REGISTER, coverage_rows
from kinship.storage.json import write_json as research_write_json
from kinship.storage.schema import Codec


@pytest.mark.parametrize(
    "value",
    [
        [1880],
        [1880, 1881, 1882],
        [1882, 1880],
        [1880, 1880],
        [True, 1881],
        ["1880", 1881],
        [1399, 1881],
    ],
)
def test_invalid_year_ranges(value: object) -> None:
    """
    Reject malformed intervals before they can enter a chronology.

    Args:
        value (object): Invalid JSON interval or semantic range.

    Returns:
        None: Checks strict schema or lifespan validation without coercion.
    """
    with pytest.raises((ContractError, ValueError)):
        Codec(Lifespan).decode({"sources": ["S01"], "birth_year_range": value, "note": "Conflicting sources."}).bounds({"S01"})


def test_ranges_preserve_bounds_and_reject_invalid_observations() -> None:
    """
    Preserve supported uncertainty without selecting a preferred date.

    Returns:
        None: Verifies endpoint envelopes, observation bounds and mandatory basis.
    """
    span = Lifespan(["S01"], death_year=1900, birth_year_range=(1840, 1844), note="Printed date conflicts with enlistment age.")
    assert span.endpoint("birth") == (1840, 1844)
    assert span.bounds({"S01"}) == (1840, 1900)
    for record in (
        Lifespan(["S01"], birth_year_range=(1840, 1844)),
        Lifespan(["S01"], birth_year=1840, birth_year_range=(1840, 1844), note="Duplicate endpoint."),
        Lifespan(["S01"], death_year=1839, birth_year_range=(1840, 1844), note="Impossible chronology."),
        Lifespan(["S01"], observed_years=[1839], birth_year_range=(1840, 1844), note="Observation before birth."),
    ):
        with pytest.raises(ValueError):
            record.bounds({"S01"})


@pytest.fixture
def lifetime_archive(archive: Path) -> Path:
    """
    Add independent dated, partial and restricted synthetic records.

    Args:
        archive (Path): Minimal three-person research archive.

    Returns:
        Path: Existing archive with complete lifespan-register coverage.
    """
    research_write_json(
        archive / REGISTER,
        {
            "parent-a": {"sources": ["S01"], "birth_year": 1800, "death_year": 1870},
            "parent-b": {"sources": ["S01"], "observed_years": [1840]},
            "child": {"sources": []},
        },
    )
    research_write_json(
        archive / "research/people.json",
        [
            {"person_id": key, "search_allowed": key != "child", "reason": "Approved name only." if key == "child" else ""}
            for key in ("parent-a", "parent-b", "child")
        ],
    )
    return archive


def test_audit_covers_every_person_without_writes(lifetime_archive: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    Keep global counts while filtering incomplete historical records.

    Args:
        lifetime_archive (Path): Synthetic register including a restricted person.
        capsys (pytest.CaptureFixture[str]): Captured structured output.

    Returns:
        None: Asserts complete classification, selected rows and byte preservation.
    """
    before = (lifetime_archive / REGISTER).read_bytes()
    rows = coverage_rows(lifetime_archive)
    assert {row.person_id: row.status for row in rows} == {
        "child": "scope-limited",
        "parent-a": "both-endpoints",
        "parent-b": "partial",
    }
    assert research_main(["--root", str(lifetime_archive), "lifetimes", "audit", "--gaps"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["people"] == 3
    assert [row["person_id"] for row in result["rows"]] == ["parent-b"]
    assert (lifetime_archive / REGISTER).read_bytes() == before
    assert research_main(["--root", str(lifetime_archive), "lifetimes", "audit", "--person", "missing"]) == 2


def test_reviewed_update_and_concurrent_revision(lifetime_archive: Path, tmp_path: Path) -> None:
    """
    Require a reviewed revision and preserve independent records on update.

    Args:
        lifetime_archive (Path): Synthetic editable source archive.
        tmp_path (Path): Temporary reviewed batch destination.

    Returns:
        None: Verifies preview, optimistic concurrency and selective durable update.
    """
    register = lifetime_archive / REGISTER
    before = register.read_bytes()
    digest = hashlib.sha256(before).hexdigest()
    batch = tmp_path / "reviewed.json"
    update = {"sources": ["S01"], "birth_year_range": [1801, 1802], "death_year": 1871, "note": "Two source dates disagree."}
    research_write_json(batch, {"parent-b": update})
    command = ["--root", str(lifetime_archive), "lifetimes", "record", "--input", str(batch)]
    assert research_main(command) == 0
    assert register.read_bytes() == before
    assert research_main([*command, "--apply"]) == 2
    assert research_main([*command, "--apply", "--expected-digest", "0" * 64]) == 2
    assert register.read_bytes() == before
    assert research_main([*command, "--apply", "--expected-digest", digest]) == 0
    result = json.loads(register.read_bytes())
    assert result["parent-b"] == update
    assert result["parent-a"] == json.loads(before)["parent-a"]
    saved = register.read_bytes()
    assert research_main([*command, "--apply", "--expected-digest", digest]) == 2
    assert register.read_bytes() == saved


@pytest.mark.parametrize(
    "updates",
    [
        {},
        {"missing": {"sources": []}},
        {"parent-b": {"sources": ["S99"], "birth_year": 1800}},
        {"child": {"sources": ["S01"], "birth_year": 1830}},
        {"child": {"sources": ["S01"], "observed_years": [1840]}},
    ],
)
def test_update_scope_and_citation_guards(lifetime_archive: Path, tmp_path: Path, updates: dict[str, object]) -> None:
    """
    Reject unreviewable references and dates outside the research scope.

    Args:
        lifetime_archive (Path): Synthetic source with a name-only person.
        tmp_path (Path): Temporary batch destination.
        updates (dict[str, object]): Invalid replacement map.

    Returns:
        None: Confirms rejected previews leave the register unchanged.
    """
    register = lifetime_archive / REGISTER
    before = register.read_bytes()
    batch = tmp_path / "invalid.json"
    research_write_json(batch, updates)
    assert research_main(["--root", str(lifetime_archive), "lifetimes", "record", "--input", str(batch)]) == 2
    assert register.read_bytes() == before
