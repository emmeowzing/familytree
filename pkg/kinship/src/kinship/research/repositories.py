"""
Maintain reviewed archive routes without equating a catalog with completed research.

Queries are offline. Sources describe custodians and access, while search receipts
and questionnaire answers separately record the actual person-level work.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import logging
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from attrs import frozen

from kinship.exceptions import ContractError
from kinship.storage.json import write_json
from kinship.storage.schema import Codec, schema_for
from kinship.storage.serialization import CONVERTER

__all__ = ["Repository", "PlaceRoute", "RepositoryCatalog", "load_catalog", "register_parser", "validate_catalog"]

LOGGER = logging.getLogger("kinship.research.repositories")
CATALOG = Path("research/repositories.json")
US_STATES = frozenset(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)
CA_PROVINCES = frozenset("AB BC MB NB NL NS NT NU ON PE QC SK YT".split())


@frozen
class Repository:
    """
    Describe a custodian or official discovery route and the evidence for using it.

    Attributes:
        id (str): Stable source-catalog key, separate from person evidence IDs.
        title (str): Custodian and collection or search service.
        country (str): Country, or International for a cross-border directory.
        jurisdiction (str): ISO subdivision code where known, otherwise explicit scope.
        kinds (tuple[str, ...]): Searchable record-type labels.
        url (str): Public destination, with no authentication or session material.
        authority_url (str): Custodian or official directory supporting this destination.
        language (str): Source language; this field does not claim a translation exists.
        coverage (str): Known geographic, chronological and record coverage.
        access (str): Observed access method, charges or limitations.
        observed_on (str): Actual ISO date of the cited observation, not an expiry promise.
        review (Literal["directory-listed", "guide-reviewed", "portal-reviewed", "record-reviewed"]): Depth of source inspection.
        next_step (str): Concrete use or unresolved source-access follow-up.
    """

    id: str
    title: str
    country: str
    jurisdiction: str
    kinds: tuple[str, ...]
    url: str
    authority_url: str
    language: str
    coverage: str
    access: str
    observed_on: str
    review: Literal["directory-listed", "guide-reviewed", "portal-reviewed", "record-reviewed"]
    next_step: str


@frozen
class PlaceRoute:
    """
    Bind a recorded or qualified candidate place to reviewed repository routes.

    Attributes:
        place_id (str): Geographic inventory key, or explicit qualified extra place.
        country (str): Country used to prevent cross-country source substitution.
        sources (tuple[str, ...]): Catalog keys useful at this locality.
        note (str): Jurisdiction uncertainty, historical boundary or candidate qualification.
    """

    place_id: str
    country: str
    sources: tuple[str, ...]
    note: str


@frozen
class RepositoryCatalog:
    """
    Hold separate source discovery and geographic routing records.

    Attributes:
        sources (tuple[Repository, ...]): Official custodians and discovery services.
        places (tuple[PlaceRoute, ...]): Explicit locality routing, including unresolved origins.
    """

    sources: tuple[Repository, ...]
    places: tuple[PlaceRoute, ...]


def validate_catalog(catalog: RepositoryCatalog) -> None:
    """
    Reject duplicate identities, unsafe URLs and broken locality bindings.

    Args:
        catalog (RepositoryCatalog): Structured candidate, never mutated.

    Returns:
        None: Completes when all internal references and required values are valid.

    Raises:
        ContractError: A source or route is inconsistent or lacks usable provenance.
    """
    sources = {source.id: source for source in catalog.sources}
    if len(sources) != len(catalog.sources) or len({place.place_id for place in catalog.places}) != len(catalog.places):
        raise ContractError("Repository and place identifiers must be unique")
    for source in catalog.sources:
        values = CONVERTER.unstructure(source)
        if any(not value for value in values.values()) or any(not kind.strip() for kind in source.kinds):
            raise ContractError("Repository entries need nonempty coverage, access and provenance")
        try:
            canonical_date = date.fromisoformat(source.observed_on).isoformat()
        except ValueError as error:
            raise ContractError("Repository observation dates must use YYYY-MM-DD") from error
        if canonical_date != source.observed_on:
            raise ContractError("Repository observation dates must use YYYY-MM-DD")
        for url in (source.url, source.authority_url):
            parts = urlsplit(url)
            if parts.scheme not in {"https", "http"} or not parts.hostname or parts.username or parts.password:
                raise ContractError("Repository URLs must be public HTTP(S) destinations without credentials")
    for place in catalog.places:
        if not place.place_id or not place.country or not place.note or not place.sources or set(place.sources) - set(sources):
            raise ContractError("Every locality needs known source references and an explicit scope note")
        if any(sources[key].country not in {place.country, "International"} for key in place.sources):
            raise ContractError("A locality cannot silently inherit another country's sources")


def load_catalog(root: Path) -> RepositoryCatalog:
    """
    Read and validate the archive-owned catalog without fetching or refreshing it.

    Args:
        root (Path): Resolved data archive root.

    Returns:
        RepositoryCatalog: Validated current records.

    Filesystem and contract diagnostics propagate to the caller.
    """
    catalog = Codec(RepositoryCatalog).read(root / CATALOG)
    validate_catalog(catalog)
    return catalog


def command_list(args: argparse.Namespace) -> int:
    """
    Return bounded source rows filtered by explicit geography, ID or record type.

    Args:
        args (argparse.Namespace): Root, selectors, offset and limit.

    Returns:
        int: Zero after read-only output with the source digest and total matches.

    Raises:
        ContractError: A place selector is unknown or pagination is invalid.
    """
    catalog = load_catalog(args.root)
    routes = {place.place_id: place for place in catalog.places}
    if args.place and args.place not in routes:
        raise ContractError("Unknown repository place selector")
    if args.offset < 0 or not 1 <= args.limit <= 500:
        raise ContractError("Use a nonnegative offset and a limit from 1 through 500")
    selected = set(routes[args.place].sources) if args.place else set()
    rows = tuple(
        source
        for source in catalog.sources
        if (not args.country or source.country == args.country)
        and (not args.kind or args.kind in source.kinds)
        and (not args.prefix or source.id.startswith(args.prefix))
        and (not selected or source.id in selected)
    )
    result = {
        "sha256": hashlib.sha256((args.root / CATALOG).read_bytes()).hexdigest(),
        "total": len(rows),
        "offset": args.offset,
        "sources": CONVERTER.unstructure(rows[args.offset : args.offset + args.limit]),
        "places": CONVERTER.unstructure(tuple(place for place in catalog.places if not args.place or place.place_id == args.place)),
    }
    print(json.dumps(result, indent=2))
    LOGGER.info("Read %d catalog sources; %d matched the selected scope", len(catalog.sources), len(rows))
    return 0


def command_put(args: argparse.Namespace) -> int:
    """
    Preview or atomically upsert reviewed sources and locality routes.

    Args:
        args (argparse.Namespace): Root, cache owner, input, digest and explicit apply flag.

    Returns:
        int: Zero after validation or a locked update preserving unselected entries.

    Raises:
        ContractError: The input is invalid or the inspected revision has changed.
    """
    updates = Codec(RepositoryCatalog).read(args.input)
    # Validate the merged graph: a batch may legitimately reference an older source.
    path = args.root / CATALOG
    lock_path = args.cache_root / ".cache/research/repositories.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        before = path.read_bytes() if path.exists() else b""
        if args.apply and hashlib.sha256(before).hexdigest() != args.expected_digest:
            raise ContractError("Repository catalog changed; review its digest before applying")
        current = load_catalog(args.root) if before else RepositoryCatalog((), ())
        sources = {source.id: source for source in current.sources}
        places = {place.place_id: place for place in current.places}
        if len({source.id for source in updates.sources}) != len(updates.sources) or len({p.place_id for p in updates.places}) != len(
            updates.places
        ):
            raise ContractError("An update batch cannot repeat a source or place ID")
        sources.update((source.id, source) for source in updates.sources)
        places.update((place.place_id, place) for place in updates.places)
        result = RepositoryCatalog(tuple(sources[key] for key in sorted(sources)), tuple(places[key] for key in sorted(places)))
        validate_catalog(result)
        if args.apply:
            write_json(path, CONVERTER.unstructure(result))
    print(json.dumps({"apply": args.apply, "sources": len(result.sources), "places": len(result.places)}, indent=2))
    LOGGER.info(
        "%s catalog with %d sources and %d place routes", "Saved" if args.apply else "Validated", len(result.sources), len(result.places)
    )
    return 0


def command_check(args: argparse.Namespace) -> int:
    """
    Check all-state registry coverage and every retained geographic observation.

    Args:
        args (argparse.Namespace): Resolved archive root.

    Returns:
        int: Zero for complete catalog routing, one for explicit gaps.

    This checks discovery coverage, never completed person-level archival research.
    """
    from kinship.analysis.geography import load_geography

    catalog = load_catalog(args.root)
    jurisdictions = {source.jurisdiction for source in catalog.sources if "business" in source.kinds}
    routes = {place.place_id: place for place in catalog.places}
    gaps = sorted({f"US-{code}" for code in US_STATES} - jurisdictions)
    gaps += sorted({f"CA-{code}" for code in CA_PROVINCES} - jurisdictions)
    for place in load_geography(args.root).places:
        if place.id not in routes or routes[place.id].country != place.country:
            gaps.append(f"place:{place.id}")
    print(json.dumps({"sources": len(catalog.sources), "places": len(catalog.places), "gaps": gaps, "research_complete": False}, indent=2))
    LOGGER.info("Checked repository routes; %d catalog gaps", len(gaps))
    return int(bool(gaps))


def command_schema(args: argparse.Namespace) -> int:
    """
    Print the model-derived contract without writing or accessing remote resources.

    Args:
        args (argparse.Namespace): Parsed parent options, unused by schema generation.

    Returns:
        int: Zero after emitting JSON Schema on stdout.
    """
    print(json.dumps(schema_for(RepositoryCatalog), indent=2))
    return 0


def command_render(args: argparse.Namespace) -> int:
    """
    Render or verify a human-readable catalog from the reviewed structured records.

    Args:
        args (argparse.Namespace): Root and check-only flag.

    Returns:
        int: Zero for a successful write or fresh document, one for stale output.
    """
    catalog = load_catalog(args.root)
    lines = [
        "# Official repositories and record routes",
        "",
        "Generated from [repositories.json](repositories.json). Use `kinship repositories list` for filtered JSON.",
        "",
        "This is a discovery catalog, not a completed search or a list of proven ancestral connections. "
        "Review dates describe actual observations. Directory-listed destinations have not necessarily been opened. "
        "No paid access, new accounts or repository messages are authorized by inclusion here.",
        "",
        "## Geographic routes",
        "",
        "Routes preserve country-only, municipal and candidate observations. "
        "A national discovery route does not establish local holdings or a person-level match.",
        "",
        "| Place | Country | Sources | Scope and remaining work |",
        "| --- | --- | --- | --- |",
    ]
    for place in catalog.places:
        links = ", ".join(f"[{key}](#{key})" for key in place.sources)
        lines.append(f"| {place.place_id} | {place.country} | {links} | {place.note.replace('|', '/')} |")
    for country in sorted({source.country for source in catalog.sources}):
        lines.extend(["", f"## {country}", ""])
        for source in catalog.sources:
            if source.country != country:
                continue
            lines.extend(
                [
                    f"### {source.id}",
                    "",
                    f"[{source.title}]({source.url}) | {source.jurisdiction} | {', '.join(source.kinds)} | {source.language}",
                    "",
                    source.coverage,
                    "",
                    f"Access: {source.access}",
                    "",
                    f"Review: {source.review}, {source.observed_on}. [Authority]({source.authority_url}).",
                    "",
                    f"Next: {source.next_step}",
                    "",
                ]
            )
    content = "\n".join(lines).rstrip() + "\n"
    path = args.root / "research/repositories.md"
    fresh = path.exists() and path.read_text(encoding="utf-8") == content
    if not args.check:
        path.write_text(content, encoding="utf-8")
    LOGGER.info("Repository document %s", "is current" if fresh else "needs regeneration" if args.check else "written")
    return int(args.check and not fresh)


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Register offline source queries, coverage checks and explicit reviewed updates.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Owning command registry.

    Returns:
        None: Adds one required command group with reusable handlers.
    """
    group = commands.add_parser("repositories", help="Query official archive routes; no network requests")
    children = group.add_subparsers(dest="repository_command", required=True)
    query = children.add_parser("list", help="Filter catalog sources and inspect locality routes")
    for selector in ("country", "kind", "place", "prefix"):
        query.add_argument(f"--{selector}")
    query.add_argument("--offset", type=int, default=0)
    query.add_argument("--limit", type=int, default=100)
    query.set_defaults(handler=command_list)
    put = children.add_parser("put", help="Preview or upsert a reviewed RepositoryCatalog JSON batch")
    put.add_argument("--input", type=Path, required=True)
    put.add_argument("--expected-digest", help="Inspected SHA-256; use the empty-byte digest for initial creation")
    put.add_argument("--apply", action="store_true")
    put.set_defaults(handler=command_put)
    check = children.add_parser("check", help="Check all 50 states, 13 Canadian subdivisions and every mapped place")
    check.set_defaults(handler=command_check)
    schema = children.add_parser("schema", help="Print the canonical model-derived JSON Schema")
    schema.set_defaults(handler=command_schema)
    render = children.add_parser("render", help="Generate or check the human-readable repository catalog")
    render.add_argument("--check", action="store_true")
    render.set_defaults(handler=command_render)
