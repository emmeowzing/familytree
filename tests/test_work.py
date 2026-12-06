"""
Check occupational denominators, scope and revision-safe evidence updates.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from attrs import evolve
from kinship.analysis.work import WORK_PATH, WorkRecord, summarize_work, validate_work
from kinship.cli.research import main
from kinship.domain.people import Profile
from kinship.exceptions import ContractError
from kinship.storage.json import write_json
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER


def observation() -> WorkRecord:
    """Build one synthetic observation with no private family evidence."""
    return WorkRecord("row", "parent-a", "civilian", "Carpentry", "Carpenter", "1900", "", ("S01",), "supported", "Census entry.")


def test_counts_are_unique_pairs_and_do_not_promote_candidates() -> None:
    record = observation()
    records = (
        record,
        evolve(record, id="repeat", date="1910"),
        evolve(record, id="career", category="Agriculture"),
        evolve(record, id="candidate", person_id="parent-b", status="candidate"),
        evolve(record, id="service", person_id="parent-b", kind="military"),
    )
    profiles = (Profile("parent-a"), Profile("parent-b"), Profile("child", search_allowed=False))
    result = summarize_work(records, profiles)
    assert result.categories == (("Agriculture", 1), ("Carpentry", 1))
    assert result.civilian_people == ("parent-a",)
    assert result.military_people == ("parent-b",)
    assert result.unrecorded_people == ("parent-b",)
    assert result.restricted_people == ("child",)
    assert summarize_work(tuple(reversed(records)), tuple(reversed(profiles))) == result
    assert summarize_work(records + records, profiles) == result
    assert summarize_work((), profiles).categories == ()
    assert record.date == "1900"
    with pytest.raises(ContractError):
        summarize_work((evolve(record, person_id="child"),), profiles)
    with pytest.raises(ContractError):
        summarize_work((), profiles + profiles)


def test_evidence_contract_and_update_protection(archive: Path) -> None:
    record = observation()
    assert Codec(WorkRecord).decode(CONVERTER.unstructure(record)) == record
    for invalid in (evolve(record, sources=()), evolve(record, sources=("S99",)), evolve(record, person_id="missing")):
        with pytest.raises(ContractError):
            validate_work((invalid,), archive)
    with pytest.raises(ContractError):
        validate_work((record, record), archive)
    write_json(archive / WORK_PATH, CONVERTER.unstructure((record,)))
    before = (archive / WORK_PATH).read_bytes()
    update = evolve(record, id="second", person_id="parent-b")
    batch = archive / "batch.json"
    write_json(batch, CONVERTER.unstructure((update,)))
    args = ["--root", str(archive), "work", "put", "--input", str(batch)]
    assert main(args) == 0
    assert (archive / WORK_PATH).read_bytes() == before
    digest = hashlib.sha256(before).hexdigest()
    assert main([*args, "--apply", "--expected-digest", digest]) == 0
    saved = (archive / WORK_PATH).read_bytes()
    assert {row["id"] for row in json.loads(saved)} == {"row", "second"}
    assert main([*args, "--apply", "--expected-digest", digest]) == 2
    assert (archive / WORK_PATH).read_bytes() == saved
    assert main(["work", "put", "--input", str(batch), "--apply"]) == 2


def test_query_is_read_only_and_filters_before_pagination(archive: Path, capsys: pytest.CaptureFixture[str]) -> None:
    records = (observation(), evolve(observation(), id="service", kind="military"))
    write_json(archive / WORK_PATH, CONVERTER.unstructure(records))
    before = (archive / WORK_PATH).read_bytes()
    assert main(["--root", str(archive), "work", "list", "--kind", "military", "--limit", "1"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["total"] == 1
    assert result["records"][0]["id"] == "service"
    assert (archive / WORK_PATH).read_bytes() == before
    assert main(["--root", str(archive), "work", "list", "--limit", "0"]) == 2
