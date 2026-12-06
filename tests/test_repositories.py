"""
Exercise evidence-routing boundaries and revision-safe catalog updates.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from attrs import evolve
from kinship.cli.research import main
from kinship.exceptions import ContractError
from kinship.research.repositories import CATALOG, PlaceRoute, Repository, RepositoryCatalog, validate_catalog
from kinship.storage.json import write_json
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER


def sample_catalog() -> RepositoryCatalog:
    """
    Build a wholly synthetic registry and a qualified locality route.

    Returns:
        RepositoryCatalog: Independent test records with no real person information.
    """
    source = Repository(
        "example-registry",
        "Example archive",
        "Example country",
        "EX",
        ("civil",),
        "https://example.org/archive",
        "https://example.org/guide",
        "English",
        "Example period",
        "Guide only; no individual search.",
        "2026-12-05",
        "guide-reviewed",
        "Check original register.",
    )
    return RepositoryCatalog((source,), (PlaceRoute("example-place", "Example country", (source.id,), "Candidate only."),))


def test_shape_roundtrip_and_invalid_routes() -> None:
    """
    Preserve source qualifications and reject broken or cross-country routing.

    Returns:
        None: Checks strict schema closure and semantic references.
    """
    catalog = sample_catalog()
    assert Codec(RepositoryCatalog).decode(CONVERTER.unstructure(catalog)) == catalog
    validate_catalog(catalog)
    for invalid in (
        evolve(catalog, sources=catalog.sources * 2),
        evolve(catalog, places=(evolve(catalog.places[0], sources=("missing",)),)),
        evolve(catalog, places=(evolve(catalog.places[0], country="Different country"),)),
        evolve(catalog, sources=(evolve(catalog.sources[0], observed_on="2026-02-30"),)),
        evolve(catalog, sources=(evolve(catalog.sources[0], url="https://user:password@example.org"),)),
    ):
        with pytest.raises(ContractError):
            validate_catalog(invalid)
    value = CONVERTER.unstructure(catalog)
    value["research_complete"] = True
    with pytest.raises(ContractError):
        Codec(RepositoryCatalog).decode(value)


def test_upsert_preserves_other_sources_and_rejects_stale_writer(tmp_path: Path) -> None:
    """
    Preserve unrelated rows and unchanged bytes when an old revision is submitted.

    Args:
        tmp_path (Path): Isolated writable archive.

    Returns:
        None: Exercises the actual CLI's explicit-root and optimistic-lock contract.
    """
    (tmp_path / "family.json").write_text("{}\n", encoding="utf-8")
    catalog = sample_catalog()
    write_json(tmp_path / CATALOG, CONVERTER.unstructure(catalog))
    before = (tmp_path / CATALOG).read_bytes()
    update = RepositoryCatalog((evolve(catalog.sources[0], id="another-source"),), ())
    input_path = tmp_path / "input.json"
    write_json(input_path, CONVERTER.unstructure(update))
    args = ["--root", str(tmp_path), "repositories", "put", "--input", str(input_path)]
    assert main(args) == 0
    assert (tmp_path / CATALOG).read_bytes() == before
    assert main([*args, "--apply", "--expected-digest", hashlib.sha256(before).hexdigest()]) == 0
    saved = (tmp_path / CATALOG).read_bytes()
    assert {row["id"] for row in json.loads(saved)["sources"]} == {"example-registry", "another-source"}
    assert main([*args, "--apply", "--expected-digest", hashlib.sha256(before).hexdigest()]) == 2
    assert (tmp_path / CATALOG).read_bytes() == saved
    assert main(["repositories", "put", "--input", str(input_path), "--apply"]) == 2


def test_filter_and_render_are_offline(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    Keep empty filters explicit and detect stale generated output without changing it.

    Args:
        tmp_path (Path): Isolated writable archive.
        capsys (pytest.CaptureFixture[str]): Captured structured output.

    Returns:
        None: Verifies read-only selection, bounded paging and rendered freshness.
    """
    (tmp_path / "family.json").write_text("{}\n", encoding="utf-8")
    write_json(tmp_path / CATALOG, CONVERTER.unstructure(sample_catalog()))
    base = ["--root", str(tmp_path), "repositories"]
    assert main([*base, "list", "--country", "Absent"]) == 0
    assert json.loads(capsys.readouterr().out)["total"] == 0
    assert main([*base, "list", "--place", "missing"]) == 2
    assert main([*base, "list", "--limit", "0"]) == 2
    assert main([*base, "render", "--check"]) == 1
    assert main([*base, "render"]) == 0
    assert main([*base, "render", "--check"]) == 0
    path = tmp_path / "research/repositories.md"
    path.write_text("stale\n", encoding="utf-8")
    assert main([*base, "render", "--check"]) == 1
    assert path.read_text(encoding="utf-8") == "stale\n"
