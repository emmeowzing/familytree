"""
Verify household chronology, explicit repeated identities and retained unknown dates.
"""

from __future__ import annotations

from copy import deepcopy

import pytest
from attrs import evolve
from hypothesis import given
from hypothesis import strategies as st
from kinship.domain.events import Lifespan
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.graph.chronology import chronological_rows
from kinship.graph.partnerships import PartnerBlock, PartnerPair
from kinship.graph.topology import RelationshipClaim, Topology
from kinship.presentation.network.chronological import birth_anchor, chronological_projection
from kinship.presentation.network.projection import evidence_graph


def test_unknown_ancestor_uses_placement_without_receiving_a_date() -> None:
    anchors: dict[str, float | None] = {"parent": None, "child": 1900.0, "isolated": None}
    before = deepcopy(anchors)
    result = chronological_rows(anchors, [("parent", "child")], (), dict.fromkeys(anchors, 10.0))
    assert anchors == before
    assert result.bands == {"child": 1900, "isolated": None, "parent": 1900}
    assert result.rows["parent"] < result.rows["child"] < result.rows["isolated"]
    assert result.undated == ("isolated", "parent")
    assert not result.conflicts


def test_chronology_retains_contradictory_edges_and_dates() -> None:
    anchors = {"parent": 1950.0, "child": 1800.0}
    result = chronological_rows(anchors, [("parent", "child")], (), dict.fromkeys(anchors, 10.0))
    assert result.rows["child"] < result.rows["parent"]
    assert result.bands == {"child": 1800, "parent": 1950}
    assert len(result.conflicts) == 1
    assert result.conflicts[0].parent == "parent"
    assert result.conflicts[0].child == "child"


def test_unresolved_cycle_is_an_explicit_layout_conflict() -> None:
    anchors: dict[str, float | None] = {"a": None, "b": None, "c": None}
    edges = [("a", "b"), ("b", "c"), ("c", "a")]
    result = chronological_rows(anchors, edges, (), dict.fromkeys(anchors, 10.0))
    assert set(result.rows) == set(anchors)
    assert len(result.conflicts) == 1
    assert "cycle" in result.conflicts[0].reason
    assert all(value is None for value in result.bands.values())
    assert result == chronological_rows(dict(reversed(list(anchors.items()))), list(reversed(edges)), (), dict.fromkeys(anchors, 10.0))


@given(st.lists(st.integers(min_value=1500, max_value=2090), min_size=0, max_size=25), st.integers(min_value=0, max_value=4))
def test_chronology_preserves_complete_order_and_input(years: list[int], lenience: int) -> None:
    anchors = {f"p{index:02d}": float(year) for index, year in enumerate(sorted(years))}
    nodes = list(anchors)
    edges = list(zip(nodes, nodes[1:]))
    weights = dict.fromkeys(anchors, 10.0)
    original = deepcopy((anchors, edges, weights))
    result = chronological_rows(anchors, edges, (), weights, lenience)
    assert set(result.rows) == set(anchors)
    assert not result.conflicts
    assert all(result.rows[left] < result.rows[right] for left, right in edges)
    assert (anchors, edges, weights) == original
    assert result == chronological_rows(dict(reversed(list(anchors.items()))), list(reversed(edges)), (), weights, lenience)


def test_household_occurrences_share_one_stage() -> None:
    pair = PartnerPair("left", "right", "junction", False)
    block = PartnerBlock(("left", "junction", "right"), (pair,))
    anchors = {"left": 1900.0, "junction": 1900.0, "right": 1900.0, "child": 1902.0}
    result = chronological_rows(anchors, [("junction", "child")], (block,), dict.fromkeys(anchors, 10.0))
    assert result.rows["left"] == result.rows["right"] == result.rows["junction"]
    assert result.rows["junction"] < result.rows["child"]
    with pytest.raises(ValueError, match="shared anchor"):
        chronological_rows({**anchors, "right": 1920.0}, [], (block,), dict.fromkeys(anchors, 10.0))


@pytest.mark.parametrize("band_years", [0, 51, True])
def test_calendar_band_controls_reject_invalid_values(band_years: int) -> None:
    with pytest.raises(ValueError, match="1-50"):
        chronological_rows({}, [], (), {}, band_years=band_years)


def test_birth_range_keeps_qualifications_and_never_uses_death_as_birth() -> None:
    span = Lifespan(["S01"], birth_year_range=(1801, 1805), death_year=1880, note="Two source estimates")
    anchor = birth_anchor("person", span)
    assert anchor.year == 1801
    assert anchor.label == "Born 1801-1805"
    assert anchor.input.endswith("/birth_year_range")
    assert birth_anchor("person", evolve(span, birth_year_range=None)).year is None
    assert birth_anchor("person", None).year is None


def test_three_partners_receive_separate_occurrences_and_the_correct_child_branch() -> None:
    names = ("parent", "first", "second", "third", "child", "unallocated")
    relations = (
        Relationship("parent", "first", "former-spouse", "documented", date="1880"),
        Relationship("parent", "second", "former-spouse", "documented", date="1900"),
        Relationship("parent", "third", "spouse", "documented", date="1925"),
        Relationship("parent", "child", "parent-child", "documented"),
        Relationship("second", "child", "parent-child", "documented"),
        Relationship("parent", "unallocated", "parent-child", "documented"),
    )
    topology = Topology(
        tuple(Person(name, name.title(), "example", "", "documented") for name in names),
        (),
        (),
        tuple(RelationshipClaim(relation, f"synthetic.json#/{index}") for index, relation in enumerate(relations)),
    )
    graph = evidence_graph(topology)
    spans = {"parent": Lifespan(["S01"], birth_year=1860), "child": Lifespan(["S01"], birth_year=1902)}
    before = deepcopy((topology, list(graph.nodes(data=True)), list(graph.edges(keys=True, data=True)), spans))
    result = chronological_projection(topology, graph, spans)
    assert len(result.occurrences["parent"]) == 4
    assert len(result.partners) == 3
    assert {row["person_id"] for _, row in result.display.nodes(data=True) if row["node_type"] == "person"} == set(names)
    assert set(result.accounting) == {key for *_, key in graph.edges(keys=True)}
    pair = next(pair for block in result.partners for pair in block.pairs if result.display.nodes[pair.right]["person_id"] == "second")
    assert result.display.has_edge(pair.connector, "child")
    assert result.display.has_edge("parent", "unallocated")
    assert not any(result.display.has_edge(block.pairs[0].connector, "unallocated") for block in result.partners)
    for person, copies in result.occurrences.items():
        for copy in copies[1:]:
            assert result.display.nodes[copy]["occurrence_of"] == person
            assert "Same person P" in result.display.nodes[copy]["label"]
    assert (topology, list(graph.nodes(data=True)), list(graph.edges(keys=True, data=True)), spans) == before
    other = chronological_projection(topology, graph, spans)
    assert result.anchors == other.anchors
    assert result.occurrences == other.occurrences
