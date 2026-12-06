"""
Query the public Library of Congress archive with bounded, explicit search scope.
"""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import date
from http import HTTPStatus
from typing import TYPE_CHECKING, Literal
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from kinship.domain.people import Person

if TYPE_CHECKING:
    from collections.abc import Callable

from kinship.research.models import Attempt, Hit
from kinship.storage.json import array, object_map, text

LOGGER = logging.getLogger("kinship.research")

MAX_RESPONSE_BYTES = 8_000_000

LOC_ENDPOINT = "https://www.loc.gov/collections/chronicling-america/"

__all__ = ["query_url", "fetch_json", "search_loc"]


def query_url(query: str, page: int = 1, lccn: str = "") -> str:
    """
    Build a Library of Congress request using its documented JSON parameters.

    Args:
        query (str): Exact search expression.
        page (int): One-based result page.
        lccn (str): Optional Library of Congress newspaper control number.

    Returns:
        str: Public HTTPS request URL.

    Raises:
        ValueError: Query, page or newspaper identifier is invalid.
    """
    if not query.strip() or page < 1:
        raise ValueError("A nonempty query and positive page are required")
    parameters: dict[str, str | int] = {"fo": "json", "q": query, "dl": "page", "c": 25, "sp": page, "at": "results,pagination,search"}
    if lccn:
        if not re.fullmatch(r"[a-z]{0,3}[0-9]{8,12}", lccn):
            raise ValueError("Invalid newspaper LCCN")
        parameters["fa"] = f"number_lccn:{lccn}"
    return LOC_ENDPOINT + "?" + urlencode(parameters)


def fetch_json(url: str) -> object:
    """
    Fetch a bounded public JSON response with bounded transient retries.

    Transport-level URLError exceptions propagate without a blind retry.

    Args:
        url (str): Library of Congress public endpoint URL.

    Returns:
        object: Decoded JSON response.

    Raises:
        HTTPError: Access is denied or transient retries are exhausted.
        ValueError: Response is too large or is not JSON.
    """
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "Kinship-research/1.0", "Accept": "application/json"})
            with urlopen(request, timeout=55) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("Archive response exceeds the supported size")
            return json.loads(body)
        except HTTPError as error:
            if (
                error.code
                not in {HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.BAD_GATEWAY, HTTPStatus.SERVICE_UNAVAILABLE, HTTPStatus.GATEWAY_TIMEOUT}
                or attempt == 2
            ):
                raise
            delay = 2 ** (attempt + 1)
            retry_after = error.headers.get("Retry-After", "") if error.headers else ""
            if retry_after.isdigit():
                # Stop instead of retrying earlier than a long server-requested wait.
                if int(retry_after) > 30:
                    raise
                delay = max(delay, int(retry_after))
            LOGGER.info("Archive requested a retry; waiting %d seconds", delay)
            time.sleep(delay)
    raise ValueError("Archive retries exhausted")


def search_loc(
    person: Person,
    query: str,
    observed_at: str,
    max_pages: int,
    fetch: Callable[[str], object] = fetch_json,
    *,
    lccn: str = "",
    start_date: str = "",
    end_date: str = "",
) -> Attempt:
    """
    Retrieve a bounded newspaper search, distinguishing failure from no match.

    Args:
        person (Person): Historical research subject.
        query (str): Actual expression submitted.
        observed_at (str): Caller-supplied observation time.
        max_pages (int): Positive maximum number of result pages.
        fetch (Callable[[str], object]): Injected JSON transport for replay or live use.
        lccn (str): Optional newspaper identifier sent as an archive facet.
        start_date (str): Optional inclusive ISO date filter applied to returned hits.
        end_date (str): Optional inclusive ISO date filter applied to returned hits.

    Returns:
        Attempt: Citation-only results and explicit remaining coverage.

    Raises:
        ValueError: The page bound, date interval or newspaper identifier is invalid.
    """
    if not 1 <= max_pages <= 20:
        raise ValueError("max-pages must be between 1 and 20")
    query_url(query, 1, lccn)
    lower = date.fromisoformat(start_date) if start_date else date.min
    upper = date.fromisoformat(end_date) if end_date else date.max
    if lower > upper:
        raise ValueError("start-date must not follow end-date")
    hits: list[Hit] = []
    seen: set[str] = set()
    pages = 0
    outcome: Literal["results", "no-match", "partial", "denied", "error"] = "partial"
    note = "Page limit reached; later results remain unreviewed."
    for page in range(1, max_pages + 1):
        try:
            payload = object_map(fetch(query_url(query, page, lccn)))
            # A successful HTTP response can silently ignore unsupported query parameters.
            echoed_query = text(object_map(payload["search"])["query"])
            if echoed_query.casefold().strip() != query.casefold().strip():
                raise ValueError("Archive did not acknowledge the requested name query")
            rows = array(payload["results"])
            pagination = object_map(payload["pagination"])
            next_page = pagination["next"]
            if next_page is not None and not isinstance(next_page, str):
                raise ValueError("Invalid archive pagination")
            # A schema/access failure must never be represented as an empty result set.
            for raw in rows:
                row = object_map(raw)
                url = text(row.get("url", row.get("id")))
                title = text(row["title"])
                record_date = text(row.get("date", ""))
                if lccn and f"/resource/{lccn}/" not in url:
                    raise ValueError("Archive returned a page outside the requested newspaper")
                if (start_date or end_date) and not lower <= date.fromisoformat(record_date) <= upper:
                    continue
                if url not in seen:
                    seen.add(url)
                    hits.append(Hit(url, title, record_date))
            pages += 1
            if not next_page:
                outcome = "results" if hits else "no-match"
                note = "Search result pages retrieved; names and OCR hits require identity and page-image review."
                break
        except HTTPError as error:
            outcome = "partial" if pages else ("denied" if error.code in {HTTPStatus.FORBIDDEN, HTTPStatus.UNAUTHORIZED} else "error")
            note = f"HTTP {error.code}; no conclusion about missing records."
            break
        except (URLError, TimeoutError, OSError, ValueError, KeyError) as error:
            outcome = "partial" if pages else "error"
            detail = str(error) if isinstance(error, ValueError) else type(error).__name__
            note = f"{detail}; no conclusion about missing records."
            break
    return Attempt(
        [person.id],
        "loc",
        [query],
        observed_at,
        outcome,
        f"Chronicling America full-text pages; query {query!r}; LCCN {lccn or 'any'}; at most {max_pages} result pages of 25. "
        f"Local inclusive date filter: {start_date or 'earliest'} through {end_date or 'latest'}.",
        note,
        hits,
        pages,
    )
