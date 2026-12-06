"""
Acquire reviewed public archival guides and aggregate housing data.

This command downloads a small fixed catalog, never registry sessions or personal
records. Each invocation retains an immutable content copy and a dated receipt
under the ignored research cache. Downloading does not establish genealogy facts.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import logging
import math
import time
from datetime import UTC, datetime
from http import HTTPStatus
from pathlib import Path
from typing import Literal
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from attrs import define
from cattrs import unstructure

LOGGER = logging.getLogger("kinship.research.acquire")
MAX_BYTES = 25_000_000


@define(frozen=True)
class PublicFile:
    """
    Describe one reviewed, unauthenticated public download.

    Attributes:
        title (str): Human-readable description of the dataset or finding aid.
        url (str): Direct public HTTPS URL from the custodian's own catalog.
        format (Literal["pdf", "xlsx", "csv", "zip", "tsv"]): Expected content format.
    """

    title: str
    url: str
    format: Literal["pdf", "xlsx", "csv", "zip", "tsv"]


FILES = {
    "nara-m334": PublicFile(
        "NARA supplemental Atlantic and Gulf passenger index guide, 1820-1874",
        "https://www.archives.gov/files/research/microfilm/m334.pdf",
        "pdf",
    ),
    "nara-m575": PublicFile(
        "NARA miscellaneous-port passenger-list guide, 1820-1873",
        "https://www.archives.gov/files/research/microfilm/m575.pdf",
        "pdf",
    ),
    "nara-m1842": PublicFile(
        "NARA small Florida ports and Georgetown passenger-list guide",
        "https://www.archives.gov/files/research/microfilm/m1842.pdf",
        "pdf",
    ),
    "fhfa-county-hpi": PublicFile(
        "FHFA annual county developmental all-transactions house-price indexes",
        "https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx",
        "xlsx",
    ),
    "fhfa-state-hpi": PublicFile(
        "FHFA quarterly state all-transactions house-price indexes, not seasonally adjusted",
        "https://www.fhfa.gov/hpi/download/quarterly_datasets/hpi_at_state.csv",
        "csv",
    ),
    "natural-earth-land-50m": PublicFile(
        "Natural Earth 1:50m land polygons, public domain",
        "https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_land.zip",
        "zip",
    ),
    "natural-earth-lakes-50m": PublicFile(
        "Natural Earth 1:50m lakes, public domain",
        "https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_lakes.zip",
        "zip",
    ),
    "natural-earth-countries-110m": PublicFile(
        "Natural Earth 1:110m country labels, public domain",
        "https://naturalearth.s3.amazonaws.com/110m_cultural/ne_110m_admin_0_countries.zip",
        "zip",
    ),
    "census-places-2026": PublicFile(
        "U.S. Census 2026 national place representative coordinates",
        "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_Gaz_place_national.zip",
        "zip",
    ),
    "census-states-2026": PublicFile(
        "U.S. Census 2026 state representative coordinates",
        "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_Gaz_state_national.zip",
        "zip",
    ),
    "census-ny-towns-2026": PublicFile(
        "U.S. Census 2026 New York county subdivisions",
        "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_gaz_cousubs_36.txt",
        "tsv",
    ),
    "census-ma-counties-2026": PublicFile(
        "U.S. Census 2026 Massachusetts counties",
        "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_gaz_counties_25.txt",
        "tsv",
    ),
}


@define(frozen=True)
class Acquisition:
    """
    Identify the bytes actually obtained in one download.

    Attributes:
        source (str): Key in the reviewed public-file catalog.
        url (str): Requested source URL.
        resolved_url (str): Final response URL after HTTP redirects.
        retrieved_at (str): Actual UTC retrieval timestamp.
        sha256 (str): SHA-256 digest of the retained bytes.
        bytes (int): Downloaded byte count.
        file (str): Repository-relative ignored cache path.
    """

    source: str
    url: str
    resolved_url: str
    retrieved_at: str
    sha256: str
    bytes: int
    file: str


def validate_payload(body: bytes, format: str) -> None:
    """
    Reject empty files, HTML challenges and incompatible data layouts.

    Args:
        body (bytes): Complete bounded response, left unchanged.
        format (str): Catalog format: pdf, xlsx, csv, zip or tsv.

    Returns:
        None: Structural checks passed; authenticity and record identity are not inferred.

    Raises:
        ValueError: Content is oversized, empty, malformed or an unexpected format.
    """
    if not body or len(body) > MAX_BYTES:
        raise ValueError("Public file is empty or exceeds the 25 MB limit")
    if format == "pdf":
        if not body.startswith(b"%PDF-") or b"%%EOF" not in body[-4096:]:
            raise ValueError("Expected a complete PDF, not a login/challenge page")
    elif format == "xlsx":
        try:
            with ZipFile(io.BytesIO(body)) as archive:
                if not {"[Content_Types].xml", "xl/workbook.xml"}.issubset(archive.namelist()):
                    raise ValueError("Expected an XLSX workbook container")
        except BadZipFile as error:
            raise ValueError("Expected an XLSX workbook, not a login/challenge page") from error
    elif format == "zip":
        try:
            with ZipFile(io.BytesIO(body)) as archive:
                entries = archive.infolist()
                if not entries or sum(entry.file_size for entry in entries) > 100_000_000:
                    raise ValueError("Public ZIP is empty or exceeds the unpacked size limit")
                if any(
                    Path(entry.filename).is_absolute()
                    or ".." in Path(entry.filename).parts
                    or "\\" in entry.filename
                    or ":" in entry.filename
                    for entry in entries
                ):
                    raise ValueError("Public ZIP contains an unsafe member path")
                if archive.testzip() is not None:
                    raise ValueError("Public ZIP failed its member checksum check")
        except BadZipFile as error:
            raise ValueError("Expected a ZIP dataset, not a login/challenge page") from error
    elif format == "tsv":
        text = body.decode("utf-8-sig")
        lines = text.splitlines()
        fields = {field.strip() for field in lines[0].split("\t")} if lines else set()
        if not {"GEOID", "NAME", "INTPTLAT", "INTPTLONG"} <= fields:
            raise ValueError("Expected a Census gazetteer header")
    elif format == "csv":
        # FHFA publishes this file without a header: state, year, quarter, index.
        rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))
        keys: set[tuple[str, str, str]] = set()
        if not rows:
            raise ValueError("FHFA CSV has no observations")
        for row in rows:
            if len(row) != 4 or len(row[0]) != 2 or not row[0].isalpha() or row[0] != row[0].upper():
                raise ValueError("Unexpected FHFA state CSV layout")
            value = float(row[3])
            key = (row[0], row[1], row[2])
            if (
                not 1900 <= int(row[1]) <= 2200
                or row[2] not in {"1", "2", "3", "4"}
                or not math.isfinite(value)
                or value <= 0
                or key in keys
            ):
                raise ValueError("Invalid or duplicate FHFA state observation")
            keys.add(key)
    else:
        raise ValueError("Unsupported public file format")


def download(source: PublicFile) -> tuple[bytes, str]:
    """
    Fetch a public file with bounded HTTP retries and response size.

    DNS, connection and timeout errors propagate without a negative-search claim.

    Args:
        source (PublicFile): Reviewed public download; no credentials or cookies are sent.

    Returns:
        tuple[bytes, str]: Validated response bytes and final response URL.

    Raises:
        HTTPError: Access failed or transient HTTP retries were exhausted.
        ValueError: Download fails the structural checks.
    """
    for attempt in range(3):
        try:
            request = Request(source.url, headers={"User-Agent": "Kinship-research/1.0"})
            with urlopen(request, timeout=45) as response:
                body = response.read(MAX_BYTES + 1)
                resolved = response.geturl()
            validate_payload(body, source.format)
            return body, resolved
        except HTTPError as error:
            if (
                error.code
                not in {HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.BAD_GATEWAY, HTTPStatus.SERVICE_UNAVAILABLE, HTTPStatus.GATEWAY_TIMEOUT}
                or attempt == 2
            ):
                raise
            delay = 2 ** (attempt + 1)
            requested = error.headers.get("Retry-After", "") if error.headers else ""
            # Do not disregard a date-form or long retry instruction.
            if requested:
                if not requested.isdigit() or int(requested) > 30:
                    raise
                delay = max(delay, int(requested))
            LOGGER.info("Transient public download failure; retrying in %d seconds", delay)
            time.sleep(delay)
    raise ValueError("Public download retries exhausted")


def retain(root: Path, key: str, body: bytes, resolved: str, timestamp: str) -> Acquisition:
    """
    Retain content-addressed bytes and an exclusive receipt in the ignored cache.

    Filesystem errors propagate; previous acquisitions are preserved.

    Args:
        root (Path): Existing repository root.
        key (str): Key in FILES.
        body (bytes): Downloaded bytes, validated again before writing.
        resolved (str): Final response URL.
        timestamp (str): Actual retrieval time, provided by the I/O boundary.

    Returns:
        Acquisition: Receipt pointing to the byte-for-byte retained artifact.

    Raises:
        ValueError: Content fails validation or an existing digest path is inconsistent.
    """
    source = FILES[key]
    validate_payload(body, source.format)
    digest = hashlib.sha256(body).hexdigest()
    folder = root / ".cache/research/downloads" / key / digest
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"source.{source.format}"
    try:
        with target.open("xb") as handle:
            handle.write(body)
    except FileExistsError:
        if target.read_bytes() != body:
            raise ValueError("Cached public-file bytes disagree with their digest") from None
    receipt = Acquisition(key, source.url, resolved, timestamp, digest, len(body), target.relative_to(root).as_posix())
    with (folder / f"receipt-{uuid4().hex}.json").open("x") as handle:
        json.dump(unstructure(receipt), handle, indent=2)
        handle.write("\n")
    LOGGER.info("Retained %s: %d bytes, SHA-256 %s", key, len(body), digest)
    return receipt


def command_acquire(args: argparse.Namespace) -> int:
    """
    List reviewed sources or explicitly download a bounded selected batch.

    Args:
        args (argparse.Namespace): Repository root, list flag and requested catalog keys.

    Returns:
        int: Zero after completing the requested operation.
    """
    if args.list:
        print(json.dumps({key: unstructure(value) for key, value in FILES.items()}, indent=2))
        return 0
    # Emit each completed receipt immediately so a later failure cannot hide it.
    for key in dict.fromkeys(args.source):
        LOGGER.info("Downloading public source %s", key)
        body, resolved = download(FILES[key])
        receipt = retain(getattr(args, "cache_root", None) or args.root, key, body, resolved, datetime.now(UTC).isoformat())
        print(json.dumps(unstructure(receipt)), flush=True)
    return 0


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Register public-file acquisition under the existing research command.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Parent command builder.

    Returns:
        None: Parser declarations only; no files or network are accessed.
    """
    parser = commands.add_parser("acquire", help="Download reviewed public guides or aggregate housing data with SHA-256 receipts")
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--list", action="store_true", help="Show the reviewed catalog without network or writes")
    selection.add_argument("--source", action="append", choices=tuple(FILES), help="Explicit download; repeat for a batch")
    parser.set_defaults(handler=command_acquire)
