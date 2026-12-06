"""
Summarize sourced civilian work separately from service and civic contributions.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Literal

from attrs import frozen

from kinship.domain.people import Profile
from kinship.exceptions import ContractError
from kinship.research.inventory import source_urls
from kinship.storage.schema import Codec

__all__ = ["WorkRecord", "WorkSummary", "load_work", "summarize_work", "validate_work"]

WORK_PATH = Path("research/work.json")


@frozen
class WorkRecord:
    """
    Preserve one reviewed observation without converting an employer into a role.

    Attributes:
        id (str): Stable observation key for explicit updates.
        person_id (str): Independent historical person in the archive.
        kind (Literal["civilian", "military", "civic"]): Work, service or contribution.
        category (str): Reviewed grouping, including an explicit unknown-role group.
        role (str): Source-supported role or qualification.
        date (str): Source date or stated period; Undated when unavailable.
        organization (str): Named employer or unit; empty when unknown.
        sources (tuple[str, ...]): Registered evidence supporting this observation.
        status (Literal["supported", "candidate", "family-reported"]): Claim assessment.
        note (str): Identity, source quality, unpaid status and missing details.
    """

    id: str
    person_id: str
    kind: Literal["civilian", "military", "civic"]
    category: str
    role: str
    date: str
    organization: str
    sources: tuple[str, ...]
    status: Literal["supported", "candidate", "family-reported"]
    note: str


@frozen
class WorkSummary:
    """
    Keep the pie denominator distinct from people and research coverage.

    Attributes:
        categories (tuple[tuple[str, int], ...]): Sorted unique person-category counts.
        civilian_people (tuple[str, ...]): People with supported civilian work.
        military_people (tuple[str, ...]): People with affirmative service evidence.
        unrecorded_people (tuple[str, ...]): Historical people without supported work.
        restricted_people (tuple[str, ...]): Identities outside historical research scope.
    """

    categories: tuple[tuple[str, int], ...]
    civilian_people: tuple[str, ...]
    military_people: tuple[str, ...]
    unrecorded_people: tuple[str, ...]
    restricted_people: tuple[str, ...]


def validate_work(records: tuple[WorkRecord, ...], root: Path) -> None:
    """
    Check citations and historical scope before admitting an occupational claim.

    Args:
        records (tuple[WorkRecord, ...]): Candidate observations, never mutated.
        root (Path): Resolved archive holding people, scope and source records.

    Returns:
        None: Completes for supported identities and nonempty evidence contracts.

    Raises:
        ContractError: A key, citation, required value or scope binding is invalid.
    """
    allowed = {p.person_id for p in Codec(tuple[Profile, ...]).read(root / "research/people.json") if p.search_allowed}
    citations = source_urls(root)
    if len({row.id for row in records}) != len(records):
        raise ContractError("Work observation IDs must be unique")
    for row in records:
        if (
            not all(value.strip() for value in (row.id, row.category, row.role, row.date, row.note))
            or row.person_id not in allowed
            or not row.sources
            or not set(row.sources) <= citations.keys()
        ):
            raise ContractError(f"Invalid work evidence, identity or scope: {row.id}")


def load_work(root: Path) -> tuple[WorkRecord, ...]:
    """
    Read the work register and validate its source and person bindings.

    Args:
        root (Path): Resolved archive directory.

    Returns:
        tuple[WorkRecord, ...]: Validated observations without refreshing any source.
    """
    records = Codec(tuple[WorkRecord, ...]).read(root / WORK_PATH)
    validate_work(records, root)
    return records


def summarize_work(records: tuple[WorkRecord, ...], profiles: tuple[Profile, ...]) -> WorkSummary:
    """
    Count each supported person-category pair once across repeated observations.

    Args:
        records (tuple[WorkRecord, ...]): Validated work records.
        profiles (tuple[Profile, ...]): Full identity inventory with research scope.

    Returns:
        WorkSummary: Deterministic counts and explicit unrecorded/restricted coverage.

    Raises:
        ContractError: An observation has no eligible profile or profile IDs repeat.
    """
    allowed = {profile.person_id for profile in profiles if profile.search_allowed}
    restricted = {profile.person_id for profile in profiles if not profile.search_allowed}
    if len(allowed | restricted) != len(profiles) or any(record.person_id not in allowed for record in records):
        raise ContractError("Work summary needs unique profiles and historical subjects")
    pairs = {(row.person_id, row.category) for row in records if row.kind == "civilian" and row.status == "supported"}
    counts = Counter(category for _, category in pairs)
    civilian = {person for person, _ in pairs}
    military = {row.person_id for row in records if row.kind == "military" and row.status == "supported"}
    return WorkSummary(
        tuple(sorted(counts.items(), key=lambda item: (-item[1], item[0]))),
        tuple(sorted(civilian)),
        tuple(sorted(military)),
        tuple(sorted(allowed - civilian)),
        tuple(sorted(restricted)),
    )
