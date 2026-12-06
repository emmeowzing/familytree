"""
Represent independent identities, reviewed research scope and obituary citations.
"""

from __future__ import annotations

from typing import Literal

from attrs import field, frozen

from kinship.domain.types import PersonStatus

__all__ = ["Person", "Obituary", "Profile"]


@frozen
class Person:
    """
    Identify one person independently of a shared household directory.

    Attributes:
        id (str): Stable identifier shared with timelines and graphs.
        name (str): Reviewed display name, including explicit identity qualifications.
        branch (str): Owning family branch; an organizational label, not a relationship.
        folder (str): Relative profile directory, or empty for a graph-only lead.
        status (PersonStatus): Identity evidence classification, independent of each link.
    """

    id: str = field(metadata={"minLength": 1})
    name: str = field(metadata={"minLength": 1})
    branch: str = field(metadata={"minLength": 1})
    folder: str
    status: PersonStatus


@frozen
class Obituary:
    """
    Retain a citation and the evidence linking its subject to this tree.

    Attributes:
        url (str): Public source URL; no article text is stored.
        source_id (str): Identifier in the source register, if registered.
        title (str): Source title.
        match (str): Why this is the same person, or why identity is unresolved.
        status (Literal["matched", "candidate"]): Subject identity assessment.
    """

    url: str
    source_id: str
    title: str
    match: str
    status: Literal["matched", "candidate"] = "matched"


@frozen
class Profile:
    """
    Keep research decisions separate from accepted genealogical events.

    Attributes:
        person_id (str): Stable tree person ID.
        aliases (tuple[str, ...]): Reviewed name variants used as search terms.
        places (tuple[str, ...]): Historical search locations, without current addresses.
        search_allowed (bool): Whether public historical searches are appropriate.
        reason (str): Identity, privacy, or research scope qualification.
        summary (str): Short sourced account of life and work or known gaps.
        sources (tuple[str, ...]): Source IDs supporting the summary.
        obituary_status (Literal["matched", "candidate", "not-located", "not-searched", "restricted"]): Search disposition.
        obituaries (tuple[Obituary, ...]): Subject-specific obituary citations.
        next_steps (tuple[str, ...]): Concrete record requests or searches still needed.
        breadcrumb (str): Last supported record and the unresolved link beyond it.
    """

    person_id: str = field(metadata={"minLength": 1})
    aliases: tuple[str, ...] = ()
    places: tuple[str, ...] = ()
    search_allowed: bool = True
    reason: str = ""
    summary: str = "Life beyond the cited household records remains to be researched."
    sources: tuple[str, ...] = ()
    obituary_status: Literal["matched", "candidate", "not-located", "not-searched", "restricted"] = "not-searched"
    obituaries: tuple[Obituary, ...] = ()
    next_steps: tuple[str, ...] = ()
    breadcrumb: str = ""
