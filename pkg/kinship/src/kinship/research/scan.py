"""
Extract bounded local newspaper text and locate names without assigning identities.

PDF extraction uses Poppler's pdftotext. Image-only pages are explicit gaps;
this module does not run OCR, download files or modify caller-owned sources.
"""

from __future__ import annotations

import codecs
import logging
import re
import subprocess
import tempfile
import unicodedata
from typing import TYPE_CHECKING, BinaryIO

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

from kinship.research.limits import MAX_ARCHIVE_BYTES, MAX_EXTRACTED_TEXT_BYTES, STREAM_CHUNK_BYTES

LOGGER = logging.getLogger("kinship.research.scan")


def _read_pages(stream: BinaryIO, max_pages: int) -> tuple[list[str], bool]:
    """
    Read page-delimited UTF-8 incrementally with a separate resident-text bound.

    Args:
        stream (BinaryIO): Caller-owned binary stream at its start.
        max_pages (int): Positive number of pages to retain.

    Returns:
        tuple[list[str], bool]: Retained pages and whether later pages were observed.

    Raises:
        ValueError: The inspected text exceeds the memory bound or is invalid UTF-8.
    """
    decoder = codecs.getincrementaldecoder("utf-8")()
    pages: list[str] = []
    fragments: list[str] = []
    inspected_bytes = 0
    while True:
        chunk = stream.read(min(STREAM_CHUNK_BYTES, MAX_EXTRACTED_TEXT_BYTES - inspected_bytes + 1))
        inspected_bytes += len(chunk)
        if inspected_bytes > MAX_EXTRACTED_TEXT_BYTES:
            raise ValueError("Inspected page text exceeds 50 MiB; reduce the page range or split the text source")
        text = decoder.decode(chunk, final=not chunk)
        parts = text.split("\f")
        for index, part in enumerate(parts):
            fragments.append(part)
            if len(pages) == max_pages and part.strip():
                return pages, True
            if index < len(parts) - 1:
                pages.append("".join(fragments))
                fragments = []
                if len(pages) > max_pages:
                    return pages[:max_pages], True
        if not chunk:
            break
    final = "".join(fragments)
    if final.strip() or not pages:
        pages.append(final)
    return pages[:max_pages], len(pages) > max_pages


def extract_pages(path: Path, max_pages: int) -> tuple[list[str], bool]:
    """
    Inspect bounded text pages from an archive of at most 5 GiB.

    PDF output is spooled to temporary disk and removed on success or failure.
    At most 50 MiB of inspected UTF-8 text is retained; uninspected later text
    is not validated. Filesystem errors propagate without modifying the input.

    Args:
        path (Path): Local PDF or UTF-8 text file.
        max_pages (int): Maximum number of pages returned, from 1 through 500.

    Returns:
        tuple[list[str], bool]: Extracted pages and whether later pages were omitted.

    Raises:
        ValueError: Input is unsupported, too large, invalid or fails extraction.
    """
    if not 1 <= max_pages <= 500:
        raise ValueError("Invalid extraction page bound")
    if not path.is_file() or path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("Expected a regular archive file of at most 5 GiB")
    LOGGER.info("Inspecting up to %d pages from a %s archive", max_pages, path.suffix.lower())
    if path.suffix.lower() == ".txt":
        with path.open("rb") as stream:
            result = _read_pages(stream, max_pages)
    elif path.suffix.lower() == ".pdf":
        # One extra page reveals truncation. Disk-backed child output avoids
        # capture_output allocating an entire large extraction in memory.
        with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
            try:
                subprocess.run(
                    ["pdftotext", "-layout", "-f", "1", "-l", str(max_pages + 1), str(path), "-"],
                    stdout=output,
                    stderr=errors,
                    check=True,
                    timeout=30,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                raise ValueError("PDF text extraction failed or timed out") from error
            output.seek(0)
            result = _read_pages(output, max_pages)
    else:
        raise ValueError("Only PDF and UTF-8 text inputs are supported")
    LOGGER.info("Inspected %d pages; later pages omitted: %s", len(result[0]), result[1])
    return result


def matching_pages(pages: Sequence[str], names: Sequence[str]) -> list[int]:
    """
    Return one-based page numbers containing a normalized full name or alias.

    Args:
        pages (Sequence[str]): Extracted page text, never modified.
        names (Sequence[str]): Explicit historical names and reviewed aliases.

    Returns:
        list[int]: Ordered unique page numbers; matches are leads, not identity proof.
    """
    expressions = [
        re.compile(r"(?<!\w)" + re.escape(" ".join(unicodedata.normalize("NFKC", name).casefold().split())) + r"(?!\w)")
        for name in names
        if name.strip()
    ]
    return [
        number
        for number, page in enumerate(pages, 1)
        if any(expression.search(" ".join(unicodedata.normalize("NFKC", page).casefold().split())) for expression in expressions)
    ]
