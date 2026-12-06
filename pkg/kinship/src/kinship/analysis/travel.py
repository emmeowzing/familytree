"""
Validate sourced travel observations without converting candidates into ancestors.

An observation can describe a manifest passenger or a census-reported migration.
Separate observations may concern one journey; their count is not a trip count.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Literal

from attrs import define

from kinship.storage.paths import data_root

LOGGER = logging.getLogger("kinship.analysis.travel")


@define(frozen=True)
class TravelRecord:
    """
    Preserve one travel claim, its identity assessment and archival evidence.

    Attributes:
        id (str): Stable evidence identifier, not an inferred voyage number.
        person_id (str): Person in the research inventory.
        recorded_name (str): Passenger or census name as recorded.
        kind (Literal["manifest", "reported-migration"]): Nature of the inspected evidence.
        identity (Literal["matched", "candidate"]): Link between the record subject and tree person.
        origin (str): Country or historical region named by the record.
        origin_role (Literal["birthplace", "last-residence", "recorded-country"]): What the origin establishes.
        departure (str): Named embarkation port, or explicit unknown.
        departure_country (str): Country containing the named embarkation port, or explicit unknown.
        destination (str): Destination country named by the record.
        arrival (str): Named arrival port, or explicit unknown.
        date (str): Recorded date or qualified year.
        vessel (str): Named vessel, or explicit unknown.
        direction (Literal["inbound", "outbound", "return", "unknown"]): Recorded direction without inferred return trips.
        language (str): Language of the retained source text.
        sources (list[str]): Registered source identifiers.
        images (list[str]): Repository-relative retained page images.
        note (str): Identity gaps, disagreements and interpretation limits.
    """

    id: str
    person_id: str
    recorded_name: str
    kind: Literal["manifest", "reported-migration"]
    identity: Literal["matched", "candidate"]
    origin: str
    origin_role: Literal["birthplace", "last-residence", "recorded-country"]
    departure: str
    departure_country: str
    destination: str
    arrival: str
    date: str
    vessel: str
    direction: Literal["inbound", "outbound", "return", "unknown"]
    language: str
    sources: list[str]
    images: list[str]
    note: str


def load_records(root: Path) -> list[TravelRecord]:
    """
    Read and validate travel records against the current inventory and source register.

    Args:
        root (Path): Existing archive root; no files are changed.

    Returns:
        list[TravelRecord]: Validated observations in source order.

    Raises:
        ValueError: References, image custody, or required evidence are invalid.
    """
    root = data_root(root)
    from kinship.research.inventory import inventory, source_urls
    from kinship.storage.json import array, read_json
    from kinship.storage.serialization import CONVERTER

    rows = [CONVERTER.structure(row, TravelRecord) for row in array(read_json(root / "research/travel.json"))]
    known = {person.id for person in inventory(root)}
    sources = source_urls(root)
    seen: set[str] = set()
    for row in rows:
        if not row.id or row.id in seen:
            raise ValueError("Travel evidence IDs must be nonempty and unique")
        seen.add(row.id)
        if row.person_id not in known:
            raise ValueError(f"Unknown travel subject: {row.person_id}")
        if not row.sources or not set(row.sources).issubset(sources):
            raise ValueError(f"Unregistered travel source: {row.id}")
        if not all(
            (
                row.recorded_name,
                row.origin,
                row.departure,
                row.departure_country,
                row.destination,
                row.arrival,
                row.date,
                row.vessel,
                row.language,
                row.note,
            )
        ):
            raise ValueError(f"Missing travel evidence or explicit unknown: {row.id}")
        if row.kind == "manifest" and not row.images:
            raise ValueError(f"Manifest needs a retained original page image: {row.id}")
        for image in row.images:
            path = (root / image).resolve()
            if not path.is_relative_to((root / "sources").resolve()) or not path.is_file():
                raise ValueError(f"Travel image must exist under sources/: {row.id}")
    return rows


def command_travel(args: argparse.Namespace) -> int:
    """
    Print validated travel evidence with an optional person filter.

    Args:
        args (argparse.Namespace): Existing archive root, optional person ID and check-only flag.

    Returns:
        int: Zero after printing the selected observations as JSON.

    Raises:
        ValueError: The requested person is unknown or evidence is invalid.
    """
    from kinship.research.inventory import inventory
    from kinship.storage.serialization import CONVERTER

    rows = load_records(args.root)
    if args.person and args.person not in {person.id for person in inventory(args.root)}:
        raise ValueError(f"Unknown person: {args.person}")
    selected = [row for row in rows if not args.person or row.person_id == args.person]
    if not args.check:
        print(json.dumps([CONVERTER.unstructure(row) for row in selected], indent=2))
    LOGGER.info("Validated %d travel observations; selected %d; counts are not unique trips", len(rows), len(selected))
    return 0


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Add the read-only travel operation to the shared research entrypoint.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Parent parser's subcommand builder.

    Returns:
        None: Extends the parser without reading evidence or contacting archives.
    """
    parser = commands.add_parser("travel", help="Validate and show travel evidence; no archive requests")
    parser.add_argument("--person")
    parser.add_argument("--check", action="store_true", help="Validate evidence without printing records")
    parser.set_defaults(handler=command_travel)
