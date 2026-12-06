"""
Describe bounded archive search results and retained research receipts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from attrs import define, field

if TYPE_CHECKING:
    pass

__all__ = ["Hit", "Attempt"]


@define(frozen=True)
class Hit:
    """
    Preserve only an archive result's locator and bibliographic description.

    Attributes:
        url (str): Public record URL.
        title (str): Record or newspaper page title.
        date (str): Date supplied by the archive, if present.
    """

    url: str
    title: str
    date: str = ""


@define(frozen=True)
class Attempt:
    """
    Describe an actual bounded search without implying exhaustive coverage.

    Attributes:
        person_ids (list[str]): People actually covered by the search.
        provider (str): Archive or search surface used.
        queries (list[str]): Exact executed queries, not a proposed search list.
        observed_at (str): ISO timestamp or actual research date.
        outcome (Literal["results", "no-match", "partial", "denied", "error"]): Actual retrieval outcome.
        scope (str): Date, place, title, and pagination limits actually used.
        notes (str): Reviewed findings and identity qualifications.
        hits (list[Hit]): Relevant public citations, without full article text.
        pages (int): Number of successfully retrieved pages.
    """

    person_ids: list[str]
    provider: str
    queries: list[str]
    observed_at: str
    outcome: Literal["results", "no-match", "partial", "denied", "error"]
    scope: str
    notes: str
    hits: list[Hit] = field(factory=list)
    pages: int = 0
