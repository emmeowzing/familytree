"""
Query and atomically maintain reviewed occupational and service observations.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import logging
from pathlib import Path

from kinship.analysis.work import WORK_PATH, WorkRecord, load_work, summarize_work, validate_work
from kinship.domain.people import Profile
from kinship.exceptions import ContractError
from kinship.storage.json import write_json
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

LOGGER = logging.getLogger("kinship.research.work")


def command_list(args: argparse.Namespace) -> int:
    """
    Query a bounded selection while returning the current register digest.

    Args:
        args (argparse.Namespace): Root, person, kind, category, prefix and pagination.

    Returns:
        int: Zero after emitting read-only JSON.

    Raises:
        ContractError: Pagination is outside the supported bounds.
    """
    records = load_work(args.root)
    if args.offset < 0 or not 1 <= args.limit <= 500:
        raise ContractError("Use a nonnegative offset and a limit from 1 through 500")
    selected = tuple(
        row
        for row in records
        if (not args.person or row.person_id == args.person)
        and (not args.kind or row.kind == args.kind)
        and (not args.category or row.category == args.category)
        and (not args.prefix or row.id.startswith(args.prefix))
    )
    print(
        json.dumps(
            {
                "sha256": hashlib.sha256((args.root / WORK_PATH).read_bytes()).hexdigest(),
                "total": len(selected),
                "records": CONVERTER.unstructure(selected[args.offset : args.offset + args.limit]),
            },
            indent=2,
        )
    )
    LOGGER.info("Read %d observations; %d match", len(records), len(selected))
    return 0


def command_put(args: argparse.Namespace) -> int:
    """
    Preview or upsert a reviewed batch while preserving other observations.

    Args:
        args (argparse.Namespace): Root, cache owner, input, digest and apply flag.

    Returns:
        int: Zero after validation or an atomic locked replacement.

    Raises:
        ContractError: Evidence is invalid or the reviewed source changed.
    """
    updates = Codec(tuple[WorkRecord, ...]).read(args.input)
    validate_work(updates, args.root)
    path = args.root / WORK_PATH
    lock_path = args.cache_root / ".cache/research/work.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        before = path.read_bytes() if path.exists() else b""
        if args.apply and hashlib.sha256(before).hexdigest() != args.expected_digest:
            raise ContractError("Work register changed; inspect its digest before applying")
        merged = {row.id: row for row in load_work(args.root)} if before else {}
        merged.update((row.id, row) for row in updates)
        records = tuple(merged[key] for key in sorted(merged))
        validate_work(records, args.root)
        if args.apply:
            write_json(path, CONVERTER.unstructure(records))
    print(json.dumps({"apply": args.apply, "records": len(records)}, indent=2))
    LOGGER.info("%s %d work observations", "Saved" if args.apply else "Validated", len(records))
    return 0


def command_check(args: argparse.Namespace) -> int:
    """
    Validate the register and report coverage without asserting complete research.

    Args:
        args (argparse.Namespace): Resolved archive root.

    Returns:
        int: Zero after valid references and explicit coverage output.
    """
    records = load_work(args.root)
    profiles = Codec(tuple[Profile, ...]).read(args.root / "research/people.json")
    summary = summarize_work(records, profiles)
    print(json.dumps(CONVERTER.unstructure(summary), indent=2))
    LOGGER.info("Validated %d observations; research coverage remains explicit", len(records))
    return 0


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Compose read-only queries, validation and explicit register updates.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Parent registry.

    Returns:
        None: Adds the work command hierarchy with lazy invocation handlers.
    """
    group = commands.add_parser("work", help="Query and maintain sourced work and service observations")
    children = group.add_subparsers(dest="work_command", required=True)
    query = children.add_parser("list", help="Filter reviewed observations without searching the web")
    for selector in ("person", "kind", "category", "prefix"):
        query.add_argument(f"--{selector}")
    query.add_argument("--offset", type=int, default=0)
    query.add_argument("--limit", type=int, default=100)
    query.set_defaults(handler=command_list)
    put = children.add_parser("put", help="Preview or upsert a reviewed WorkRecord JSON array")
    put.add_argument("--input", type=Path, required=True)
    put.add_argument("--expected-digest", help="Inspected SHA-256; empty-byte digest for initial creation")
    put.add_argument("--apply", action="store_true")
    put.set_defaults(handler=command_put)
    children.add_parser("check", help="Validate evidence and report coverage").set_defaults(handler=command_check)
