"""
Check relaxed research display without inventing corroboration or merging identities.
"""

from __future__ import annotations

from copy import deepcopy

from attrs import asdict
from kinship.analysis.evidence import assess_evidence, research_evidence
from kinship.domain.people import Person, Profile
from kinship.domain.relationships import Relationship
from kinship.graph.topology import Household, LineageLink, RelationshipClaim, Topology
from kinship.presentation.network.chronological import chronological_projection
from kinship.presentation.network.projection import evidence_graph
from kinship.presentation.network.research import mark_research_lines, research_graph, research_register


def test_repeated_citations_are_not_independent_confirmation() -> None:
    single = assess_evidence("documented", ("S01", "S01"))
    assert single.sources == ("S01",)
    assert single.reasons == ("One cited source",)
    assert single.status == "documented"
    unresolved = assess_evidence("unresolved", ("S02", "S01"))
    assert unresolved.reasons == ("Unresolved",)
    assert unresolved.status == "unresolved"
    assert assess_evidence("transcription-supported", ("S01", "S02")).status == "transcription-supported"
    assert not assess_evidence("transcription-supported", ("S01", "S02")).reasons
    assert assess_evidence("family-reported", ()).reasons == ("Family report", "No cited source")


def test_complete_research_projection_preserves_sources_and_separate_candidates() -> None:
    topology = Topology(
        (
            Person("known", "Known person", "example", "", "documented"),
            Person("candidate", "Possible match", "example", "", "unresolved"),
            Person("isolated", "Disconnected lead", "example", "", "record-named"),
        ),
        (),
        (),
        (
            RelationshipClaim(
                Relationship("candidate", "known", "possible-same-person", "unresolved", sources=("S01", "S02")),
                "synthetic.json#identity",
            ),
        ),
    )
    profiles = {"known": Profile("known", sources=("S03", "S04")), "candidate": Profile("candidate", sources=("S01", "S02"))}
    before = deepcopy((topology, profiles))
    evidence = research_evidence(topology, profiles)
    source = evidence_graph(topology)
    source_before = deepcopy(source)
    result = research_graph(source, evidence)
    assert set(result) == {"known", "candidate", "isolated"}
    assert set(result.edges(keys=True)) == set(source.edges(keys=True))
    assert not evidence.people["known"].reasons
    assert evidence.people["candidate"].reasons == ("Unresolved",)
    assert evidence.people["isolated"].sources == ()
    assert result.nodes["candidate"]["research_flag"]
    assert "Unresolved" in result.nodes["candidate"]["label"]
    assert result["candidate"]["known"]["synthetic.json#identity"]["status"] == "unresolved"
    assert list(source.nodes(data=True)) == list(source_before.nodes(data=True))
    assert list(source.edges(keys=True, data=True)) == list(source_before.edges(keys=True, data=True))
    assert source.graph == source_before.graph
    assert (topology, profiles) == before
    assert "possible-same-person" in research_register(source, evidence)
    assert "Disconnected lead" in research_register(source, evidence)
    assert asdict(research_evidence(Topology((), (), (), ()), {})) == {"people": {}, "statements": {}}


def test_uncertain_claim_flags_its_bundled_path_without_changing_parentage() -> None:
    topology = Topology(
        tuple(Person(key, key, "example", "", "documented") for key in ("parent", "spouse", "child")),
        (Household("house", ("parent", "spouse"), "synthetic.json#house"),),
        (LineageLink("house", "child", "documented", ("S02", "S03"), "synthetic.json#lineage"),),
        (RelationshipClaim(Relationship("parent", "child", "parent-child", "unresolved", sources=("S01",)), "synthetic.json#claim"),),
    )
    profiles = {person.id: Profile(person.id, sources=("S02", "S03")) for person in topology.people}
    evidence = research_evidence(topology, profiles)
    projection = chronological_projection(topology, research_graph(evidence_graph(topology), evidence), {})
    paths = {key: tuple(row.get("source_path", ())) for key, row in projection.accounting.items()}
    mark_research_lines(projection.display, evidence, paths)
    line = next(row for _, _, row in projection.display.edges(data=True) if "synthetic.json#lineage" in row.get("source_keys", []))
    assert line["research_flag"]
    assert line["status"] == "documented"
    assert not evidence.people["child"].reasons
    assert set(projection.occurrences) == {"parent", "spouse", "child"}
    assert all(not row["research_flag"] for _, _, row in projection.display.edges(data=True) if row["kind"] == "same-person")
