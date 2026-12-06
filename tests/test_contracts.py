"""
Test record schemas, source-preserving migration and independent graph invariants.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from attr.exceptions import FrozenInstanceError
from attrs import evolve
from hypothesis import given
from hypothesis import strategies as st
from jsonschema import Draft202012Validator
from kinship.cli.research import main as research_main
from kinship.domain.layout import Family, NetworkOverrides, ResearchCluster
from kinship.domain.people import Person, Profile
from kinship.domain.relationships import Relationship
from kinship.domain.types import RelationshipKind
from kinship.exceptions import ContractError
from kinship.graph.topology import Household, RelationshipClaim, Topology, build_topology, validate_topology
from kinship.storage.json import write_json as research_write_json
from kinship.storage.schema import Codec, schema_for, validate_value
from kinship.storage.serialization import CONVERTER
from kinship.validation import contracts
from kinship.validation.contracts import ArchiveContract, schema_documents
from kinship.validation.migration import migrate_relationships


def people() -> tuple[Person, ...]:
    """
    Supply independent synthetic identities for relationship-law checks.

    Returns:
        tuple[Person, ...]: Three distinct identities with no inferred ages or gender roles.
    """
    return tuple(Person(key, f"{key.title()} Example", "example", "", "record-named") for key in ("alex", "bailey", "casey"))


def topology(*relations: Relationship) -> Topology:
    """
    Bind synthetic source claims without introducing household membership.

    Args:
        *relations (Relationship): Independently recorded relationships.

    Returns:
        Topology: Complete graph containing all three synthetic identities.
    """
    return Topology(
        people(), (), (), tuple(RelationshipClaim(relation, f"synthetic.json#claims/{index}") for index, relation in enumerate(relations))
    )


@pytest.mark.parametrize(
    ("field", "value", "keyword"),
    [
        ("name", 123, "type"),
        ("name", "", "minLength"),
        ("status", "verified-forever", "enum"),
        ("unexpected", "must not disappear", "additionalProperties"),
    ],
)
def test_person_schema_rejects_unknown_or_malformed_fields(field: str, value: object, keyword: str) -> None:
    """
    Reject malformed identities without coercion or silent key deletion.

    Args:
        field (str): Field changed or added to a valid identity.
        value (object): Invalid candidate field value.
        keyword (str): Expected violated schema constraint.

    Returns:
        None: Asserts a bounded domain diagnostic and input preservation.
    """
    source: dict[str, object] = CONVERTER.unstructure(people()[0])
    source[field] = value
    before = copy.deepcopy(source)
    with pytest.raises(ContractError, match=keyword):
        Codec(Person).decode(source)
    assert source == before


def test_profile_owns_immutable_nested_collections() -> None:
    """
    Separate decoded aliases and citations from mutable caller-owned JSON.

    Returns:
        None: Checks tuple ownership, frozen field assignment and strict permission types.
    """
    aliases = ["Alex Alternate"]
    source = {"person_id": "alex", "aliases": aliases}
    profile = Codec(Profile).decode(source)
    aliases.append("Later edit")
    assert profile.aliases == ("Alex Alternate",)
    with pytest.raises(FrozenInstanceError):
        setattr(profile, "person_id", "changed")
    for invalid in ("false", 0, None):
        with pytest.raises(ContractError, match="search_allowed: type"):
            Codec(Profile).decode({"person_id": "alex", "search_allowed": invalid})


@pytest.mark.parametrize("invalid", ["unlinked", "possible sibling", "unknown-relationship"])
def test_relationship_kinds_are_controlled(invalid: str) -> None:
    """
    Keep display placeholders and legacy labels out of the controlled relation type.

    Args:
        invalid (str): Unsupported machine relationship kind.

    Returns:
        None: Asserts a schema diagnostic rather than guessing a classification.
    """
    with pytest.raises(ContractError, match="kind: enum"):
        Codec(Relationship).decode({"a": "alex", "b": "bailey", "kind": invalid, "status": "unresolved"})


def test_multiple_relationships_and_partners_remain_independent() -> None:
    """
    Preserve concurrent source claims without imposing marriage, gender or parent-count rules.

    Returns:
        None: Asserts parallel claims, symmetric-route projection and unchanged direction.
    """
    relations = (
        Relationship("alex", "bailey", "former-spouse", "documented", ("S01",), date="1900-1910"),
        Relationship("alex", "bailey", "business-associate", "documented", ("S02",)),
        Relationship("alex", "casey", "spouse", "family-reported", ("S03",)),
        Relationship("bailey", "casey", "step-sibling", "unresolved", ("S04",)),
    )
    graph = topology(*relations)
    validate_topology(graph, frozenset({"S01", "S02", "S03", "S04"}))
    assert tuple(claim.relationship for claim in graph.relationships) == relations
    assert graph.neighbors()["alex"] == {"bailey", "casey"}
    assert graph.relationships[0].relationship.date == "1900-1910"


@pytest.mark.parametrize(
    ("relation", "message"),
    [
        (Relationship("alex", "missing", "sibling", "unresolved"), "Dangling relationship"),
        (Relationship("alex", "alex", "spouse", "unresolved"), "distinct people"),
        (Relationship("alex", "bailey", "sibling", "documented", ("S99",)), "Unregistered relationship"),
        (Relationship("alex", "bailey", "possible-same-person", "documented"), "identity hypothesis"),
    ],
)
def test_semantic_validation_rejects_broken_claims(relation: Relationship, message: str) -> None:
    """
    Check cross-record failures that structural JSON Schema cannot establish.

    Args:
        relation (Relationship): Structurally valid but inconsistent claim.
        message (str): Expected semantic diagnostic.

    Returns:
        None: Asserts independent structural success and semantic rejection.
    """
    graph = topology(relation)
    validate_value(CONVERTER.unstructure(graph), Topology)
    with pytest.raises(ContractError, match=message):
        validate_topology(graph, frozenset({"S01"}))


def test_biological_cycles_are_distinct_from_ordinary_family_cycles() -> None:
    """
    Reject explicit established biological cycles without forbidding step or candidate links.

    Returns:
        None: Checks cycle scope and preservation of unresolved counterevidence.
    """
    parent = Relationship("alex", "bailey", "biological-parent-child", "documented")
    reverse = Relationship("bailey", "alex", "biological-parent-child", "documented")
    with pytest.raises(ContractError, match="biological ancestry contains a cycle"):
        validate_topology(topology(parent, reverse))
    validate_topology(topology(parent, evolve(reverse, kind="step-parent-stepchild")))
    validate_topology(topology(parent, evolve(reverse, status="unresolved")))


def test_household_connectors_cannot_become_person_endpoints() -> None:
    """
    Keep layout membership from producing a marriage or a person identity.

    Returns:
        None: Checks endpoint domains and the separate household navigation projection.
    """
    graph = evolve(topology(), households=(Household("group", ("alex", "bailey"), "synthetic.json#households/0"),))
    validate_topology(graph)
    assert graph.neighbors()["alex"] == {"bailey"}
    assert graph.relationships == ()
    with pytest.raises(ContractError, match="distinct from person IDs"):
        validate_topology(evolve(graph, households=(evolve(graph.households[0], id="alex"),)))
    bad = RelationshipClaim(Relationship("group", "casey", "parent-child", "documented"), "synthetic.json#claims/0")
    with pytest.raises(ContractError, match="Dangling relationship"):
        validate_topology(evolve(graph, relationships=(bad,)))


def test_migration_retains_wording_sources_and_identity_uncertainty() -> None:
    """
    Normalize both legacy relationship encodings without converting hypotheses into facts.

    Returns:
        None: Checks original-wording retention, source ownership and migration idempotence.
    """
    original = {"nodes": {}, "edges": [["alex", "bailey", "possible same person", "unresolved", "S01 S02"]]}
    before = copy.deepcopy(original)
    migrated = migrate_relationships(original, "edges")
    cluster = Codec(ResearchCluster).decode(migrated)
    relation = cluster.edges[0]
    assert relation.kind == "possible-same-person"
    assert relation.wording == "possible same person"
    assert relation.status == "unresolved"
    assert relation.sources == ("S01", "S02")
    assert original == before
    assert migrate_relationships(migrated, "edges") == migrated
    with pytest.raises(ContractError):
        migrate_relationships({"edges": [["alex", "bailey", "unreviewed words", "unresolved", "S01"]]}, "edges")


@given(st.lists(st.from_regex(r"[a-z][a-z0-9]{0,8}", fullmatch=True), min_size=0, max_size=8, unique=True))
def test_schema_roundtrip_and_deterministic_topology_for_independent_names(ids: list[str]) -> None:
    """
    Exercise empty and generated inventories without depending on real family names.

    Args:
        ids (list[str]): Generated unique synthetic identifiers.

    Returns:
        None: Checks JSON closure, deterministic identity ordering and input preservation.
    """
    nodes = [{"id": key, "label": f"Person {key}", "branch": "example", "status": "record-named"} for key in ids]
    raw = {"couples": {}, "relationship_nodes": nodes}
    before = copy.deepcopy(raw)
    first = build_topology(Family(()), Codec(NetworkOverrides).decode(raw), ResearchCluster({}, ()))
    second = build_topology(
        Family(()), Codec(NetworkOverrides).decode({**raw, "relationship_nodes": list(reversed(nodes))}), ResearchCluster({}, ())
    )
    assert first == second
    assert raw == before
    encoded: object = json.loads(json.dumps(CONVERTER.unstructure(first)))
    Draft202012Validator(schema_for(Topology)).validate(encoded)
    assert Codec(Topology).decode(encoded) == first


@given(st.sampled_from(("spouse", "sibling", "cousin", "adoptive-parent-child", "guardian-ward", "listed-companion")))
def test_relationship_roundtrip_preserves_direction_and_source_metadata(kind: RelationshipKind) -> None:
    """
    Preserve relationship semantics across typed and JSON representations.

    Args:
        kind (RelationshipKind): Independently selected supported relation kind.

    Returns:
        None: Checks direction, source order, wording and qualification without mutation.
    """
    relation = Relationship("alex", "bailey", kind, "unresolved", ("S02", "S01"), "Original wording", "Identity remains open", "c. 1900")
    encoded: object = CONVERTER.unstructure(relation)
    assert Codec(Relationship).decode(encoded) == relation
    assert relation.a == "alex" and relation.b == "bailey"


def test_contract_cli_reads_every_person_and_requires_explicit_writes(archive: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    Exercise the nested CLI and its read-only defaults against an isolated archive.

    Args:
        archive (Path): Shared synthetic three-person archive.
        capsys (pytest.CaptureFixture[str]): Captured machine-readable output.

    Returns:
        None: Checks coverage, export shape, unsupported selection and write protection.
    """
    before = {path: path.read_bytes() for path in archive.rglob("*") if path.is_file()}
    assert research_main(["--root", str(archive), "contracts", "check"]) == 0
    assert json.loads(capsys.readouterr().out)["people"] == 3
    assert research_main(["--root", str(archive), "contracts", "export"]) == 0
    exported = Codec(ArchiveContract).decode(json.loads(capsys.readouterr().out))
    assert {record.person.id for record in exported.people} == {"parent-a", "parent-b", "child"}
    assert before == {path: path.read_bytes() for path in archive.rglob("*") if path.is_file()}
    assert research_main(["contracts", "schema", "--write"]) == 2
    assert research_main(["contracts", "migrate", "--apply"]) == 2
    with pytest.raises(SystemExit):
        research_main(["contracts"])


def test_schema_freshness_rejects_missing_or_changed_outputs(archive: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Require maintained schema output to match the authoritative class declarations.

    Args:
        archive (Path): Synthetic archive used for semantic checks.
        tmp_path (Path): Isolated package location for intentionally stale schemas.
        monkeypatch (pytest.MonkeyPatch): Restored module-path override.

    Returns:
        None: Asserts both missing inventory and altered document diagnostics.
    """
    monkeypatch.setattr(contracts, "__file__", str(tmp_path / "contracts.py"))
    assert research_main(["--root", str(archive), "contracts", "check"]) == 2
    destination = tmp_path / "schemas"
    destination.mkdir()
    for name, contents in schema_documents().items():
        (destination / name).write_text(contents)
    (destination / "person.schema.json").write_text("{}\n")
    assert research_main(["--root", str(archive), "contracts", "check"]) == 2


def test_unsupported_annotations_fail_instead_of_opening_the_schema() -> None:
    """
    Refuse unmodeled annotation forms instead of generating unconstrained fields.

    Returns:
        None: Checks unsupported mappings and independence of generated schema instances.
    """
    with pytest.raises(ContractError, match="Unsupported schema annotation"):
        schema_for(dict[int, str])
    generated = schema_for(Person)
    generated.clear()
    assert schema_for(Person)["$defs"]


@pytest.mark.parametrize("folder", ["../outside", "/tmp/outside", "C:\\outside"])
def test_person_paths_cannot_escape_the_archive(folder: str) -> None:
    """
    Prevent a malformed profile path from escaping the archive during rendering.

    Args:
        folder (str): Invalid path from one of the supported failure cases.

    Returns:
        None: Asserts the semantic path boundary without accessing a filesystem.
    """
    graph = topology()
    bad_person = evolve(graph.people[0], folder=folder)
    with pytest.raises(ContractError, match="relative to their data owner"):
        validate_topology(evolve(graph, people=(bad_person, *graph.people[1:])))


def test_person_export_checks_life_records_and_exact_lifespan_coverage(archive: Path) -> None:
    """
    Include typed life records and reject an incomplete existing lifespan register.

    Args:
        archive (Path): Synthetic three-person source archive.

    Returns:
        None: Checks event/source identity and missing-versus-empty register semantics.
    """
    spans = archive / "studies/lifetimes/lifespans.json"
    research_write_json(spans, {})
    with pytest.raises(ContractError, match="cover every person"):
        contracts.load_contract(archive)
    research_write_json(spans, {key: {"sources": []} for key in ("parent-a", "parent-b", "child")})
    research_write_json(
        archive / "timelines.json",
        {"child": [{"date": "1900", "event": "Synthetic census observation", "status": "recorded", "sources": ["S01"]}]},
    )
    result = contracts.load_contract(archive)
    child = next(record for record in result.people if record.person.id == "child")
    assert child.events[0].date == "1900"
    assert child.lifespan is not None and child.lifespan.birth_year is None
