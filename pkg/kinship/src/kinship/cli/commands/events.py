"""
Preview and append reviewed timeline events with citation and concurrency checks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

from kinship.research.inventory import inventory, source_urls
from kinship.storage.json import array, object_map, read_json, text, write_json

LOGGER = logging.getLogger("kinship.research")

__all__ = ["command_event"]


def command_event(args: argparse.Namespace) -> int:
    """
    Preview or append one reviewed life event with registered source references.

    Args:
        args (argparse.Namespace): Person ID, event file, root, and apply flag.

    Returns:
        int: Zero after a valid preview or idempotent update.

    Raises:
        ValueError: Person, citations, event shape, or concurrent state is invalid.
    """
    import fcntl

    known = {person.id for person in inventory(args.root)}
    if args.person not in known:
        raise ValueError("Unknown timeline person")
    event = object_map(read_json(args.input))
    if set(event) - {"date", "event", "status", "sources", "basis", "related"}:
        raise ValueError("Unknown timeline event fields")
    for key in ("date", "event", "status"):
        if not text(event.get(key)):
            raise ValueError(f"Missing event field: {key}")
    citations = [text(item) for item in array(event.get("sources"))]
    if not citations or not set(citations).issubset(source_urls(args.root)):
        raise ValueError("Reviewed events need registered source citations")
    if event["status"] not in {"recorded", "approximate", "inferred", "family-reported", "disputed"}:
        raise ValueError("Unsupported event evidence status")
    if not set(map(text, array(event.get("related", [])))).issubset(known):
        raise ValueError("Unknown related person")
    if event["status"] != "recorded" and not text(event.get("basis", "")):
        raise ValueError("Qualified evidence needs an explanatory basis")
    print(json.dumps({"person": args.person, "event": event, "apply": args.apply}, indent=2))
    if not args.apply:
        return 0
    path = args.root / "timelines.json"
    lock = getattr(args, "cache_root", None) or args.root
    lock = lock / ".cache/research/timeline.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        before = path.read_bytes()
        document = object_map(json.loads(before))
        events = array(document.get(args.person, []))
        if event not in events:
            events.append(event)
            document[args.person] = events
            if hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(before).digest():
                raise ValueError("Timelines changed concurrently; retry after review")
            write_json(path, document)
        fcntl.flock(handle, fcntl.LOCK_UN)
    LOGGER.info("Saved reviewed timeline event for %s", args.person)
    return 0
