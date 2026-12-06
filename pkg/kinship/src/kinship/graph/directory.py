"""
Project explicit ancestry into a navigable hierarchy without inventing missing parents.
"""

from __future__ import annotations

from attrs import frozen

from kinship.graph.topology import Topology

__all__ = ["AncestorEntry", "ancestor_directory"]

ANCESTRAL_KINDS = frozenset(
    {"parent-child", "biological-parent-child", "adoptive-parent-child", "grandparent-grandchild", "great-grandparent-great-grandchild"}
)


@frozen
class AncestorEntry:
    """
    Describe one visit to an ancestor, including repeated or cyclic routes.

    Attributes:
        person_id (str): Registered identity at this position.
        depth (int): Number of displayed relationship steps from the selected subject.
        relationships (tuple[str, ...]): Preserved relationship kinds and evidence statuses.
        repeated (bool): Whether this identity was already expanded elsewhere.
    """

    person_id: str
    depth: int
    relationships: tuple[str, ...]
    repeated: bool = False


def ancestor_directory(topology: Topology, subject: str) -> tuple[AncestorEntry, ...]:
    """
    Walk every recorded ancestor with stable ordering and explicit cross references.

    Args:
        topology (Topology): Validated source graph, never modified by traversal.
        subject (str): Registered starting identity.

    Returns:
        tuple[AncestorEntry, ...]: Depth-first navigation including the subject.

    Raises:
        ValueError: The starting identity is absent.
    """
    people = {person.id: person for person in topology.people}
    if subject not in people:
        raise ValueError("The directory subject must be registered")
    households = {group.id: group.members for group in topology.households}
    parents: dict[str, dict[str, set[str]]] = {person: {} for person in people}
    for link in topology.lineage:
        for parent in households.get(link.ancestor, (link.ancestor,)):
            parents[link.child].setdefault(parent, set()).add(f"ancestry layout; {link.status}")
    for claim in topology.relationships:
        relation = claim.relationship
        if relation.kind in ANCESTRAL_KINDS:
            parents[relation.b].setdefault(relation.a, set()).add(f"{relation.wording}; {relation.status}")

    entries: list[AncestorEntry] = []
    visited: set[str] = set()
    pending: list[tuple[str, int, tuple[str, ...]]] = [(subject, 0, ())]
    while pending:
        person, depth, relationships = pending.pop()
        entries.append(AncestorEntry(person, depth, relationships, person in visited))
        if person in visited:
            continue
        visited.add(person)
        ordered = sorted(parents[person], key=lambda item: (people[item].name.casefold(), item), reverse=True)
        pending.extend((parent, depth + 1, tuple(sorted(parents[person][parent]))) for parent in ordered)
    return tuple(entries)
