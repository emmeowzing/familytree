"""
Project sourced relationship statements without imposing a pedigree layout.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from attrs import frozen

__all__ = ["Relationship", "RelationshipRow", "relationship_rows"]


@frozen
class Relationship:
    """
    Retain a directed statement and its evidence independently of graph geometry.

    Attributes:
        a (str): Subject identity named by the source statement.
        b (str): Object identity named by the source statement.
        kind (str): Recorded relationship wording, without generational inference.
        status (str): Evidence qualification.
        sources (tuple[str, ...]): Registered source identifiers.
    """

    a: str
    b: str
    kind: str
    status: str
    sources: tuple[str, ...] = ()


@frozen
class RelationshipRow:
    """
    Describe one readable relationship row or an explicitly unlinked identity.

    Attributes:
        relation (Relationship): Original statement; an unlinked row has an empty object.
        left (str): Subject display name.
        right (str): Object display name or an explicit missing-relationship label.
    """

    relation: Relationship
    left: str
    right: str


def relationship_rows(
    names: Mapping[str, str], relationships: Sequence[Relationship], selected: frozenset[str]
) -> tuple[RelationshipRow, ...]:
    """
    Retain every selected identity and each touching source statement exactly once.

    Args:
        names (Mapping[str, str]): Complete identity-to-name inventory.
        relationships (Sequence[Relationship]): Source statements in subject/object order.
        selected (frozenset[str]): Identities whose relationships belong in the view.

    Returns:
        tuple[RelationshipRow, ...]: Deterministically sorted rows, including unlinked people.

    Raises:
        ValueError: A selected identity or relationship endpoint is absent from the inventory.
    """
    missing = selected - names.keys()
    if missing:
        raise ValueError(f"Unknown selected identities: {sorted(missing)}")

    rows: list[RelationshipRow] = []
    covered: set[str] = set()
    for relation in relationships:
        # Validate all supplied statements before selecting the presentation scope.
        if relation.a not in names or relation.b not in names:
            raise ValueError(f"Unknown relationship endpoint: {relation.a}, {relation.b}")
        if relation.a not in selected and relation.b not in selected:
            continue
        rows.append(RelationshipRow(relation, names[relation.a], names[relation.b]))
        covered.update((relation.a, relation.b))

    # Missing links remain visible instead of disappearing during edge selection.
    for person_id in selected - covered:
        relation = Relationship(person_id, "", "unlinked", "unresolved")
        rows.append(RelationshipRow(relation, names[person_id], "No recorded relationship"))

    return tuple(
        sorted(
            rows,
            key=lambda row: (
                row.left.casefold(),
                row.right.casefold(),
                row.relation.kind,
                row.relation.a,
                row.relation.b,
                row.relation.status,
                row.relation.sources,
            ),
        )
    )
