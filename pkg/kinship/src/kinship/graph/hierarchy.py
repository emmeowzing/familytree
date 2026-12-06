"""
Assign display levels from explicit relationship types without adding family claims.

A level is a layout constraint, not a birth-date estimate. Household membership
and companions may align boxes but never supply parentage. Contradictory layout
constraints remain reported source-bound edges instead of disappearing.
"""

from __future__ import annotations

from collections import deque

from attrs import frozen

from kinship.graph.topology import Topology

__all__ = ["Hierarchy", "ancestor_ids", "hierarchy_levels"]

DELTAS = {
    "parent-child": 1,
    "biological-parent-child": 1,
    "adoptive-parent-child": 1,
    "foster-parent-child": 1,
    "step-parent-stepchild": 1,
    "guardian-ward": 1,
    "grandparent-grandchild": 2,
    "listed-grandchild": 2,
    "great-grandparent-great-grandchild": 3,
    "aunt-uncle-niece-nephew": 1,
    "niece-nephew-aunt-uncle": -1,
    "spouse": 0,
    "former-spouse": 0,
    "partner": 0,
    "former-partner": 0,
    "sibling": 0,
    "half-sibling": 0,
    "step-sibling": 0,
    "sibling-in-law": 0,
    "cousin": 0,
    "listed-companion": 0,
    "possible-same-person": 0,
    "co-resident": 0,
}


@frozen
class Hierarchy:
    """
    Retain a deterministic display level and any incompatible source constraints.

    Attributes:
        levels (dict[str, int]): Node ID to relative layout level, including household connectors.
        unplaced (tuple[str, ...]): Identities with no typed level route to the selected anchor.
        conflicts (tuple[str, ...]): Source selectors whose level constraints disagree.
    """

    levels: dict[str, int]
    unplaced: tuple[str, ...]
    conflicts: tuple[str, ...]


def ancestor_ids(topology: Topology, subject: str) -> frozenset[str]:
    """
    Follow recorded ancestry toward earlier people without following spouses or cousins.

    Args:
        topology (Topology): Complete immutable source topology.
        subject (str): Registered person whose earlier family is requested.

    Returns:
        frozenset[str]: Earlier identities, including explicitly unresolved parent claims.

    Raises:
        ValueError: The selected subject is not registered.
    """
    people = {person.id for person in topology.people}
    if subject not in people:
        raise ValueError("The ancestry subject must be registered")
    households = {group.id: group.members for group in topology.households}
    parents: dict[str, set[str]] = {person: set() for person in people}
    for link in topology.lineage:
        parents[link.child].update(households.get(link.ancestor, (link.ancestor,)))
    for claim in topology.relationships:
        relation = claim.relationship
        if relation.kind in {
            "parent-child",
            "biological-parent-child",
            "adoptive-parent-child",
            "grandparent-grandchild",
            "great-grandparent-great-grandchild",
        }:
            parents[relation.b].add(relation.a)
    found: set[str] = set()
    pending = list(parents[subject])
    while pending:
        person = pending.pop()
        if person == subject or person in found:
            continue
        found.add(person)
        pending.extend(parents[person] - found)
    return frozenset(found)


def hierarchy_levels(topology: Topology, anchor: str) -> Hierarchy:
    """
    Traverse source-bound level differences while preserving the complete topology.

    Args:
        topology (Topology): Complete immutable people and relationship sources.
        anchor (str): Registered identity displayed at relative level zero.

    Returns:
        Hierarchy: Fresh mapping, disconnected identities and any conflicting constraints.

    Raises:
        ValueError: The selected anchor is not a registered person.
    """
    people = {person.id for person in topology.people}
    if anchor not in people:
        raise ValueError("The hierarchy anchor must be a registered person")
    adjacent: dict[str, list[tuple[str, int, str]]] = {node: [] for node in people | {group.id for group in topology.households}}
    constraints: list[tuple[str, str, int, str]] = []
    for group in topology.households:
        constraints.extend((group.id, member, 0, group.input) for member in group.members)
    constraints.extend((link.ancestor, link.child, 1, link.input) for link in topology.lineage)
    constraints.extend(
        (claim.relationship.a, claim.relationship.b, DELTAS[claim.relationship.kind], claim.input)
        for claim in topology.relationships
        if claim.relationship.kind in DELTAS
    )
    for left, right, delta, source in sorted(constraints):
        adjacent[left].append((right, delta, source))
        adjacent[right].append((left, -delta, source))

    # Each disconnected component retains local structure without claiming a
    # generation relationship to the anchor. Those nodes are reported explicitly.
    levels: dict[str, int] = {}
    connected: set[str] = set()
    conflicts: set[str] = set()
    for start in [anchor, *sorted(adjacent)]:
        if start in levels:
            continue
        levels[start] = 0
        pending = deque([start])
        while pending:
            current = pending.popleft()
            if start == anchor:
                connected.add(current)
            for neighbor, delta, source in adjacent[current]:
                proposed = levels[current] + delta
                if neighbor not in levels:
                    levels[neighbor] = proposed
                    pending.append(neighbor)
                elif levels[neighbor] != proposed:
                    conflicts.add(source)
    return Hierarchy(levels, tuple(sorted(people - connected)), tuple(sorted(conflicts)))
