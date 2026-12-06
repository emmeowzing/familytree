"""
Protect uncertain and descendant relationships from ancestor-layout assumptions.
"""

from __future__ import annotations

import pytest
from kinship.graph.relationships import Relationship, relationship_rows


def test_preserves_relationship_types_direction_and_evidence() -> None:
    """
    Keep skipped generations and step relationships without inventing parents.

    Returns:
        None: Asserts every source statement survives unchanged and inputs remain intact.
    """
    names = {"older": "Alex Example", "younger": "Bailey Example", "step": "Casey Example"}
    statements = (
        Relationship("older", "younger", "grandparent-grandchild", "documented", ("S01",)),
        Relationship("older", "step", "step-parent-stepchild", "documented", ("S02",)),
        Relationship("younger", "step", "listed-companion", "unresolved", ("S03",)),
    )
    before = names.copy()
    rows = relationship_rows(names, statements, frozenset({"younger", "step"}))
    assert {row.relation for row in rows} == set(statements)
    assert all(row.relation is not None and row.relation.kind != "parent-child" for row in rows)
    assert names == before
    assert rows == relationship_rows(names, tuple(reversed(statements)), frozenset({"step", "younger"}))


def test_retains_unlinked_people_and_empty_scope() -> None:
    """
    Retain a named person without a link and return no rows for an empty selection.

    Returns:
        None: Asserts explicit missing-link output and empty-domain behavior.
    """
    rows = relationship_rows({"alone": "Alex Example"}, (), frozenset({"alone"}))
    assert len(rows) == 1
    assert rows[0].relation is None
    assert rows[0].person_id == "alone"
    assert rows[0].right == "No recorded relationship"
    assert relationship_rows({"alone": "Alex Example"}, (), frozenset()) == ()


def test_rejects_dangling_identity_even_outside_selection() -> None:
    """
    Fail on broken source references rather than hiding them during selection.

    Returns:
        None: Asserts diagnostics for missing selections and source endpoints.
    """
    with pytest.raises(ValueError, match="Unknown selected"):
        relationship_rows({}, (), frozenset({"missing"}))
    with pytest.raises(ValueError, match="Unknown relationship endpoint"):
        relationship_rows({"known": "Alex Example"}, (Relationship("known", "missing", "sibling", "unresolved"),), frozenset())
