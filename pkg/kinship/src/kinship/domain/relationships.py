"""
Retain directed relationship claims independently of confidence and source wording.
"""

from __future__ import annotations

from attrs import field, frozen

from kinship.domain.types import EvidenceStatus, RelationshipKind

__all__ = ["Relationship"]


@frozen
class Relationship:
    """
    Retain one directed, qualified claim between two independent person IDs.

    Attributes:
        a (str): Subject identity; the first role in an asymmetric kind.
        b (str): Object identity; the second role in an asymmetric kind.
        kind (RelationshipKind): Controlled meaning, separate from evidence confidence.
        status (EvidenceStatus): Evidence qualification for this claim only.
        sources (tuple[str, ...]): Registered source identifiers; legacy gaps stay empty.
        label (str): Original relationship wording, when different from the kind.
        basis (str): Interpretation, unresolved identity, or competing-claim qualification.
        date (str): Source's date expression, without inferred endpoints or precision.
    """

    a: str = field(metadata={"minLength": 1})
    b: str = field(metadata={"minLength": 1})
    kind: RelationshipKind
    status: EvidenceStatus
    sources: tuple[str, ...] = ()
    label: str = ""
    basis: str = ""
    date: str = ""

    @property
    def wording(self) -> str:
        """
        Select the preserved source label before the controlled relationship name.

        Returns:
            str: Display wording without changing classification or evidence.
        """
        return self.label or self.kind
