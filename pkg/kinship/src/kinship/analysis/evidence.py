"""
Describe research limitations without promoting citations into corroborated facts.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from attrs import frozen

from kinship.domain.people import Profile
from kinship.domain.types import PersonStatus
from kinship.graph.topology import Topology

__all__ = ["EvidenceReview", "ResearchEvidence", "assess_evidence", "research_evidence"]

STATUS_NOTES = {
    "unresolved": "Unresolved",
    "family-reported": "Family report",
    "record-named": "Named in another record",
    "tree-anchor": "Name-only anchor",
}


@frozen
class EvidenceReview:
    """
    Keep original status and distinct citations beside explicit research flags.

    Attributes:
        status (PersonStatus): Original person or relationship evidence status.
        sources (tuple[str, ...]): Sorted distinct citations, not independent confirmations.
        reasons (tuple[str, ...]): Recorded uncertainty or limited citation coverage.
    """

    status: PersonStatus
    sources: tuple[str, ...]
    reasons: tuple[str, ...]


@frozen
class ResearchEvidence:
    """
    Describe every person and source statement without changing the family graph.

    Attributes:
        people (dict[str, EvidenceReview]): Identity reviews using profile citations only.
        statements (dict[str, EvidenceReview]): Claim and lineage reviews using their own citations.
    """

    people: dict[str, EvidenceReview]
    statements: dict[str, EvidenceReview]


def assess_evidence(status: PersonStatus, sources: Iterable[str]) -> EvidenceReview:
    """
    Flag explicit uncertainty and zero or one distinct citation for further review.

    Multiple citations never establish independence or corroboration. A transcribed
    record is not automatically an unresolved identity; its original status stays
    visible even when several citations exist.

    Args:
        status (PersonStatus): Original evidence classification, preserved.
        sources (Iterable[str]): Citation IDs from the specific record being assessed.

    Returns:
        EvidenceReview: New assessment without changing source records or statuses.
    """
    citations = tuple(sorted(set(sources)))
    reasons = [STATUS_NOTES[status]] if status in STATUS_NOTES else []
    if len(citations) < 2:
        reasons.append("One cited source" if citations else "No cited source")
    return EvidenceReview(status, citations, tuple(reasons))


def research_evidence(topology: Topology, profiles: Mapping[str, Profile]) -> ResearchEvidence:
    """
    Assess all identities and claims independently, including disconnected leads.

    Household membership is drawing context, not an evidentiary claim to assess.
    A missing profile has no profile citations; neighboring relatives never lend
    their evidence to a person's identity. Uncertainty on a link is not silently
    transferred to either person's identity.

    Args:
        topology (Topology): Complete source topology, unchanged.
        profiles (Mapping[str, Profile]): Reviewed person summaries, unchanged.

    Returns:
        ResearchEvidence: Deterministically ordered reviews covering every source record.
    """
    people = {
        person.id: assess_evidence(person.status, profiles[person.id].sources if person.id in profiles else ())
        for person in sorted(topology.people, key=lambda item: item.id)
    }
    statements = {link.input: assess_evidence(link.status, link.sources) for link in topology.lineage}
    statements.update(
        (claim.input, assess_evidence(claim.relationship.status, claim.relationship.sources)) for claim in topology.relationships
    )
    return ResearchEvidence(people, dict(sorted(statements.items())))
