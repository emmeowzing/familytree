"""
Extract bounded local newspaper text and locate names without assigning identities.

PDF extraction uses Poppler's pdftotext. Image-only pages are explicit gaps;
this module does not run OCR, download files or modify caller-owned sources.
"""

from __future__ import annotations

import re
import subprocess
import unicodedata
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

MAX_FILE_BYTES = 50_000_000


def extract_pages(path: Path, max_pages: int) -> tuple[list[str], bool]:
    """
    Extract UTF-8 text pages under explicit size, page and execution bounds.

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
    if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("Expected a regular archive file of at most 50 MB")
    if path.suffix.lower() == ".txt":
        content = path.read_text(encoding="utf-8")
    elif path.suffix.lower() == ".pdf":
        # One extra page reveals truncation without extracting an entire large volume.
        try:
            result = subprocess.run(
                ["pdftotext", "-layout", "-f", "1", "-l", str(max_pages + 1), str(path), "-"],
                capture_output=True,
                check=True,
                timeout=30,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            raise ValueError("PDF text extraction failed or timed out") from error
        content = result.stdout.decode("utf-8")
    else:
        raise ValueError("Only PDF and UTF-8 text inputs are supported")
    pages = content.split("\f")
    if len(pages) > 1 and not pages[-1].strip():
        pages.pop()
    return pages[:max_pages], len(pages) > max_pages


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
