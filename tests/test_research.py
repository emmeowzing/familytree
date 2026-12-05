"""
Protect research identity coverage, archive failure semantics and reviewed writes.
"""

from __future__ import annotations

import argparse
import json
from email.message import Message
from http import HTTPStatus
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pytest
from cattrs.errors import BaseValidationError

from scripts import research
from scripts.archive_scan import extract_pages, matching_pages
from scripts.travel import load_records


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
        research.write_json(tmp_path / name, content)
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources/README.md").write_text("| S01 | [Example record](https://example.org/record) |\n")
    for folder in ("trees/parents", "trees/parents/child"):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
        (tmp_path / folder / "README.md").write_text("# Example profile\n")
    return tmp_path


def test_every_couple_member_is_separate_and_traversal_terminates(archive: Path) -> None:
    """
    Confirm cyclic family adjacency produces each individual exactly once.

    Args:
        archive (Path): Synthetic family archive.

    Returns:
        None: Asserts the same connected inventory from either parent.
    """
    expected = {"parent-a", "parent-b", "child"}
    assert {person.id for person in research.inventory(archive)} == expected
    assert len(research.inventory(archive, "parent-b")) == len(expected)
    with pytest.raises(ValueError, match="Unknown person"):
        research.inventory(archive, "missing")


def test_research_routes_reach_inlaws_through_their_partner(archive: Path) -> None:
    """
    Keep a shared folder from assigning the child's parents to their spouse.

    Args:
        archive (Path): Synthetic family archive.

    Returns:
        None: Checks the extra spouse hop and rejects an invalid lineage binding.
    """
    family = json.loads((archive / "family.json").read_text())
    family["branches"][0]["people"][1]["id"] = "young-household"
    research.write_json(archive / "family.json", family)
    path = archive / "studies/network-overrides.json"
    extra = json.loads(path.read_text())
    extra["couples"]["young-household"] = [["child", "Casey Example"], ["partner", "Taylor Example"]]
    extra["lineage_person"] = {"young-household": "child"}
    research.write_json(path, extra)
    _, adjacent = research.inventory_graph(archive)
    assert "partner" not in adjacent["parent-a"]
    assert research.research_routes(adjacent, "parent-a", 25)["partner"] == ["parent-a", "child", "partner"]
    extra["lineage_person"]["young-household"] = "missing"
    research.write_json(path, extra)
    with pytest.raises(ValueError, match="Lineage person"):
        research.inventory_graph(archive)


def test_frontier_bounds_cycles_without_claiming_exhaustion(archive: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    Preserve every reachable identity and distinguish a depth boundary from research completion.

    Args:
        archive (Path): Synthetic family archive with cyclic household navigation.
        capsys (pytest.CaptureFixture[str]): Captured structured command output.

    Returns:
        None: Checks bounded routes, stable inputs and explicit unfinished status.
    """
    graph = {"a": {"b", "c"}, "b": {"a", "c"}, "c": {"a", "b", "d"}, "d": {"c"}}
    before = {key: set(neighbors) for key, neighbors in graph.items()}
    assert research.research_routes(graph, "a", 0) == {"a": ["a"]}
    assert research.research_routes(graph, "a", 1) == {"a": ["a"], "b": ["a", "b"], "c": ["a", "c"]}
    assert research.research_routes(graph, "a", 25)["d"] == ["a", "c", "d"]
    assert graph == before
    with pytest.raises(ValueError, match="max-depth"):
        research.research_routes(graph, "a", 26)
    with pytest.raises(ValueError, match="Dangling"):
        research.research_routes({"a": {"missing"}}, "a", 25)
    assert research.main(["--root", str(archive), "frontier", "--start", "child", "--max-depth", "0"]) == 0
    rows = json.loads(capsys.readouterr().out)["people"]
    assert all(row["exhausted"] is False for row in rows)
    assert {row["person_id"] for row in rows if row["scope"] == "within-depth"} == {"child"}


@pytest.mark.parametrize("response", [{}, {"results": [], "pagination": {}}, {"results": [], "pagination": {"next": False}}])
def test_malformed_archive_response_is_not_no_match(response: object) -> None:
    """
    Keep missing or malformed pagination from certifying an empty search.

    Args:
        response (object): Invalid decoded archive payload.

    Returns:
        None: Asserts an error with no successfully retrieved page.
    """
    result = research.search_loc(
        research.Person("test", "Example", "branch", "", "documented"), "Example", "2026-12-05", 1, fetch=lambda _: response
    )
    assert result.outcome == "error"
    assert result.pages == 0


def test_pagination_preserves_partial_results_after_denial() -> None:
    """
    Preserve page-one citations without treating a failed second page as complete.

    Returns:
        None: Checks hit retention and incomplete coverage.
    """
    responses = iter(
        [
            {
                "results": [{"id": "https://example.org/page", "title": "Example notice"}],
                "pagination": {"next": "https://example.org/next"},
                "search": {"query": "example"},
            },
            HTTPError("https://example.org/next", HTTPStatus.FORBIDDEN, "Denied", Message(), None),
        ]
    )

    def fetch(url: str) -> object:
        """
        Replay one successful page and one access failure.

        Args:
            url (str): Generated request locator.

        Returns:
            object: Next synthetic response.

        Raises:
            HTTPError: The replayed second request is denied.
        """
        assert "loc.gov" in url
        response = next(responses)
        if isinstance(response, HTTPError):
            raise response
        return response

    result = research.search_loc(research.Person("test", "Example", "branch", "", "documented"), "Example", "2026-12-05", 2, fetch)
    assert result.outcome == "partial"
    assert result.pages == 1
    assert len(result.hits) == 1


def test_ignored_query_cannot_be_recorded_as_a_successful_search() -> None:
    """
    Reject a live-observed API shape that silently drops advanced search terms.

    Returns:
        None: Verifies a successful response with an empty query remains an error.
    """
    payload = {"results": [], "pagination": {"next": None}, "search": {"query": ""}}
    result = research.search_loc(
        research.Person("test", "Example", "branch", "", "documented"), "Example", "2026-12-05", 1, lambda _: payload
    )
    assert result.outcome == "error"
    assert "did not acknowledge" in result.notes


def test_page_queries_and_local_dates_preserve_search_scope() -> None:
    """
    Request OCR page results and apply inclusive local dates after retrieval.

    Returns:
        None: Checks encoded expressions, newspaper scope and date boundaries.
    """
    parameters = parse_qs(urlsplit(research.query_url('"Alex Example"', lccn="sn12345678")).query)
    assert parameters["q"] == ['"Alex Example"']
    assert parameters["dl"] == ["page"]
    assert parameters["fa"] == ["number_lccn:sn12345678"]
    payload = {
        "search": {"query": '"alex example"'},
        "pagination": {"next": None},
        "results": [
            {"url": f"https://www.loc.gov/resource/sn12345678/{year}-01-01/ed-1/?sp=1", "title": "Example paper", "date": f"{year}-01-01"}
            for year in (1899, 1900, 1901)
        ],
    }
    result = research.search_loc(
        research.Person("test", "Alex Example", "branch", "", "documented"),
        '"Alex Example"',
        "2026-12-05",
        1,
        lambda _: payload,
        lccn="sn12345678",
        start_date="1900-01-01",
        end_date="1900-12-31",
    )
    assert result.outcome == "results"
    assert [hit.date for hit in result.hits] == ["1900-01-01"]
    assert "Local inclusive date filter" in result.scope


def test_local_scan_retains_citations_and_excludes_restricted_people(archive: Path) -> None:
    """
    Keep raw newspaper prose out of receipts and honor profile restrictions.

    Args:
        archive (Path): Synthetic archive root.

    Returns:
        None: Checks page matching, restricted selection and citation-only storage.
    """
    rows = json.loads((archive / "research/people.json").read_text())
    rows[1]["search_allowed"] = False
    rows[1]["obituary_status"] = "restricted"
    rows[1]["reason"] = "Name-only synthetic living-person record"
    research.write_json(archive / "research/people.json", rows)
    (archive / "issue.txt").write_text("Alex\nExample worked at a synthetic mill. Bailey Example.\fCasey Example")
    manifest = archive / "manifest.json"
    research.write_json(manifest, [{"file": "issue.txt", "url": "https://example.org/issue", "title": "Example Gazette"}])
    assert research.main(["--root", str(archive), "scan", "--all", "--manifest", str(manifest)]) == 0
    attempts = research.load_attempts(archive)
    assert {item.person_ids[0] for item in attempts} == {"parent-a", "child"}
    assert all(item.outcome == "results" for item in attempts)
    assert "synthetic mill" not in (archive / "research/searches.jsonl").read_text()


def test_empty_or_truncated_text_remains_partial(archive: Path) -> None:
    """
    Prevent blank scans and omitted pages from becoming a completed negative search.

    Args:
        archive (Path): Synthetic archive root.

    Returns:
        None: Checks explicit incomplete receipts.
    """
    (archive / "issue.txt").write_text("\fAlex Example\fCasey Example")
    manifest = archive / "manifest.json"
    research.write_json(manifest, [{"file": "issue.txt", "url": "https://example.org/issue", "title": "Example Gazette"}])
    assert research.main(["--root", str(archive), "scan", "--person", "parent-a", "--manifest", str(manifest), "--max-pages", "1"]) == 1
    result = research.load_attempts(archive)[0]
    assert result.outcome == "partial"
    assert "Truncated: True" in result.notes


def test_file_scan_preserves_sources_and_avoids_substring_names(tmp_path: Path) -> None:
    """
    Retain caller-owned bytes and avoid matching a name inside a longer surname.

    Args:
        tmp_path (Path): Isolated input directory.

    Returns:
        None: Checks normalization and source preservation.
    """
    path = tmp_path / "issue.txt"
    original = "Alex Exampleton\fALEX\nEXAMPLE\fother page\f"
    path.write_text(original)
    pages, truncated = extract_pages(path, 2)
    assert truncated
    assert matching_pages(pages, ["Alex Example"]) == [2]
    assert path.read_text() == original


def test_profile_permission_is_not_coerced_from_text(archive: Path) -> None:
    """
    Prevent a malformed textual false value from enabling historical searches.

    Args:
        archive (Path): Synthetic family archive.

    Returns:
        None: Verifies rejection at the typed data boundary.
    """
    path = archive / "research/people.json"
    rows = json.loads(path.read_text())
    rows[0]["search_allowed"] = "false"
    research.write_json(path, rows)
    with pytest.raises(BaseValidationError):
        research.profiles(archive)


@pytest.mark.parametrize("value", ["", "Example", {}])
def test_profile_sequences_require_json_arrays(archive: Path, value: object) -> None:
    """
    Reject empty and populated non-array values before iterating aliases.

    Args:
        archive (Path): Synthetic family archive.
        value (object): Wrong container type that ordinary iteration could accept.

    Returns:
        None: Checks the converter's generic-container boundary.
    """
    path = archive / "research/people.json"
    rows = json.loads(path.read_text())
    rows[0]["aliases"] = value
    research.write_json(path, rows)
    with pytest.raises(BaseValidationError):
        research.profiles(archive)


def test_query_override_cannot_attribute_one_query_to_every_person(archive: Path) -> None:
    """
    Reject an ambiguous batch search before making any network request.

    Args:
        archive (Path): Synthetic family archive.

    Returns:
        None: Checks failure and absence of a receipt file.
    """
    assert research.main(["--root", str(archive), "search", "--all", "--query", "Example"]) == 2
    assert not (archive / "research/searches.jsonl").exists()


def test_render_and_reviewed_event_are_idempotent(archive: Path) -> None:
    """
    Preserve profile prose and append a reviewed event only once.

    Args:
        archive (Path): Synthetic family archive.

    Returns:
        None: Checks stable regeneration and event preview/apply behavior.
    """
    args = argparse.Namespace(root=archive, check=False)
    assert research.command_render(args) == 0
    assert research.command_render(argparse.Namespace(root=archive, check=True)) == 0
    path = archive / "event.json"
    research.write_json(path, {"date": "1900", "event": "Appeared in a record", "status": "recorded", "sources": ["S01"]})
    event_args = argparse.Namespace(root=archive, person="child", input=path, apply=False)
    assert research.command_event(event_args) == 0
    assert json.loads((archive / "timelines.json").read_text()) == {}
    event_args.apply = True
    assert research.command_event(event_args) == research.command_event(event_args) == 0
    assert len(json.loads((archive / "timelines.json").read_text())["child"]) == 1


def test_failed_atomic_replace_keeps_source_and_cleans_temporary_file(archive: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Retain recoverable input bytes if final replacement fails.

    Args:
        archive (Path): Synthetic family archive.
        monkeypatch (pytest.MonkeyPatch): Scoped fault injection.

    Returns:
        None: Checks original bytes and temporary-file cleanup.
    """
    path = archive / "timelines.json"
    before = path.read_bytes()

    def fail_replace(self: Path, target: Path) -> Path:
        """
        Simulate a failed filesystem replacement.

        Args:
            self (Path): Temporary source.
            target (Path): Intended destination.

        Returns:
            Path: Never returns because replacement fails.

        Raises:
            OSError: Simulated filesystem failure.
        """
        raise OSError("simulated replacement failure")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated"):
        research.write_json(path, {"changed": True})
    assert path.read_bytes() == before
    assert not list(archive.glob(".research-*"))


def test_travel_retains_candidate_identity_and_requires_original_images(archive: Path) -> None:
    """
    Reject unretained manifests and keep duplicate observations distinct from trips.

    Args:
        archive (Path): Synthetic archive root.

    Returns:
        None: Checks image custody, source references and unchanged candidate status.
    """
    row = {
        "id": "example-manifest",
        "person_id": "child",
        "recorded_name": "Casey Example",
        "kind": "manifest",
        "identity": "candidate",
        "origin": "Example country",
        "origin_role": "recorded-country",
        "departure": "Example port",
        "departure_country": "Example country",
        "destination": "Other country",
        "arrival": "Other port",
        "date": "1900",
        "vessel": "Example ship",
        "direction": "inbound",
        "language": "English",
        "sources": ["S01"],
        "images": [],
        "note": "No family identity bridge established.",
    }
    path = archive / "research/travel.json"
    research.write_json(path, [row])
    with pytest.raises(ValueError, match="retained original"):
        load_records(archive)
    row["images"] = ["../outside.jpg"]
    research.write_json(path, [row])
    with pytest.raises(ValueError, match="under sources"):
        load_records(archive)
    (archive / "sources/example.jpg").write_bytes(b"synthetic image fixture")
    row["images"] = ["sources/example.jpg"]
    research.write_json(path, [row])
    before = path.read_bytes()
    assert load_records(archive)[0].identity == "candidate"
    assert path.read_bytes() == before
    research.write_json(path, [row, row])
    with pytest.raises(ValueError, match="unique"):
        load_records(archive)
    row["sources"] = ["S999"]
    research.write_json(path, [row])
    with pytest.raises(ValueError, match="Unregistered"):
        load_records(archive)
