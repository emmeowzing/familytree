"""
Keep sourced historical presence, property and document locations distinct.

Coordinates locate the stated geographic unit, never an inferred street address.
Journey links require their own source statement; sorting life events does not
create a route. Historical place names retain their original evidence wording.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

from attrs import field, frozen

from kinship.domain.people import Profile
from kinship.exceptions import ContractError
from kinship.graph.topology import Topology
from kinship.storage.paths import data_root
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

__all__ = [
    "Geography",
    "HistoricalRecord",
    "Journey",
    "LocationObservation",
    "Place",
    "birthplace_coverage",
    "load_geography",
    "register_parser",
    "validate_geography",
]
LOGGER = logging.getLogger("kinship.analysis.geography")
LocationRole = Literal["presence", "property", "document-origin"]
LocationKind = Literal[
    "birth",
    "residence",
    "work",
    "military-service",
    "enlistment",
    "muster-out",
    "visit",
    "departure",
    "arrival",
    "death",
    "burial",
    "property",
    "publication",
    "filing",
]


@frozen
class Place:
    """
    Locate a named geographic unit with explicit coordinate provenance.

    Attributes:
        id (str): Stable place identifier.
        name (str): Human-readable place and jurisdiction.
        country (str): Geographic grouping, not a claim about historical nationality.
        precision (Literal["locality", "county", "region", "country"]): Area represented by the marker.
        latitude (float): Representative latitude in decimal degrees north.
        longitude (float): Representative longitude in decimal degrees east.
        coordinate_source (str): Public authority or gazetteer URL.
        coordinate_locator (str): Identifier or retained row used for this coordinate.
        note (str): Ambiguity, historical boundaries or coordinate limitations.
    """

    id: str = field(metadata={"minLength": 1})
    name: str = field(metadata={"minLength": 1})
    country: str
    precision: Literal["locality", "county", "region", "country"]
    latitude: float = field(metadata={"minimum": -90, "maximum": 90})
    longitude: float = field(metadata={"minimum": -180, "maximum": 180})
    coordinate_source: str
    coordinate_locator: str
    note: str = ""


@frozen
class LocationObservation:
    """
    Retain one subject's qualified association with a place.

    Attributes:
        id (str): Stable observation identifier.
        person_id (str): Existing independently registered person.
        place_id (str): Existing place; precision never exceeds the evidence.
        date (str): Source date expression, including explicit undated observations.
        role (LocationRole): Physical presence, property association or document origin.
        kind (LocationKind): Event meaning independent of its location role.
        identity (Literal["matched", "candidate"]): Match between this record and the subject.
        evidence (Literal["original", "transcription", "compiled", "index"]): Source form.
        sources (tuple[str, ...]): Registered documentary citations.
        input (str): Archive source binding reviewed for the observation.
        note (str): Concise evidence and unresolved limitations.
    """

    id: str
    person_id: str
    place_id: str
    date: str
    role: LocationRole
    kind: LocationKind
    identity: Literal["matched", "candidate"]
    evidence: Literal["original", "transcription", "compiled", "index"]
    sources: tuple[str, ...]
    input: str
    note: str


@frozen
class Journey:
    """
    Preserve an explicit movement or reported migration, without inventing an itinerary.

    Attributes:
        id (str): Stable movement statement identifier.
        person_id (str): Registered subject, unchanged by an uncertain match.
        origin (str): Place identifier for the stated origin or birthplace context.
        destination (str): Place identifier for the stated destination.
        date (str): Original date expression.
        kind (Literal["move", "visit", "voyage", "reported-immigration"]): What the source actually supports.
        identity (Literal["matched", "candidate"]): Subject-match status.
        sources (tuple[str, ...]): Registered citations supporting the movement.
        input (str): Reviewed archive source binding.
        note (str): Route, endpoint and identity limitations.
    """

    id: str
    person_id: str
    origin: str
    destination: str
    date: str
    kind: Literal["move", "visit", "voyage", "reported-immigration"]
    identity: Literal["matched", "candidate"]
    sources: tuple[str, ...]
    input: str
    note: str


@frozen
class Geography:
    """
    Own the reviewed place, location and explicit movement registers.

    Attributes:
        places (tuple[Place, ...]): Independently sourced geographic markers.
        observations (tuple[LocationObservation, ...]): Presence and non-presence observations.
        journeys (tuple[Journey, ...]): Explicit source-supported movement statements.
    """

    places: tuple[Place, ...]
    observations: tuple[LocationObservation, ...]
    journeys: tuple[Journey, ...]


@frozen
class HistoricalRecord:
    """
    Describe a dated press, work, land or civil record without inventing transactions.

    Attributes:
        id (str): Stable evidence-record identifier.
        year (int): Plotting year explicitly supported by the date expression.
        date (str): Original date or range, preserving approximate precision.
        category (Literal["press", "land", "business", "census", "civil", "memoir"]): Document grouping.
        title (str): Concise supported event, not the complete source text.
        people (tuple[str, ...]): Registered subjects; candidates remain qualified in note.
        sources (tuple[str, ...]): Supporting citations.
        note (str): Identity, transaction, price and record-access limits.
    """

    id: str
    year: int = field(metadata={"minimum": 1400, "maximum": 2100})
    date: str
    category: Literal["press", "land", "business", "census", "civil", "memoir"]
    title: str
    people: tuple[str, ...]
    sources: tuple[str, ...]
    note: str


def birthplace_coverage(topology: Topology, data: Geography, profiles: Mapping[str, Profile]) -> dict[str, tuple[str, str]]:
    """
    Classify every identity's birth-country evidence without counting repeat observations.

    Args:
        topology (Topology): Complete active identity inventory, unchanged.
        data (Geography): Reviewed place observations; residence never supplies a birthplace.
        profiles (Mapping[str, Profile]): Per-person research and disclosure scope.

    Returns:
        dict[str, tuple[str, str]]: Person ID to country and matched, candidate, conflicting, unknown or restricted status.
    """
    places = {place.id: place for place in data.places}
    result: dict[str, tuple[str, str]] = {}
    for person in topology.people:
        births = [
            record for record in data.observations if record.person_id == person.id and record.kind == "birth" and record.role == "presence"
        ]
        countries = {places[record.place_id].country for record in births}
        if not profiles[person.id].search_allowed:
            result[person.id] = ("", "restricted")
        elif len(countries) > 1:
            result[person.id] = ("", "conflicting")
        elif not countries:
            result[person.id] = ("", "unknown")
        else:
            matched = person.status != "unresolved" and any(record.identity == "matched" for record in births)
            result[person.id] = (next(iter(countries)), "matched" if matched else "candidate")
    return result


def validate_geography(data: Geography, profiles: Mapping[str, Profile], sources: frozenset[str]) -> None:
    """
    Check source references, location semantics and approved historical scope.

    Args:
        data (Geography): Candidate register, never mutated.
        profiles (Mapping[str, Profile]): Complete identities and research scope.
        sources (frozenset[str]): Registered documentary citation IDs.

    Returns:
        None: Completes after validating every place, observation and journey.

    Raises:
        ContractError: IDs, coordinates, source bindings, privacy scope or location roles are invalid.
    """
    Codec(Geography).decode(CONVERTER.unstructure(data))
    places = {place.id: place for place in data.places}
    if len(places) != len(data.places):
        raise ContractError("Duplicate place identifier")
    for place in data.places:
        if not all(math.isfinite(value) for value in (place.latitude, place.longitude)):
            raise ContractError("Place coordinates must be finite")
        if not place.coordinate_source.startswith("https://") or not place.coordinate_locator.strip():
            raise ContractError("Place coordinates need a public source and locator")
    for records in (data.observations, data.journeys):
        if len({record.id for record in records}) != len(records):
            raise ContractError("Duplicate geographic observation or movement identifier")
        for record in records:
            if record.person_id not in profiles or not profiles[record.person_id].search_allowed:
                raise ContractError("Geographic records require an approved historical subject")
            if not record.sources or not set(record.sources) <= sources or not record.input or not record.note:
                raise ContractError("Geographic records require registered sources, a binding and evidence wording")
            path = Path(record.input.split("#", 1)[0])
            if path.is_absolute() or ".." in path.parts:
                raise ContractError("Geographic source bindings must stay within the archive")
    for observation in data.observations:
        if observation.place_id not in places:
            raise ContractError("Unknown observed place")
        if observation.kind in {"publication", "filing"} and observation.role != "document-origin":
            raise ContractError("Document origin does not establish personal presence")
        if observation.kind == "property" and observation.role != "property":
            raise ContractError("Property association does not establish personal presence")
        if observation.role != "presence" and observation.kind not in {"publication", "filing", "property"}:
            raise ContractError("A personal event cannot silently become a document or property location")
    for journey in data.journeys:
        if journey.origin not in places or journey.destination not in places or journey.origin == journey.destination:
            raise ContractError("A journey needs two distinct registered places")


def load_geography(root: Path) -> Geography:
    """
    Read and validate retained location evidence without network access or writes.

    Filesystem and schema diagnostics propagate from the owning loaders.

    Args:
        root (Path): Existing source workspace or flat archive.

    Returns:
        Geography: Complete validated place register.

    Raises:
        ContractError: A source binding names a file absent from the archive.
    """
    from kinship.research.inventory import profiles, source_urls

    archive = data_root(root)
    data = Codec(Geography).read(archive / "research/geography/locations.json")
    validate_geography(data, profiles(root), frozenset(source_urls(root)))
    records: tuple[LocationObservation | Journey, ...] = (*data.observations, *data.journeys)
    for record in records:
        if not (archive / record.input.split("#", 1)[0]).is_file():
            raise ContractError("Geographic source binding is missing")
    return data


def command_show(args: argparse.Namespace) -> int:
    """
    Query retained place evidence without silently geocoding or refreshing sources.

    Args:
        args (argparse.Namespace): Root and optional person, place and role filters.

    Returns:
        int: Zero after emitting JSON and a bounded audit count on stderr.
    """
    data = load_geography(args.root)
    observations = [
        record
        for record in data.observations
        if (not args.person or record.person_id == args.person)
        and (not args.place or record.place_id == args.place)
        and (not args.role or record.role == args.role)
    ]
    journeys = [
        record
        for record in data.journeys
        if (not args.person or record.person_id == args.person)
        and (not args.place or args.place in {record.origin, record.destination})
        and not args.role
    ]
    selected = {record.place_id for record in observations} | {
        place for journey in journeys for place in (journey.origin, journey.destination)
    }
    result = Geography(tuple(place for place in data.places if place.id in selected), tuple(observations), tuple(journeys))
    print(json.dumps(CONVERTER.unstructure(result), indent=2))
    LOGGER.info("Selected %d place observations and %d movement statements", len(observations), len(journeys))
    return 0


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Mount local location-evidence lookup under the research CLI.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Parent parser registry.

    Returns:
        None: Registers query arguments without reading sources or making network requests.
    """
    parser = commands.add_parser("locations", help="Query retained historical places and explicit movements")
    parser.add_argument("--person", help="Select one registered person ID")
    parser.add_argument("--place", help="Select one retained place ID")
    parser.add_argument("--role", choices=["presence", "property", "document-origin"], help="Select a location evidence role")
    parser.set_defaults(handler=command_show)
