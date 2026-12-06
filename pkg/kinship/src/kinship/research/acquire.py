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
import os
import tempfile
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from http import HTTPStatus
from pathlib import Path
from typing import IO, BinaryIO, Literal
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from attrs import define
from cattrs import unstructure

from kinship.research.limits import MAX_ARCHIVE_BYTES, MAX_TEXT_LINE_BYTES, STREAM_CHUNK_BYTES

LOGGER = logging.getLogger("kinship.research.acquire")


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


def _validate_stream(stream: BinaryIO, format: str) -> None:
    """
    Validate a seekable archive using bounded reads and format-specific invariants.

    Args:
        stream (BinaryIO): Caller-owned stream, left open with an unspecified position.
        format (str): Supported catalog format.

    Returns:
        None: Completes when signatures, containers and structured rows are valid.

    Raises:
        ValueError: Size, structure, member paths or data values violate the contract.
    """
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    if not 0 < size <= MAX_ARCHIVE_BYTES:
        raise ValueError("Expected a nonempty public file of at most 5 GiB")
    stream.seek(0)
    if format == "pdf":
        header = stream.read(5)
        stream.seek(max(0, size - 4096))
        if header != b"%PDF-" or b"%%EOF" not in stream.read(4096):
            raise ValueError("Expected a complete PDF, not a login/challenge page")
    elif format in {"xlsx", "zip"}:
        try:
            with ZipFile(stream) as archive:
                entries = archive.infolist()
                if not entries or len(entries) > 100_000 or sum(entry.file_size for entry in entries) > MAX_ARCHIVE_BYTES:
                    raise ValueError("Public ZIP is empty or exceeds the expanded archive bounds")
                if any(
                    Path(entry.filename).is_absolute()
                    or ".." in Path(entry.filename).parts
                    or "\\" in entry.filename
                    or ":" in entry.filename
                    for entry in entries
                ):
                    raise ValueError("Public ZIP contains an unsafe member path")
                if format == "xlsx" and not {"[Content_Types].xml", "xl/workbook.xml"}.issubset(archive.namelist()):
                    raise ValueError("Expected an XLSX workbook container")
                if archive.testzip() is not None:
                    raise ValueError("Public ZIP failed its member checksum check")
        except BadZipFile as error:
            raise ValueError("Expected a ZIP container, not a login/challenge page") from error
    elif format == "tsv":
        header = stream.readline(MAX_TEXT_LINE_BYTES + 1)
        if len(header) > MAX_TEXT_LINE_BYTES:
            raise ValueError("Gazetteer header exceeds the bounded text-line size")
        fields = {field.strip() for field in header.decode("utf-8-sig").split("\t")}
        if not {"GEOID", "NAME", "INTPTLAT", "INTPTLONG"} <= fields:
            raise ValueError("Expected a Census gazetteer header")
    elif format == "csv":
        # Decode one bounded line at a time; a malformed giant row must not turn
        # the archive allowance into an equally large in-memory string.
        def lines() -> Iterator[str]:
            """
            Yield bounded UTF-8 input lines while retaining the source stream.

            Yields:
                str: Next decoded line, with a possible first-line BOM removed.

            Raises:
                ValueError: A line exceeds the supported structured-text bound.
            """
            first = True
            while line := stream.readline(MAX_TEXT_LINE_BYTES + 1):
                if len(line) > MAX_TEXT_LINE_BYTES:
                    raise ValueError("CSV row exceeds the bounded text-line size")
                yield line.decode("utf-8-sig" if first else "utf-8")
                first = False

        keys: set[tuple[str, str, str]] = set()
        for row in csv.reader(lines()):
            if len(row) != 4 or len(row[0]) != 2 or not row[0].isascii() or not row[0].isalpha() or row[0] != row[0].upper():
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
        if not keys:
            raise ValueError("FHFA CSV has no observations")
    else:
        raise ValueError("Unsupported public file format")


def validate_payload(body: bytes, format: str) -> None:
    """
    Validate an already resident small payload through the streaming format contract.

    Invalid archives propagate ValueError from the shared stream validator.

    Args:
        body (bytes): Caller-owned response bytes.
        format (str): Supported catalog format.

    Returns:
        None: Uses the same format checks as file-backed acquisitions.
    """
    with io.BytesIO(body) as stream:
        _validate_stream(stream, format)


def validate_file(path: Path, format: str) -> None:
    """
    Validate a caller-owned archive without loading its complete contents.

    Invalid archives propagate ValueError from the shared stream validator.

    Args:
        path (Path): Existing archive file, preserved unchanged.
        format (str): Supported catalog format.

    Returns:
        None: Performs bounded signature, container and row checks.
    """
    with path.open("rb") as stream:
        _validate_stream(stream, format)


def _copy_stream(source: BinaryIO, destination: IO[bytes]) -> tuple[int, str]:
    """
    Copy at most the archive allowance while computing its actual content identity.

    Args:
        source (BinaryIO): Caller-owned readable stream at the intended starting point.
        destination (IO[bytes]): Caller-owned writable stream receiving bounded chunks.

    Returns:
        tuple[int, str]: Copied byte count and SHA-256 digest.

    Raises:
        ValueError: The input exceeds the archive allowance.
    """
    digest = hashlib.sha256()
    total = 0
    while chunk := source.read(min(STREAM_CHUNK_BYTES, MAX_ARCHIVE_BYTES - total + 1)):
        total += len(chunk)
        if total > MAX_ARCHIVE_BYTES:
            raise ValueError("Archive exceeds the 5 GiB limit")
        destination.write(chunk)
        digest.update(chunk)
    return total, digest.hexdigest()


def download(source: PublicFile, destination: Path) -> str:
    """
    Stream a reviewed public file into a caller-selected new staging path.

    DNS, connection and timeout errors propagate without a negative-search claim.
    The caller owns cleanup of its staging directory, including an interrupted file.

    Args:
        source (PublicFile): Reviewed public download; no credentials or cookies are sent.
        destination (Path): Nonexistent file in the caller's temporary directory.

    Returns:
        str: Final response URL after bounded streaming and structural validation.

    Raises:
        HTTPError: Access failed or transient HTTP retries were exhausted.
        ValueError: The file exceeds the allowance or fails structural checks.
    """
    for attempt in range(3):
        try:
            request = Request(source.url, headers={"User-Agent": "Kinship-research/1.0"})
            with urlopen(request, timeout=45) as response:
                length = response.headers.get("Content-Length", "")
                if length.isdigit() and int(length) > MAX_ARCHIVE_BYTES:
                    raise ValueError("Archive Content-Length exceeds 5 GiB")
                with destination.open("xb") as output:
                    size, _ = _copy_stream(response, output)
                resolved: object = response.geturl()
                if not isinstance(resolved, str):
                    raise ValueError("Public download returned an invalid destination URL")
            validate_file(destination, source.format)
            LOGGER.info("Downloaded and validated %d archive bytes", size)
            return resolved
        except HTTPError as error:
            if (
                error.code
                not in {HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.BAD_GATEWAY, HTTPStatus.SERVICE_UNAVAILABLE, HTTPStatus.GATEWAY_TIMEOUT}
                or attempt == 2
            ):
                raise
            delay = 2 ** (attempt + 1)
            requested = error.headers.get("Retry-After", "") if error.headers else ""
            if requested:
                if not requested.isdigit() or int(requested) > 30:
                    raise
                delay = max(delay, int(requested))
            LOGGER.info("Transient public download failure; retrying in %d seconds", delay)
            time.sleep(delay)
    raise ValueError("Public download retries exhausted")


def _retain_stream(root: Path, key: str, stream: BinaryIO, resolved: str, timestamp: str) -> Acquisition:
    """
    Publish a validated content-addressed file atomically and append its receipt.

    Args:
        root (Path): Workspace owning the ignored cache.
        key (str): Reviewed FILES key.
        stream (BinaryIO): Caller-owned seekable input, preserved and left open.
        resolved (str): Final public response URL.
        timestamp (str): Retrieval time supplied by the I/O boundary.

    Returns:
        Acquisition: Receipt for complete retained bytes.

    Raises:
        ValueError: Validation fails or an existing digest path is inconsistent.
    """
    source = FILES[key]
    _validate_stream(stream, source.format)
    cache = root / ".cache/research/downloads"
    cache.mkdir(parents=True, exist_ok=True)
    # Only a completed, synced and validated temporary file can become visible
    # under a content digest. Interrupted copies never masquerade as acquisitions.
    with tempfile.NamedTemporaryFile(dir=cache, prefix=".incoming-", delete=False) as output:
        temporary = Path(output.name)
        try:
            stream.seek(0)
            size, digest = _copy_stream(stream, output.file)
            output.flush()
            os.fsync(output.fileno())
            validate_file(temporary, source.format)
            folder = cache / key / digest
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / f"source.{source.format}"
            try:
                os.link(temporary, target)
            except FileExistsError:
                with target.open("rb") as retained:
                    if hashlib.file_digest(retained, "sha256").hexdigest() != digest:
                        raise ValueError("Cached public-file bytes disagree with their digest") from None
            receipt = Acquisition(key, source.url, resolved, timestamp, digest, size, target.relative_to(root).as_posix())
            with (folder / f"receipt-{uuid4().hex}.json").open("x", encoding="utf-8") as handle:
                json.dump(unstructure(receipt), handle, indent=2)
                handle.write("\n")
        finally:
            temporary.unlink(missing_ok=True)
    LOGGER.info("Retained %s: %d bytes, SHA-256 %s", key, size, digest)
    return receipt


def retain(root: Path, key: str, body: bytes, resolved: str, timestamp: str) -> Acquisition:
    """
    Retain an already resident payload through the same validated cache transaction.

    Validation failures and inconsistent cached bytes propagate ValueError.

    Args:
        root (Path): Existing repository root.
        key (str): Key in FILES.
        body (bytes): Caller-owned small payload, preserved.
        resolved (str): Final response URL.
        timestamp (str): Actual retrieval time supplied by the caller.

    Returns:
        Acquisition: Receipt for complete retained bytes.

    """
    with io.BytesIO(body) as stream:
        return _retain_stream(root, key, stream, resolved, timestamp)


def retain_file(root: Path, key: str, path: Path, resolved: str, timestamp: str) -> Acquisition:
    """
    Retain a staged archive through bounded reads without changing the source file.

    Validation failures and inconsistent cached bytes propagate ValueError.

    Args:
        root (Path): Existing repository root.
        key (str): Key in FILES.
        path (Path): Caller-owned staging file.
        resolved (str): Final response URL.
        timestamp (str): Actual retrieval time supplied by the caller.

    Returns:
        Acquisition: Receipt for complete retained bytes.

    """
    with path.open("rb") as stream:
        return _retain_stream(root, key, stream, resolved, timestamp)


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
        workspace = getattr(args, "cache_root", None) or args.root
        staging = workspace / ".cache/research/staging"
        staging.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=staging) as directory:
            path = Path(directory) / "download"
            resolved = download(FILES[key], path)
            receipt = retain_file(workspace, key, path, resolved, datetime.now(UTC).isoformat())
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
