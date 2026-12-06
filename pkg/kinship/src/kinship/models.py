"""
Define person identities, research profiles and sourced relationship claims.

Relationship wording and evidence are independent of its controlled type. A
parent-child statement does not specify biological parentage unless its source
does. Household membership, identity hypotheses and companions never imply it.
"""

from __future__ import annotations

from typing import Literal

from attrs import field, frozen

__all__ = ["EvidenceStatus", "LifeEvent", "Lifespan", "Obituary", "Person", "PersonStatus", "Profile", "Relationship", "RelationshipKind"]

EvidenceStatus = Literal["documented", "transcription-supported", "family-reported", "unresolved"]
PersonStatus = Literal["documented", "transcription-supported", "family-reported", "unresolved", "record-named", "tree-anchor"]
RelationshipKind = Literal[
    "parent-child",
    "biological-parent-child",
    "adoptive-parent-child",
    "foster-parent-child",
    "step-parent-stepchild",
    "guardian-ward",
    "grandparent-grandchild",
    "great-grandparent-great-grandchild",
    "listed-grandchild",
    "sibling",
    "half-sibling",
    "step-sibling",
    "sibling-in-law",
    "cousin",
    "aunt-uncle-niece-nephew",
    "niece-nephew-aunt-uncle",
    "spouse",
    "former-spouse",
    "partner",
    "former-partner",
    "listed-companion",
    "co-resident",
    "household-association",
    "business-associate",
    "possible-same-person",
]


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


@frozen
class LifeEvent:
    """
    Decode one reviewed timeline record in its original wording.

    Attributes:
        date (str): Original date expression.
        event (str): Recorded event description.
        status (str): Existing evidence classification.
        sources (list[str]): Registered evidence identifiers.
        basis (str): Limitations and supporting interpretation.
        related (list[str]): Other people explicitly named by identifier.
    """

    date: str
    event: str
    status: str
    sources: list[str] = field(factory=list)
    basis: str = ""
    related: list[str] = field(factory=list)


@frozen
class Lifespan:
    """
    Decode the existing year-level lifespan register without widening precision.

    Attributes:
        sources (list[str]): Supporting source identifiers.
        birth_year (int | None): Recorded birth year, if available.
        death_year (int | None): Recorded death year, if available.
        observed_years (list[int]): Dated observations, never inferred endpoints.
        estimated_birth (bool): Whether the birth endpoint is estimated.
        estimated_death (bool): Whether the death endpoint is estimated.
        note (str): Existing qualifications.
        birth_year_range (tuple[int, int] | None): Inclusive envelope of supported birth years, with its basis in note.
        death_year_range (tuple[int, int] | None): Inclusive envelope of supported death years, with its basis in note.
    """

    sources: list[str]
    birth_year: int | None = None
    death_year: int | None = None
    observed_years: list[int] = field(factory=list)
    estimated_birth: bool = False
    estimated_death: bool = False
    note: str = ""
    birth_year_range: tuple[int, int] | None = None
    death_year_range: tuple[int, int] | None = None

    def endpoint(self, event: Literal["birth", "death"]) -> tuple[int, int] | None:
        """
        Return the retained endpoint without selecting a preferred conflicting year.

        Args:
            event (Literal["birth", "death"]): Endpoint to read.

        Returns:
            tuple[int, int] | None: Inclusive year envelope, or None for an unknown endpoint.
        """
        year = self.birth_year if event == "birth" else self.death_year
        interval = self.birth_year_range if event == "birth" else self.death_year_range
        return interval if interval is not None else ((year, year) if year is not None else None)

    def bounds(self, sources: set[str]) -> tuple[int, int] | None:
        """
        Validate a year-level record and retain its supported interval.

        Args:
            sources (set[str]): Source identifiers registered in this archive.

        Returns:
            tuple[int, int] | None: Earliest and latest observed years, or None
                when no dates are recorded. Equal endpoints remain one year.

        Raises:
            ValueError: Dates are reversed, outside the supported calendar, lack
                citations, or include observations outside recorded endpoints.
        """
        # An interval is an explicit envelope, not a second competing canonical value.
        for year, interval in ((self.birth_year, self.birth_year_range), (self.death_year, self.death_year_range)):
            if interval is not None:
                if (
                    len(interval) != 2
                    or any(type(value) is not int for value in interval)
                    or year is not None
                    or interval[0] >= interval[1]
                    or not self.note.strip()
                ):
                    raise ValueError("Lifespan ranges require increasing bounds, a basis, and no single-year endpoint")
        birth, death = self.endpoint("birth"), self.endpoint("death")
        values = self.observed_years + [year for interval in (birth, death) if interval is not None for year in interval]
        if any(type(year) is not int or not 1400 <= year <= 2100 for year in values):
            raise ValueError("Lifespan years must be integers between 1400 and 2100")
        if birth is not None and death is not None and birth[0] > death[1]:
            raise ValueError("Lifespan death precedes birth")
        if any((birth is not None and year < birth[0]) or (death is not None and year > death[1]) for year in self.observed_years):
            raise ValueError("Lifespan observation falls outside recorded endpoints")
        if not set(self.sources) <= sources or (values and not self.sources):
            raise ValueError("Dated lifespan records require registered sources")
        return (min(values), max(values)) if values else None
