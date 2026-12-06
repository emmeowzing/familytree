"""
Validate and retain append-only research receipts under an exclusive writer lock.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from kinship.storage.paths import data_root
from kinship.storage.serialization import CONVERTER

if TYPE_CHECKING:
    pass

from kinship.research.inventory import inventory
from kinship.research.models import Attempt

LOGGER = logging.getLogger("kinship.research")

__all__ = ["validate_attempt", "append_attempt", "load_attempts"]


def validate_attempt(known: set[str], attempt: Attempt) -> None:
    """
    Check receipt references and semantic bounds without changing stored evidence.

    Args:
        known (set[str]): Current inventory's person identifiers.
        attempt (Attempt): Actual search evidence.

    Returns:
        None: Completes when the receipt is coherent.

    Raises:
        ValueError: An unknown person or incomplete search receipt is supplied.
    """
    if (
        not attempt.person_ids
        or not set(attempt.person_ids).issubset(known)
        or not attempt.queries
        or not all(attempt.queries)
        or not attempt.provider
        or not attempt.scope
        or not attempt.observed_at
        or attempt.pages < 0
    ):
        raise ValueError("Receipt needs known people, actual queries, time, and search scope")
    datetime.fromisoformat(attempt.observed_at.replace("Z", "+00:00"))
    if any(not hit.url.startswith("https://") for hit in attempt.hits):
        raise ValueError("Search receipts need public HTTPS citations")


def append_attempt(root: Path, attempt: Attempt) -> None:
    """
    Append a validated receipt under an exclusive file lock.

    Args:
        root (Path): Archive root.
        attempt (Attempt): Actual search evidence.

    Returns:
        None: Appends one JSON line unless the identical receipt already exists.
    """
    import fcntl

    validate_attempt({person.id for person in inventory(root)}, attempt)
    path = root / "research/searches.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(CONVERTER.unstructure(attempt), ensure_ascii=False, sort_keys=True)
    with path.open("a+", encoding="utf-8") as output:
        fcntl.flock(output, fcntl.LOCK_EX)
        output.seek(0)
        if payload not in output.read().splitlines():
            output.write(payload + "\n")
            output.flush()
        fcntl.flock(output, fcntl.LOCK_UN)
    LOGGER.info("Recorded %s search for %d people: %s", attempt.provider, len(attempt.person_ids), attempt.outcome)


def load_attempts(root: Path) -> list[Attempt]:
    """
    Read retained receipts without issuing a search or refreshing their dates.

    Args:
        root (Path): Archive root.

    Returns:
        list[Attempt]: Validated receipts in append order.
    """
    root = data_root(root)
    path = root / "research/searches.jsonl"
    if not path.exists():
        return []
    attempts = [CONVERTER.structure(json.loads(line), Attempt) for line in path.read_text().splitlines() if line.strip()]
    known = {person.id for person in inventory(root)}
    for attempt in attempts:
        validate_attempt(known, attempt)
    return attempts
