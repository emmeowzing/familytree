"""
Dispatch bounded searches, local scans and reviewed receipt imports.
"""

from __future__ import annotations

import argparse
import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from kinship.research.scan import extract_pages, matching_pages
from kinship.storage.serialization import CONVERTER

if TYPE_CHECKING:
    pass

from kinship.research.inventory import inventory, profiles
from kinship.research.journal import append_attempt, validate_attempt
from kinship.research.models import Attempt, Hit
from kinship.research.search import search_loc
from kinship.storage.json import array, object_map, read_json, text

LOGGER = logging.getLogger("kinship.research")

__all__ = ["command_search", "command_scan", "command_record"]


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

    Conversion and semantic validation failures propagate before any receipt is
    appended. Storage failures propagate from the ordinary journal writer.
    """
    attempts = CONVERTER.structure(read_json(args.input), list[Attempt])
    known = {person.id for person in inventory(args.root)}

    # Reject the complete reviewed batch before the first durable journal write.
    for attempt in attempts:
        validate_attempt(known, attempt)
    for attempt in attempts:
        append_attempt(args.root, attempt)
    return 0
