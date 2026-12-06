"""
Verify complete linked navigation and partner geometry without inferring family claims.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from attrs import evolve
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.graph.directory import ancestor_directory
from kinship.graph.hierarchy import ancestor_ids
from kinship.graph.mermaid import mermaid_source, person_anchor
from kinship.graph.partnerships import aligned_partner_positions, partner_blocks
from kinship.graph.topology import Household, RelationshipClaim, Topology, load_topology
from kinship.presentation.network.partners import connect_partners
from kinship.presentation.network.projection import evidence_graph, presentation_graph
from kinship.presentation.network.routing import couple_stems

if TYPE_CHECKING:
    from kinship.domain.types import RelationshipKind


def tree(*relations: Relationship) -> Topology:
    """Return a small source-bound tree with a shared spouse and a disconnected person."""
    return Topology(
        tuple(Person(name, name.title(), "example", "", "documented") for name in ("child", "parent", "spouse", "other", "isolated")),
        (),
        (),
        tuple(RelationshipClaim(relation, f"example.json#/{index}") for index, relation in enumerate(relations)),
    )


def test_directory_keeps_grandparents_cycles_and_disconnected_people_distinct() -> None:
    topology = tree(
        Relationship("parent", "child", "parent-child", "documented"),
        Relationship("other", "parent", "grandparent-grandchild", "unresolved"),
        Relationship("child", "other", "parent-child", "unresolved"),
        Relationship("parent", "spouse", "spouse", "documented"),
    )
    original = deepcopy(topology)
    entries = ancestor_directory(topology, "child")
    assert [entry.person_id for entry in entries] == ["child", "parent", "other", "child"]
    assert entries[-1].repeated
    assert entries[2].relationships == ("grandparent-grandchild; unresolved",)
    assert topology == original
    with pytest.raises(ValueError, match="registered"):
        ancestor_directory(topology, "missing")


def test_mermaid_preserves_every_person_claim_and_safe_link() -> None:
    topology = tree(
        Relationship("parent", "child", "parent-child", "documented"),
        Relationship("parent", "child", "parent-child", "unresolved"),
    )
    topology = evolve(topology, people=(evolve(topology.people[0], name='A "quote" <tag> & end'), *topology.people[1:]))
    result = mermaid_source(topology)
    assert result == mermaid_source(topology)
    assert "A &quot;quote&quot; &lt;tag&gt; &amp; end" in result
    assert result.count('"parent-child"') == 2
    assert " -.->" in result and " -->" in result
    for person in topology.people:
        assert result.count(f'people.md#{person_anchor(person.id)}"') == 1
    with pytest.raises(ValueError, match="lowercase ASCII"):
        person_anchor('unsafe" id')


def test_partner_blocks_preserve_two_spouses_without_companion_inference() -> None:
    topology = tree(
        Relationship("parent", "spouse", "spouse", "documented"),
        Relationship("parent", "other", "former-spouse", "documented"),
        Relationship("child", "isolated", "listed-companion", "unresolved"),
    )
    blocks = partner_blocks(topology, frozenset(person.id for person in topology.people))
    assert len(blocks) == 1
    assert len(blocks[0].pairs) == 2
    assert blocks[0].sequence[2] == "parent"
    assert set(blocks[0].sequence[::2]) == {"parent", "spouse", "other"}
    assert not any(pair.household for pair in blocks[0].pairs)


def test_partner_geometry_puts_connector_between_cards_without_changing_extent() -> None:
    topology = evolve(tree(), households=(Household("group", ("parent", "spouse"), "example.json#group"),))
    included = frozenset({"parent", "spouse", "group"})
    blocks = partner_blocks(topology, included)
    positions = {"parent": (200.0, 100.0, 100.0), "spouse": (80.0, 100.0, 100.0), "group": (0.0, 100.0, 10.0)}
    before = deepcopy(positions)
    result = aligned_partner_positions(positions, blocks)
    assert positions == before
    assert result["parent"][0] < result["group"][0] < result["spouse"][0]
    assert min(x - width / 2 for x, _, width in result.values()) == -5.0
    assert max(x + width / 2 for x, _, width in result.values()) == 250.0
    assert aligned_partner_positions(result, blocks) == result
    with pytest.raises(ValueError, match="one row"):
        aligned_partner_positions({**positions, "spouse": (80.0, 200.0, 100.0)}, blocks)


def test_retained_directory_covers_the_entire_ancestor_set() -> None:
    topology = load_topology(Path(__file__).resolve().parents[1])
    entries = ancestor_directory(topology, "tree-proband")
    assert {entry.person_id for entry in entries} == ancestor_ids(topology, "tree-proband") | {"tree-proband"}
    assert len({entry.person_id for entry in entries}) == 57

    # The expanded branch remains navigable without promoting its proposed parentage.
    provisional = [entry for entry in entries if entry.person_id in {"lucius-allis-1737", "mary-wells-allis"}]
    assert {entry.person_id for entry in provisional} == {"lucius-allis-1737", "mary-wells-allis"}
    expected_labels = {
        "lucius-allis-1737": "compiled father; unresolved",
        "mary-wells-allis": "compiled mother; unresolved",
    }
    assert all(expected_labels[entry.person_id] in entry.relationships for entry in provisional)

    source = mermaid_source(topology)
    assert source.count("  click p") == len(topology.people)
    assert len(source.encode()) < 50_000


@pytest.mark.parametrize("kinds", [(), ("spouse",), ("spouse", "former-spouse")])
def test_pair_caption_belongs_to_one_junction(kinds: tuple[RelationshipKind, ...]) -> None:
    topology = evolve(
        tree(*(Relationship("parent", "spouse", kind, "documented") for kind in kinds)),
        households=(Household("group", ("parent", "spouse"), "example.json#group"),),
    )
    graph = evidence_graph(topology)
    display, accounting = presentation_graph(graph)
    blocks = partner_blocks(topology, frozenset(graph))
    connect_partners(display, accounting, blocks)
    captions = [row["relationship_label"] for _, row in display.nodes(data=True) if row.get("relationship_label")]
    assert captions == ["\n".join(kind.replace("-", " ") for kind in sorted(kinds)) or "household"]
    assert sum(bool(row.get("pair_arm")) for *_, row in display.edges(data=True)) == 2
    assert set(accounting) == {key for *_, key in graph.edges(keys=True)}


def test_lower_ancestry_uses_one_couple_stem_with_individual_ownership() -> None:
    topology = tree(
        Relationship("other", "parent", "parent-child", "documented"),
        Relationship("isolated", "spouse", "parent-child", "documented"),
        Relationship("parent", "spouse", "spouse", "documented"),
    )
    graph = evidence_graph(topology)
    display, accounting = presentation_graph(graph)
    blocks = partner_blocks(topology, frozenset(graph))
    connect_partners(display, accounting, blocks)
    connector = blocks[0].pairs[0].connector
    positions = {
        "parent": (0.0, 200.0, 80.0),
        "spouse": (160.0, 200.0, 80.0),
        "other": (0.0, 0.0, 80.0),
        "isolated": (160.0, 0.0, 80.0),
        "child": (300.0, 200.0, 80.0),
        connector: (80.0, 200.0, 70.0),
    }
    original_positions = deepcopy(positions)
    before_keys = {source for *_, edge in display.edges(data=True) for source in edge["source_keys"]}
    routed = couple_stems(display, positions, {node: 40.0 for node in positions}, blocks)
    stems = [node for node, row in display.nodes(data=True) if row["node_type"] == "drawing-stem"]
    assert len(stems) == 1
    assert routed[stems[0]][0] == positions[connector][0]
    assert routed[stems[0]][1] < positions[connector][1] - 20
    branches = [(left, right, row) for left, right, row in display.edges(data=True) if row.get("couple_stem")]
    assert {right for _, right, _ in branches} == set(stems)
    assert {row["original_endpoints"] for _, _, row in branches} == {("other", "parent"), ("isolated", "spouse")}
    assert {row["owner_caption"] for _, _, row in branches} == {"Parent", "Spouse"}
    assert before_keys == {source for *_, edge in display.edges(data=True) for source in edge["source_keys"]}
    assert positions == original_positions
    assert set(accounting) == {key for *_, key in graph.edges(keys=True)}


def test_stem_does_not_assign_a_shared_person_to_one_of_two_spouses() -> None:
    topology = tree(
        Relationship("parent", "spouse", "spouse", "documented"),
        Relationship("parent", "other", "former-spouse", "documented"),
        Relationship("isolated", "parent", "parent-child", "documented"),
    )
    graph = evidence_graph(topology)
    display, accounting = presentation_graph(graph)
    blocks = partner_blocks(topology, frozenset(graph))
    connect_partners(display, accounting, blocks)
    positions = {node: (float(index * 100), 200.0, 80.0) for index, node in enumerate(display)}
    positions["isolated"] = (0.0, 0.0, 80.0)
    assert couple_stems(display, positions, {node: 40.0 for node in positions}, blocks) == positions
    assert not any(row["node_type"] == "drawing-stem" for _, row in display.nodes(data=True))
