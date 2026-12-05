"""
Inventory relatives, search free archives, and retain reviewed research evidence.

Search results are leads, never automatic life events. Network searches append
bounded receipts; read-only inventory and planning commands never contact archives.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sys
import tempfile
import time
from collections import deque
from datetime import UTC, date, datetime
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Literal, get_args, get_origin
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from attrs import define, field
from cattrs import Converter
from cattrs.errors import BaseValidationError

from kinship.archive_scan import extract_pages, matching_pages
from kinship.paths import bundled_root, data_root

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

LOGGER = logging.getLogger("kinship.research")
CONVERTER = Converter(forbid_extra_keys=True)
MAX_RESPONSE_BYTES = 8_000_000
LOC_ENDPOINT = "https://www.loc.gov/collections/chronicling-america/"
RESEARCH_START = "<!-- RESEARCH_START -->"
RESEARCH_END = "<!-- RESEARCH_END -->"


@define(frozen=True)
class Person:
    """
    Identify one person independently of a shared household directory.

    Attributes:
        id (str): Stable identifier shared with timelines and graphs.
        name (str): Reviewed display name.
        branch (str): Owning family branch.
        folder (str): Relative profile directory, or empty for a graph-only lead.
        status (str): Existing relationship evidence classification.
    """

    id: str
    name: str
    branch: str
    folder: str
    status: str


@define(frozen=True)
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


@define(frozen=True)
class Profile:
    """
    Keep research decisions separate from accepted genealogical events.

    Attributes:
        person_id (str): Stable tree person ID.
        aliases (list[str]): Reviewed name variants used as search terms.
        places (list[str]): Historical search locations, without current addresses.
        search_allowed (bool): Whether public historical searches are appropriate.
        reason (str): Identity, privacy, or research scope qualification.
        summary (str): Short sourced account of life and work or known gaps.
        sources (list[str]): Source IDs supporting the summary.
        obituary_status (Literal["matched", "candidate", "not-located", "not-searched", "restricted"]): Search disposition.
        obituaries (list[Obituary]): Subject-specific obituary citations.
        next_steps (list[str]): Concrete record requests or searches still needed.
        breadcrumb (str): Last supported record and the unresolved link beyond it.
    """

    person_id: str
    aliases: list[str] = field(factory=list)
    places: list[str] = field(factory=list)
    search_allowed: bool = True
    reason: str = ""
    summary: str = "Life beyond the cited household records remains to be researched."
    sources: list[str] = field(factory=list)
    obituary_status: Literal["matched", "candidate", "not-located", "not-searched", "restricted"] = "not-searched"
    obituaries: list[Obituary] = field(factory=list)
    next_steps: list[str] = field(factory=list)
    breadcrumb: str = ""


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


def read_json(path: Path) -> object:
    """
    Read a JSON document without modifying it.

    Args:
        path (Path): Existing UTF-8 JSON file.

    Returns:
        object: Decoded document.
    """
    return json.loads(path.read_text(encoding="utf-8"))


def object_map(value: object) -> dict[str, object]:
    """
    Require a JSON object at a data boundary.

    Args:
        value (object): Decoded candidate.

    Returns:
        dict[str, object]: Validated mapping.

    Raises:
        ValueError: The value is not a string-keyed object.
    """
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ValueError("Expected a JSON object")
    return dict(value)


def array(value: object) -> list[object]:
    """
    Require a JSON array at a data boundary.

    Args:
        value (object): Decoded candidate.

    Returns:
        list[object]: Validated sequence.

    Raises:
        ValueError: The value is not an array.
    """
    if not isinstance(value, list):
        raise ValueError("Expected a JSON array")
    return list(value)


def text(value: object) -> str:
    """
    Require text without coercing missing or malformed values.

    Args:
        value (object): Decoded candidate.

    Returns:
        str: Validated text.

    Raises:
        ValueError: The candidate is not text.
    """
    if not isinstance(value, str):
        raise ValueError("Expected text")
    return value


def boolean(value: object, target: type[bool]) -> bool:
    """
    Reject coercion of strings and numbers into permission flags.

    Args:
        value (object): Decoded candidate permission.
        target (type[bool]): Converter's declared destination type.

    Returns:
        bool: The original JSON boolean.

    Raises:
        ValueError: The candidate is not a boolean.
    """
    if not isinstance(value, target):
        raise ValueError("Expected a JSON boolean")
    return value


CONVERTER.register_structure_hook(str, lambda value, _: text(value))
CONVERTER.register_structure_hook(bool, boolean)


def strict_list(value: object, target: object) -> list[object]:
    """
    Require JSON arrays before structuring their typed members.

    Args:
        value (object): Decoded candidate sequence.
        target (object): Converter-provided parameterized list type.

    Returns:
        list[object]: Structured members with the declared element contract.
    """
    element_type = get_args(target)[0]
    return [CONVERTER.structure(item, element_type) for item in array(value)]


def is_list_type(target: object) -> bool:
    """
    Select parameterized lists without assuming a converter-specific type union.

    Args:
        target (object): Runtime typing declaration.

    Returns:
        bool: Whether the declaration has the built-in list origin.
    """
    return get_origin(target) is list


CONVERTER.register_structure_hook_func(is_list_type, strict_list)


def inventory_graph(root: Path) -> tuple[dict[str, Person], dict[str, set[str]]]:
    """
    Expand household and research links into a person-level navigation graph.

    Args:
        root (Path): Existing archive root.

    Returns:
        tuple[dict[str, Person], dict[str, set[str]]]: People and undirected research neighbors.

    Raises:
        ValueError: IDs are duplicated or a relationship is dangling.
    """
    root = data_root(root)
    family = object_map(read_json(root / "family.json"))
    extra = object_map(read_json(root / "studies/network-overrides.json"))
    couples = object_map(extra["couples"])
    lineage = object_map(extra.get("lineage_person", {}))
    people: dict[str, Person] = {}
    groups: dict[str, list[str]] = {}
    links: list[tuple[str, str]] = []

    # Household IDs remain traversal connectors, never duplicate person identities.
    for raw_branch in array(family["branches"]):
        branch = object_map(raw_branch)
        for raw_person in array(branch["people"]):
            node = object_map(raw_person)
            node_id = text(node["id"])
            if node_id in groups:
                raise ValueError(f"Duplicate tree ID: {node_id}")
            members = array(couples[node_id]) if node_id in couples else [[node_id, node["label"]]]
            groups[node_id] = []
            for raw_member in members:
                pair = array(raw_member)
                person_id, name = map(text, pair)
                if person_id in people:
                    raise ValueError(f"Duplicate person ID: {person_id}")
                people[person_id] = Person(person_id, name, text(branch["id"]), text(node["folder"]), text(node["status"]))
                groups[node_id].append(person_id)
            if node.get("parent"):
                # A folder's ancestral edge belongs to its identified child,
                # while the spouse remains reachable through their union.
                child = text(lineage.get(node_id, node_id))
                if node_id in lineage and child not in groups[node_id]:
                    raise ValueError(f"Lineage person is not a household member: {node_id}")
                links.append((text(node["parent"]), child))
    for kind in ("candidate_nodes", "relationship_nodes"):
        for raw_node in array(extra.get(kind, [])):
            node = object_map(raw_node)
            person_id = text(node["id"])
            if person_id in people or person_id in groups:
                raise ValueError(f"Duplicate graph ID: {person_id}")
            people[person_id] = Person(
                person_id, text(node["label"]), text(node["branch"]), text(node.get("folder", "")), text(node.get("status", "unresolved"))
            )
    for raw_edge in array(extra.get("extra_edges", [])):
        edge = object_map(raw_edge)
        links.append((text(edge["a"]), text(edge["b"])))
    adjacent: dict[str, set[str]] = {key: set() for key in people}
    # Keep unresolved directory identities alongside the now-linked Fackler people.
    cluster = object_map(read_json(root / "studies/fackler-leads/relationships.json"))
    for person_id, raw_node in object_map(cluster["nodes"]).items():
        if person_id in people:
            continue
        node = object_map(raw_node)
        people[person_id] = Person(person_id, text(node["label"]), "fackler-leads", "", text(node["status"]))
        adjacent[person_id] = set()
    for raw_edge in array(cluster["edges"]):
        cluster_edge = array(raw_edge)
        links.append((text(cluster_edge[0]), text(cluster_edge[1])))
    for group in groups.values():
        for member in group:
            adjacent[member].update(set(group) - {member})
    for left, right in links:
        for a in groups.get(left, [left]):
            for b in groups.get(right, [right]):
                if a not in people or b not in people:
                    raise ValueError(f"Dangling relationship: {left}, {right}")
                adjacent[a].add(b)
                adjacent[b].add(a)
    return people, adjacent


def research_routes(adjacent: dict[str, set[str]], start: str, max_depth: int) -> dict[str, list[str]]:
    """
    Find one shortest research route per reachable person, preserving cycles safely.

    Args:
        adjacent (dict[str, set[str]]): Explicit undirected neighbors, unchanged by this function.
        start (str): Known starting person.
        max_depth (int): Maximum number of relationship hops, from zero to 25.

    Returns:
        dict[str, list[str]]: Stable shortest routes including the starting person.

    Raises:
        ValueError: The start, graph endpoints, or depth are invalid.
    """
    if start not in adjacent:
        raise ValueError(f"Unknown person: {start}")
    if not 0 <= max_depth <= 25:
        raise ValueError("max-depth must be between 0 and 25")
    if any(not neighbors.issubset(adjacent) for neighbors in adjacent.values()):
        raise ValueError("Dangling research relationship")
    routes = {start: [start]}
    pending = deque([start])
    while pending:
        current = pending.popleft()
        if len(routes[current]) - 1 >= max_depth:
            continue
        for neighbor in sorted(adjacent[current]):
            if neighbor not in routes:
                routes[neighbor] = [*routes[current], neighbor]
                pending.append(neighbor)
    return routes


def inventory(root: Path, start: str | None = None) -> list[Person]:
    """
    Traverse connected relatives once, expanding couples into individuals.

    Args:
        root (Path): Existing archive root.
        start (str | None): Optional person restricting traversal to its component.

    Returns:
        list[Person]: Deterministically ordered people, including unlinked leads by default.

    Raises:
        ValueError: IDs are duplicated, relationships dangle, or start is unknown.
    """
    people, adjacent = inventory_graph(root)
    if start is not None and start not in people:
        raise ValueError(f"Unknown person: {start}")
    pending = deque([start] if start else sorted(people))
    visited: set[str] = set()
    result: list[Person] = []
    while pending:
        person_id = pending.popleft()
        if person_id in visited:
            continue
        visited.add(person_id)
        result.append(people[person_id])
        pending.extend(sorted(adjacent[person_id] - visited))
    return result


def profiles(root: Path) -> dict[str, Profile]:
    """
    Load reviewed per-person search and obituary metadata.

    Args:
        root (Path): Archive root.

    Returns:
        dict[str, Profile]: Records indexed by stable person ID.

    Raises:
        ValueError: Coverage, IDs, source references, or obituary status are inconsistent.
    """
    root = data_root(root)
    rows = CONVERTER.structure(read_json(root / "research/people.json"), list[Profile])
    result = {row.person_id: row for row in rows}
    expected = {person.id for person in inventory(root)}
    if len(result) != len(rows) or set(result) != expected:
        raise ValueError("Research profiles must cover every person exactly once")
    registered = source_urls(root)
    for row in rows:
        if not set(row.sources).issubset(registered):
            raise ValueError(f"Unregistered summary source: {row.person_id}")
        if not row.search_allowed and not row.reason:
            raise ValueError(f"Restricted search requires a reason: {row.person_id}")
        matched = [item for item in row.obituaries if item.status == "matched"]
        if (row.obituary_status == "matched") != bool(matched):
            raise ValueError(f"Obituary status and evidence disagree: {row.person_id}")
        for item in row.obituaries:
            if not item.match or not item.url.startswith("https://"):
                raise ValueError(f"Obituary needs a public citation and identity assessment: {row.person_id}")
            if item.source_id and item.source_id not in registered:
                raise ValueError(f"Unregistered obituary source: {item.source_id}")
    return result


def source_urls(root: Path) -> dict[str, str]:
    """
    Read the canonical source register used by the timeline renderer.

    Args:
        root (Path): Archive root.

    Returns:
        dict[str, str]: Source IDs and primary public URLs.
    """
    root = data_root(root)
    return dict(re.findall(r"^\| (S\d+) \| \[[^\]]+\]\(([^)]+)\)", (root / "sources/README.md").read_text(), re.M))


def write_json(path: Path, value: object) -> None:
    """
    Atomically replace a generated JSON document.

    Args:
        path (Path): Destination owned by this operation.
        value (object): JSON-compatible value.

    Returns:
        None: Writes the document; leaves existing bytes on serialization failure.
    """
    payload = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=".research-", delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(payload)
            output.flush()
            if path.exists():
                temporary.chmod(path.stat().st_mode & 0o777)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def validate_attempt(known: set[str], attempt: Attempt) -> None:
    """
    Check receipt references and semantic bounds without changing stored evidence.

    Args:
        known (set[str]): Current inventory's person identifiers.
        attempt (Attempt): Actual search evidence.

    Returns:
        None: Completes when the receipt is coherent.

    Raises:
        ValueError: An unknown person or incomplete search receipt is supplied.
    """
    if (
        not attempt.person_ids
        or not set(attempt.person_ids).issubset(known)
        or not attempt.queries
        or not all(attempt.queries)
        or not attempt.provider
        or not attempt.scope
        or not attempt.observed_at
        or attempt.pages < 0
    ):
        raise ValueError("Receipt needs known people, actual queries, time, and search scope")
    datetime.fromisoformat(attempt.observed_at.replace("Z", "+00:00"))
    if any(not hit.url.startswith("https://") for hit in attempt.hits):
        raise ValueError("Search receipts need public HTTPS citations")


def append_attempt(root: Path, attempt: Attempt) -> None:
    """
    Append a validated receipt under an exclusive file lock.

    Args:
        root (Path): Archive root.
        attempt (Attempt): Actual search evidence.

    Returns:
        None: Appends one JSON line unless the identical receipt already exists.
    """
    import fcntl

    validate_attempt({person.id for person in inventory(root)}, attempt)
    path = root / "research/searches.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(CONVERTER.unstructure(attempt), ensure_ascii=False, sort_keys=True)
    with path.open("a+", encoding="utf-8") as output:
        fcntl.flock(output, fcntl.LOCK_EX)
        output.seek(0)
        if payload not in output.read().splitlines():
            output.write(payload + "\n")
            output.flush()
        fcntl.flock(output, fcntl.LOCK_UN)
    LOGGER.info("Recorded %s search for %d people: %s", attempt.provider, len(attempt.person_ids), attempt.outcome)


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


def load_attempts(root: Path) -> list[Attempt]:
    """
    Read retained receipts without issuing a search or refreshing their dates.

    Args:
        root (Path): Archive root.

    Returns:
        list[Attempt]: Validated receipts in append order.
    """
    root = data_root(root)
    path = root / "research/searches.jsonl"
    if not path.exists():
        return []
    attempts = [CONVERTER.structure(json.loads(line), Attempt) for line in path.read_text().splitlines() if line.strip()]
    known = {person.id for person in inventory(root)}
    for attempt in attempts:
        validate_attempt(known, attempt)
    return attempts


def escape(value: str) -> str:
    """
    Keep externally sourced text inside a Markdown table cell.

    Args:
        value (str): Citation or summary text.

    Returns:
        str: Escaped single-line text.
    """
    return value.replace("|", "\\|").replace("\n", " ")


def render_report(root: Path) -> str:
    """
    Render current research coverage while retaining every individual.

    Args:
        root (Path): Archive root.

    Returns:
        str: Deterministic Markdown report derived from current source records.
    """
    root = data_root(root)
    people = inventory(root)
    records = profiles(root)
    attempts = load_attempts(root)
    urls = source_urls(root)
    searched = {person_id for attempt in attempts for person_id in attempt.person_ids}
    matched = sum(row.obituary_status == "matched" for row in records.values())
    lines = [
        "# Research register",
        "",
        "Every named person and unresolved identity has a row. A search receipt records only the scope actually checked.",
        "",
        f"{len(people)} people; {len(searched)} included in retained search receipts; {matched} with a matched personal obituary.",
        "",
        "Newspaper research remains open. Search results, OCR excerpts, and family-tree hints are not verified newspaper articles. "
        "An access failure is not evidence that a record does not exist.",
        "",
        "[Archive coverage](archives.md) | [Search receipts](searches.jsonl) | [Structured person data](people.json) | "
        "[Research commands](https://github.com/emmeowzing/kinship/blob/research/kinship-records-and-readability/docs/research.md)",
        "",
        "## People",
        "",
        "| Person | Life and work | Own obituary | Research and next records |",
        "| --- | --- | --- | --- |",
    ]
    for person in sorted(people, key=lambda item: (item.branch, item.name, item.id)):
        row = records[person.id]
        name = f"[{person.name}](../{person.folder}/README.md)" if person.folder else person.name
        citations = " ".join(f"[{source}]({urls[source]})" for source in row.sources)
        obituaries = " ".join(f"[{escape(item.title)}]({item.url}) ({item.status}: {escape(item.match)})" for item in row.obituaries)
        status = row.obituary_status + (": " + obituaries if obituaries else "")
        checked = [attempt for attempt in attempts if person.id in attempt.person_ids]
        latest = f"{checked[-1].observed_at[:10]}: {checked[-1].provider}, {checked[-1].outcome}. " if checked else "No recorded search. "
        next_steps = " ".join(row.next_steps)
        lines.append(f"| {name} | {escape(row.summary)} {citations} | {status} | {escape(latest + row.reason + ' ' + next_steps)} |")
    return "\n".join(lines) + "\n"


def command_inventory(args: argparse.Namespace) -> int:
    """
    Print recursively discovered people without side effects.

    Args:
        args (argparse.Namespace): Validated CLI arguments.

    Returns:
        int: Zero after emitting structured inventory.
    """
    print(json.dumps(CONVERTER.unstructure(inventory(args.root, args.start)), indent=2))
    return 0


def command_frontier(args: argparse.Namespace) -> int:
    """
    Emit bounded research routes and unresolved records without contacting archives.

    Args:
        args (argparse.Namespace): Root, starting person and maximum relationship depth.

    Returns:
        int: Zero after writing the route inventory to stdout.
    """
    people, adjacent = inventory_graph(args.root)
    records = profiles(args.root)
    routes = research_routes(adjacent, args.start, args.max_depth)
    result = []
    for person_id in sorted(people):
        row = records[person_id]
        route = routes.get(person_id)
        result.append(
            {
                "person_id": person_id,
                "route": route,
                "hops": len(route) - 1 if route is not None else None,
                "scope": "within-depth" if route is not None else "outside-depth-or-unlinked",
                "search_allowed": row.search_allowed,
                "evidence_status": people[person_id].status,
                "breadcrumb": row.breadcrumb or row.summary,
                "next_steps": row.next_steps,
                "exhausted": False,
            }
        )
    print(json.dumps({"start": args.start, "max_depth": args.max_depth, "people": result}, indent=2))
    LOGGER.info("Mapped %d reachable people; %d outside the selected depth/component", len(routes), len(people) - len(routes))
    return 0


def command_plan(args: argparse.Namespace) -> int:
    """
    Print reproducible search queries without submitting them.

    Args:
        args (argparse.Namespace): Validated CLI arguments.

    Returns:
        int: Zero after emitting the plan.

    Raises:
        ValueError: A selected person is absent from the inventory.
    """
    records = profiles(args.root)
    if args.person and not set(args.person).issubset(records):
        raise ValueError("Unknown person selector")
    result = []
    for person in inventory(args.root):
        if args.person and person.id not in args.person:
            continue
        row = records[person.id]
        result.append(
            {
                "person_id": person.id,
                "allowed": row.search_allowed,
                "reason": row.reason,
                "queries": [f'"{name}"' for name in [person.name, *row.aliases]],
                "places": row.places,
                "obituary_status": row.obituary_status,
                "next_steps": row.next_steps,
            }
        )
    print(json.dumps(result, indent=2))
    return 0


def command_search(args: argparse.Namespace) -> int:
    """
    Search selected historical people and append receipts, stopping on denial.

    Args:
        args (argparse.Namespace): Validated provider, selection, and page bounds.

    Returns:
        int: Nonzero on incomplete or failed archive access.

    Raises:
        ValueError: A person is unknown or a custom query has multiple subjects.
    """
    records = profiles(args.root)
    people = inventory(args.root)
    known = {person.id for person in people}
    if args.person and not set(args.person).issubset(known):
        raise ValueError("Unknown person selector")
    if args.query and (not args.person or len(set(args.person)) != 1):
        raise ValueError("An explicit query requires exactly one person")
    failed = False
    for person in people:
        if args.person and person.id not in args.person:
            continue
        row = records[person.id]
        if not row.search_allowed:
            LOGGER.info("Skipped restricted person %s", person.id)
            continue
        query = args.query or f'"{person.name}"'
        LOGGER.info("Starting public archive search for %s", person.id)
        result = search_loc(
            person,
            query,
            datetime.now(UTC).isoformat(),
            args.max_pages,
            lccn=args.lccn,
            start_date=args.start_date,
            end_date=args.end_date,
        )
        append_attempt(args.root, result)
        if result.outcome in {"partial", "denied", "error"}:
            failed = True
        # Repeated denied requests burden the archive and cannot establish coverage.
        if result.outcome in {"denied", "error"}:
            LOGGER.error("Archive unavailable; remaining people were not searched")
            break
        time.sleep(2)
    return int(failed)


def command_scan(args: argparse.Namespace) -> int:
    """
    Search downloaded PDF/text issues once and retain citation-only receipts.

    Args:
        args (argparse.Namespace): Manifest, person selection and per-document page bound.

    Returns:
        int: Nonzero if a file failed, lacked text, or exceeded the page bound.

    Raises:
        ValueError: Manifest, person selection or page limit is invalid.
    """
    from urllib.parse import urlsplit

    records = profiles(args.root)
    people = inventory(args.root)
    if args.person and not set(args.person).issubset(records):
        raise ValueError("Unknown person selector")
    if not 1 <= args.max_pages <= 500:
        raise ValueError("max-pages must be between 1 and 500")
    documents = array(read_json(args.manifest))
    if not 1 <= len(documents) <= 50:
        raise ValueError("A scan manifest must contain 1-50 documents")
    folder = args.manifest.resolve().parent
    selected = [person for person in people if (not args.person or person.id in args.person) and records[person.id].search_allowed]
    inputs: list[tuple[Path, Hit]] = []

    # Validate every path and citation before reading files or appending receipts.
    for raw in documents:
        row = object_map(raw)
        if set(row) - {"file", "url", "title", "date"}:
            raise ValueError("Unknown manifest field")
        path = (folder / text(row["file"])).resolve()
        if not path.is_relative_to(folder):
            raise ValueError("Manifest files must remain beneath the manifest directory")
        url = text(row["url"])
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("A public HTTPS citation without credentials is required")
        inputs.append((path, Hit(url, text(row["title"]), text(row.get("date", "")))))

    failed = False
    for number, (path, citation) in enumerate(inputs, 1):
        LOGGER.info("Scanning archive document %d of %d", number, len(inputs))
        try:
            pages, truncated = extract_pages(path, args.max_pages)
        except (OSError, ValueError) as error:
            LOGGER.error("Document %d could not be scanned: %s", number, type(error).__name__)
            for person in selected:
                append_attempt(
                    args.root,
                    Attempt(
                        [person.id],
                        "local-archive-files",
                        [person.name, *records[person.id].aliases],
                        datetime.now(UTC).isoformat(),
                        "error",
                        f"{citation.title}; extraction only",
                        f"{type(error).__name__}; source file not searched.",
                        [citation],
                        0,
                    ),
                )
            failed = True
            continue
        missing_text = any(not content.strip() for content in pages)
        incomplete = truncated or missing_text or not pages
        failed = failed or incomplete
        for person in selected:
            names = [person.name, *records[person.id].aliases]
            matches = matching_pages(pages, names)
            outcome: Literal["results", "no-match", "partial"] = "partial" if incomplete else ("results" if matches else "no-match")
            note = (
                f"Matched PDF/text page numbers: {matches or 'none'}. "
                f"Truncated: {truncated}; pages without extractable text: {missing_text}. "
                "Exact normalized names only; OCR errors and unlisted aliases remain possible. Original image and identity review required."
            )
            append_attempt(
                args.root,
                Attempt(
                    [person.id],
                    "local-archive-files",
                    names,
                    datetime.now(UTC).isoformat(),
                    outcome,
                    f"{citation.title}; first {args.max_pages} PDF/text pages; no network requests",
                    note,
                    [citation] if matches or incomplete else [],
                    len(pages),
                ),
            )
    return int(failed)


def command_record(args: argparse.Namespace) -> int:
    """
    Import explicitly reviewed receipts from a JSON array.

    Args:
        args (argparse.Namespace): Input path and archive root.

    Returns:
        int: Zero after appending validated receipts.
    """
    attempts = CONVERTER.structure(read_json(args.input), list[Attempt])
    for attempt in attempts:
        append_attempt(args.root, attempt)
    return 0


def command_render(args: argparse.Namespace) -> int:
    """
    Regenerate or check the complete person research report.

    Args:
        args (argparse.Namespace): Root and check-mode selection.

    Returns:
        int: Nonzero if check mode finds stale generated content.
    """
    expected = render_report(args.root)
    path = args.root / "research/README.md"
    stale = not path.exists() or path.read_text() != expected
    if not args.check:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected)
    records = profiles(args.root)
    citations = source_urls(args.root)
    folders: dict[str, list[Person]] = {}
    for person in inventory(args.root):
        if person.folder:
            folders.setdefault(person.folder, []).append(person)
    for folder, people in folders.items():
        target = args.root / folder / "README.md"
        original = target.read_text()
        block = [RESEARCH_START, "## Research and obituaries", ""]
        for person in people:
            row = records[person.id]
            sources = " ".join(f"[{source}]({citations[source]})" for source in row.sources)
            block.extend([f"### {person.name}", "", row.summary + " " + sources, "", f"Own obituary: **{row.obituary_status}**.", ""])
            block.extend(f"- [{item.title}]({item.url}): {item.match}" for item in row.obituaries)
            if row.next_steps:
                block.extend(["", "Next records: " + " ".join(row.next_steps)])
            endpoint = row.breadcrumb or row.summary
            state = "Research remains open; this is not an exhausted trail." if row.search_allowed else row.reason
            block.extend(["", "Breadcrumb endpoint: " + endpoint, "", state])
            block.append("")
        block.append(RESEARCH_END)
        rendered = "\n".join(block)
        if RESEARCH_START in original:
            before, rest = original.split(RESEARCH_START, 1)
            _, after = rest.split(RESEARCH_END, 1)
            updated = before + rendered + after
        else:
            marker = "<!-- Generated navigation follows -->"
            before, sep, after = original.partition(marker)
            updated = before.rstrip() + "\n\n" + rendered + "\n\n" + sep + after
        stale = stale or original != updated
        if not args.check:
            target.write_text(updated)
    if args.check:
        return int(stale)
    LOGGER.info("Rendered research coverage for %d people", len(inventory(args.root)))
    return 0


def command_event(args: argparse.Namespace) -> int:
    """
    Preview or append one reviewed life event with registered source references.

    Args:
        args (argparse.Namespace): Person ID, event file, root, and apply flag.

    Returns:
        int: Zero after a valid preview or idempotent update.

    Raises:
        ValueError: Person, citations, event shape, or concurrent state is invalid.
    """
    import fcntl

    known = {person.id for person in inventory(args.root)}
    if args.person not in known:
        raise ValueError("Unknown timeline person")
    event = object_map(read_json(args.input))
    if set(event) - {"date", "event", "status", "sources", "basis", "related"}:
        raise ValueError("Unknown timeline event fields")
    for key in ("date", "event", "status"):
        if not text(event.get(key)):
            raise ValueError(f"Missing event field: {key}")
    citations = [text(item) for item in array(event.get("sources"))]
    if not citations or not set(citations).issubset(source_urls(args.root)):
        raise ValueError("Reviewed events need registered source citations")
    if event["status"] not in {"recorded", "approximate", "inferred", "family-reported", "disputed"}:
        raise ValueError("Unsupported event evidence status")
    if not set(map(text, array(event.get("related", [])))).issubset(known):
        raise ValueError("Unknown related person")
    if event["status"] != "recorded" and not text(event.get("basis", "")):
        raise ValueError("Qualified evidence needs an explanatory basis")
    print(json.dumps({"person": args.person, "event": event, "apply": args.apply}, indent=2))
    if not args.apply:
        return 0
    path = args.root / "timelines.json"
    lock = getattr(args, "cache_root", None) or args.root
    lock = lock / ".cache/research/timeline.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        before = path.read_bytes()
        document = object_map(json.loads(before))
        events = array(document.get(args.person, []))
        if event not in events:
            events.append(event)
            document[args.person] = events
            if hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(before).digest():
                raise ValueError("Timelines changed concurrently; retry after review")
            write_json(path, document)
        fcntl.flock(handle, fcntl.LOCK_UN)
    LOGGER.info("Saved reviewed timeline event for %s", args.person)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse once and dispatch explicit research operations.

    Args:
        argv (Sequence[str] | None): Arguments, or the current process arguments.

    Returns:
        int: Selected operation's exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Existing repository or flat archive; defaults to bundled reading data")
    parser.add_argument("--debug", action="store_true", help="Enable bounded diagnostic logs on stderr")
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inventory", help="Recursively list individuals, including couple members")
    inspect.add_argument("--start", help="Restrict traversal to this person's connected component")
    inspect.set_defaults(handler=command_inventory)
    frontier = commands.add_parser("frontier", help="Show research routes up to 25 relationship hops, without searching")
    frontier.add_argument("--start", default="tree-proband")
    frontier.add_argument("--max-depth", type=int, default=25)
    frontier.set_defaults(handler=command_frontier)
    plan = commands.add_parser("plan", help="Print search terms without network requests")
    plan.add_argument("--person", action="append")
    plan.set_defaults(handler=command_plan)
    search = commands.add_parser("search", help="Search the free Library of Congress newspaper collection")
    selection = search.add_mutually_exclusive_group(required=True)
    selection.add_argument("--person", action="append")
    selection.add_argument("--all", action="store_true")
    search.add_argument("--query", help="Override the name query for a selected person")
    search.add_argument("--max-pages", type=int, default=1)
    search.add_argument("--lccn", default="", help="Restrict to a Library of Congress newspaper control number")
    search.add_argument("--start-date", default="", help="Inclusive local filter on returned publication dates, YYYY-MM-DD")
    search.add_argument("--end-date", default="", help="Inclusive local filter on returned publication dates, YYYY-MM-DD")
    search.set_defaults(handler=command_search)
    scan = commands.add_parser("scan", help="Search downloaded PDF or UTF-8 text issues without network access")
    scan_selection = scan.add_mutually_exclusive_group(required=True)
    scan_selection.add_argument("--person", action="append")
    scan_selection.add_argument("--all", action="store_true")
    scan.add_argument("--manifest", type=Path, required=True)
    scan.add_argument("--max-pages", type=int, default=100)
    scan.set_defaults(handler=command_scan)
    record = commands.add_parser("record", help="Append reviewed external search receipts")
    record.add_argument("--input", type=Path, required=True)
    record.set_defaults(handler=command_record)
    render = commands.add_parser("render", help="Render every person's research and obituary status")
    render.add_argument("--check", action="store_true")
    render.set_defaults(handler=command_render)
    event = commands.add_parser("event", help="Preview or append a sourced, reviewed timeline event")
    event.add_argument("--person", required=True)
    event.add_argument("--input", type=Path, required=True)
    event.add_argument("--apply", action="store_true")
    event.set_defaults(handler=command_event)
    from kinship.acquire import register_parser as register_acquire
    from kinship.travel import register_parser

    register_acquire(commands)
    register_parser(commands)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting %s", args.command)
    try:
        explicit_root = args.root is not None
        args.cache_root = args.root.resolve() if explicit_root else None
        # Acquisition owns an output cache, not an archive. Its offline catalog
        # must remain usable before a dataset exists and never reads bundled data.
        if args.command != "acquire":
            args.root = data_root(args.root) if explicit_root else bundled_root()
        writes = (
            args.command in {"search", "scan", "record"}
            or (args.command == "event" and args.apply)
            or (args.command == "render" and not args.check)
            or (args.command == "acquire" and not args.list)
        )
        if writes and not explicit_root:
            LOGGER.error("Writing requires --root pointing to an editable checkout or archive")
            return 2
        result: int = args.handler(args)
    except (OSError, ValueError, KeyError, BaseValidationError) as error:
        LOGGER.error("%s: %s", type(error).__name__, error)
        return 2
    LOGGER.info("Finished %s with status %d", args.command, result)
    return result


if __name__ == "__main__":
    sys.exit(main())
