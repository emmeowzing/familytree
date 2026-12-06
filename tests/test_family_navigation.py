"""
Verify complete linked navigation and partner geometry without inferring family claims.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest
from attrs import evolve
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.graph.directory import ancestor_directory
from kinship.graph.hierarchy import ancestor_ids
from kinship.graph.mermaid import mermaid_source, person_anchor
from kinship.graph.partnerships import aligned_partner_positions, partner_blocks
from kinship.graph.topology import Household, RelationshipClaim, Topology, load_topology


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
    assert len({entry.person_id for entry in entries}) == 55
    source = mermaid_source(topology)
    assert source.count("  click p") == len(topology.people)
    assert len(source.encode()) < 50_000
