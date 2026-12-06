"""
Keep archive-file allowances separate from in-memory search and extraction bounds.
"""

from __future__ import annotations

MAX_ARCHIVE_BYTES = 5 * 1024**3
STREAM_CHUNK_BYTES = 1024**2
MAX_EXTRACTED_TEXT_BYTES = 50 * 1024**2
MAX_TEXT_LINE_BYTES = 1024**2

__all__ = ["MAX_ARCHIVE_BYTES", "STREAM_CHUNK_BYTES", "MAX_EXTRACTED_TEXT_BYTES", "MAX_TEXT_LINE_BYTES"]
