"""
Verify complete study coverage and evidence-preserving hierarchy and geography.
"""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
from attrs import evolve
from kinship.analysis.geography import Geography, LocationObservation, Place, birthplace_coverage, load_geography, validate_geography
from kinship.domain.people import Person, Profile
from kinship.domain.relationships import Relationship
from kinship.exceptions import ContractError
from kinship.graph.hierarchy import ancestor_ids, hierarchy_levels
from kinship.graph.households import household_panels
from kinship.graph.topology import Household, RelationshipClaim, Topology, load_topology


def synthetic(*relationships: Relationship) -> Topology:
    """Supply independent people including an unlinked historical identity."""
    people = tuple(
        Person(key, key.title(), "branch", "", "record-named") for key in ("child", "parent", "grandparent", "spouse", "unlinked")
    )
    claims = tuple(RelationshipClaim(relation, f"synthetic.json#{index}") for index, relation in enumerate(relationships))
    return Topology(people, (), (), claims)


def test_hierarchy_is_topological_and_does_not_expand_spouse_ancestry() -> None:
    tree = synthetic(
        Relationship("parent", "child", "parent-child", "documented"),
        Relationship("grandparent", "parent", "parent-child", "documented"),
        Relationship("parent", "spouse", "former-spouse", "documented"),
    )
    before = copy.deepcopy(tree)
    hierarchy = hierarchy_levels(tree, "child")
    assert hierarchy.levels["child"] == 0
    assert hierarchy.levels["parent"] == hierarchy.levels["spouse"] == -1
    assert hierarchy.levels["grandparent"] == -2
    assert hierarchy.unplaced == ("unlinked",)
    assert not hierarchy.conflicts
    assert ancestor_ids(tree, "child") == {"parent", "grandparent"}
    assert tree == before


def test_generation_conflicts_are_reported_without_dropping_people() -> None:
    tree = synthetic(
        Relationship("parent", "child", "parent-child", "documented"),
        Relationship("parent", "child", "grandparent-grandchild", "unresolved"),
    )
    result = hierarchy_levels(tree, "child")
    assert result.conflicts
    assert set(result.levels) == {person.id for person in tree.people}
    with pytest.raises(ValueError, match="registered"):
        ancestor_ids(tree, "missing")


def test_household_panels_preserve_individual_parent_ownership_and_repeat_claims() -> None:
    tree = synthetic(
        Relationship("parent", "child", "parent-child", "documented"),
        Relationship("parent", "child", "adoptive-parent-child", "documented"),
    )
    tree = evolve(tree, households=(Household("household", ("parent", "spouse"), "synthetic.json#household"),))
    panels = household_panels(tree)
    owner = next(panel for panel in panels if panel.id == "parent")
    assert owner.members == ("parent",)
    assert len(owner.children) == 2
    household = next(panel for panel in panels if panel.id == "household")
    assert not household.children
    assert {person for panel in panels for person in panel.members} | {child.person_id for panel in panels for child in panel.children} == {
        person.id for person in tree.people
    }


def geographic() -> Geography:
    """Supply a sourced birth observation with a country-level representative point."""
    place = Place("country", "Example country", "Example", "country", 10.0, 20.0, "https://example.org/gazetteer", "row 1")
    record = LocationObservation(
        "birth",
        "child",
        "country",
        "1900",
        "presence",
        "birth",
        "matched",
        "original",
        ("S01",),
        "synthetic.json#birth",
        "Recorded country only",
    )
    return Geography((place,), (record,), ())


def test_geography_distinguishes_document_origin_and_restricted_subjects() -> None:
    data = geographic()
    profiles = {"child": Profile("child")}
    validate_geography(data, profiles, frozenset({"S01"}))
    false_presence = evolve(data, observations=(evolve(data.observations[0], kind="publication"),))
    with pytest.raises(ContractError, match="Document origin"):
        validate_geography(false_presence, profiles, frozenset({"S01"}))
    with pytest.raises(ContractError, match="approved historical"):
        validate_geography(data, {"child": Profile("child", search_allowed=False)}, frozenset({"S01"}))
    with pytest.raises(ContractError, match="registered sources"):
        validate_geography(data, profiles, frozenset())


def test_birthplace_counts_distinguish_repeat_births_residence_and_unknown_people() -> None:
    tree = synthetic()
    data = geographic()
    data = evolve(
        data,
        observations=(
            *data.observations,
            evolve(data.observations[0], id="repeat"),
            evolve(data.observations[0], id="residence", person_id="parent", kind="residence"),
        ),
    )
    profiles = {person.id: Profile(person.id, search_allowed=person.id != "spouse") for person in tree.people}
    result = birthplace_coverage(tree, data, profiles)
    assert result["child"] == ("Example", "matched")
    assert result["parent"] == ("", "unknown")
    assert result["spouse"] == ("", "restricted")
    assert len(result) == len(tree.people)


def test_candidate_and_conflicting_birthplaces_are_not_confirmed() -> None:
    tree = synthetic()
    profiles = {person.id: Profile(person.id) for person in tree.people}
    data = geographic()
    candidate = evolve(data, observations=(evolve(data.observations[0], identity="candidate"),))
    assert birthplace_coverage(tree, candidate, profiles)["child"][1] == "candidate"
    second = evolve(data.places[0], id="other", country="Other")
    conflict = evolve(
        data, places=(*data.places, second), observations=(*data.observations, evolve(data.observations[0], id="other", place_id="other"))
    )
    assert birthplace_coverage(tree, conflict, profiles)["child"] == ("", "conflicting")


def test_retained_geography_and_ancestor_views_respect_current_scope() -> None:
    root = Path(__file__).resolve().parents[1]
    topology = load_topology(root)
    data = load_geography(root)
    active = {person.id for person in topology.people}
    assert "james-wooldridge-sr" in active
    assert not active & {"darlene-cooper", "donna-dilcher", "james-wooldridge-stepchild", "ed-cooper", "mike-dilcher"}
    assert all(record.person_id in active for record in data.observations)
    assert "james-wooldridge-sr" not in ancestor_ids(topology, "tree-proband")
    assert not hierarchy_levels(topology, "tree-proband").conflicts


def test_household_hierarchy_retains_continuations_without_joint_parentage() -> None:
    """Link generations by exact identities without inheriting a partner's claims."""
    from kinship.graph.households import household_continuations

    tree = synthetic(
        Relationship("grandparent", "parent", "parent-child", "documented"),
        Relationship("parent", "child", "adoptive-parent-child", "unresolved"),
    )
    tree = evolve(tree, households=(Household("couple", ("parent", "spouse"), "synthetic.json#couple"),))
    before = copy.deepcopy(tree)
    panels = household_panels(tree)
    links = household_continuations(panels)
    assert {(link.ancestor_panel, link.descendant_panel, link.child.person_id) for link in links} == {
        ("grandparent", "parent", "parent"),
        ("grandparent", "couple", "parent"),
    }
    assert next(panel for panel in panels if panel.id == "couple").children == ()
    assert next(panel for panel in panels if panel.id == "parent").children[0].wording == "adoptive-parent-child"
    assert tree == before
    assert household_continuations(panels) == links
    assert any(panel.id == "unlinked" for panel in panels)
