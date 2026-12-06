"""
Validate JSON boundaries and atomically replace owned documents.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

__all__ = ["read_json", "object_map", "array", "text", "write_json"]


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
