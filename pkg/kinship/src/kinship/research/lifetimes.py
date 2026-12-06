"""
Inspect lifetime coverage and apply reviewed, source-bound endpoint records.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import logging
from pathlib import Path
from typing import Literal

from attrs import frozen

from kinship.domain.events import Lifespan
from kinship.exceptions import ContractError
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER
from kinship.validation.contracts import load_contract

__all__ = ["LifetimeRow", "coverage_rows", "register_parser"]

LOGGER = logging.getLogger("kinship.research.lifetimes")
REGISTER = Path("studies/lifetimes/lifespans.json")


@frozen
class LifetimeRow:
    """
    Describe supported endpoints separately from research and privacy limits.

    Attributes:
        person_id (str): Stable independent identity.
        name (str): Reviewed name, including identity qualifications.
        status (Literal["both-endpoints", "partial", "undated", "scope-limited"]): Current coverage category.
        birth (tuple[int, int] | None): Inclusive birth-year envelope.
        death (tuple[int, int] | None): Inclusive death-year envelope.
        sources (tuple[str, ...]): Registered citations for the lifetime entry.
        observed_years (tuple[int, ...]): Supported observations, not inferred endpoints.
        note (str): Precision, conflict and identity qualifications.
        next_steps (tuple[str, ...]): Existing person-specific follow-up instructions.
    """

    person_id: str
    name: str
    status: Literal["both-endpoints", "partial", "undated", "scope-limited"]
    birth: tuple[int, int] | None
    death: tuple[int, int] | None
    sources: tuple[str, ...]
    observed_years: tuple[int, ...]
    note: str
    next_steps: tuple[str, ...]


def coverage_rows(root: Path) -> tuple[LifetimeRow, ...]:
    """
    Read every person and classify retained dates without external lookups.

    Args:
        root (Path): Existing archive or checkout.

    Returns:
        tuple[LifetimeRow, ...]: Stable person-ID ordering, including restricted and disconnected records.

    Contract and filesystem diagnostics propagate from the archive loader.
    """
    rows = []
    for record in load_contract(root).people:
        span = record.lifespan or Lifespan([])
        birth, death = span.endpoint("birth"), span.endpoint("death")
        status: Literal["both-endpoints", "partial", "undated", "scope-limited"] = "undated"
        if birth is not None and death is not None:
            status = "both-endpoints"
        elif birth is not None or death is not None or span.observed_years:
            status = "partial"
        if not record.research.search_allowed:
            status = "scope-limited"
        rows.append(
            LifetimeRow(
                record.person.id,
                record.person.name,
                status,
                birth,
                death,
                tuple(span.sources),
                tuple(span.observed_years),
                span.note or record.research.reason,
                record.research.next_steps,
            )
        )
    return tuple(sorted(rows, key=lambda row: row.person_id))


def command_audit(args: argparse.Namespace) -> int:
    """
    Print complete coverage counts and a filtered view of the retained records.

    Args:
        args (argparse.Namespace): Archive root, person selectors and gap-only flag.

    Returns:
        int: Zero after read-only inspection.

    Raises:
        ContractError: A requested person is absent from the archive.
    """
    rows = coverage_rows(args.root)
    selected = set(args.person or ())
    if selected - {row.person_id for row in rows}:
        raise ContractError("Unknown lifetime person selector")
    counts = {status: sum(row.status == status for row in rows) for status in sorted({row.status for row in rows})}
    visible = tuple(
        row for row in rows if (not selected or row.person_id in selected) and (not args.gaps or row.status in {"partial", "undated"})
    )
    digest = hashlib.sha256((args.root / REGISTER).read_bytes()).hexdigest()
    print(json.dumps({"people": len(rows), "counts": counts, "sha256": digest, "rows": CONVERTER.unstructure(visible)}, indent=2))
    LOGGER.info("Inspected %d lifetime records; returning %d selected rows", len(rows), len(visible))
    return 0


def command_record(args: argparse.Namespace) -> int:
    """
    Validate a reviewed replacement batch and optionally atomically install it.

    Args:
        args (argparse.Namespace): Explicit root, input file, expected digest and apply flag.

    Returns:
        int: Zero after a validated preview or durable update.

    Raises:
        ContractError: A subject, citation, permission or concurrent source revision is invalid.
    """
    from kinship.research.inventory import source_urls
    from kinship.storage.json import object_map, read_json, write_json

    updates = object_map(read_json(args.input))
    reviewed = Codec(dict[str, Lifespan]).decode(updates)
    people = {record.person.id: record for record in load_contract(args.root).people}
    if not reviewed or set(reviewed) - set(people):
        raise ContractError("Lifetime updates require known, explicitly selected people")
    citations = set(source_urls(args.root))
    for person_id, span in reviewed.items():
        span.bounds(citations)
        previous = people[person_id].lifespan or Lifespan([])
        # New chronology for restricted people requires a separate scope decision.
        if not people[person_id].research.search_allowed and (
            span.endpoint("birth") != previous.endpoint("birth")
            or span.endpoint("death") != previous.endpoint("death")
            or span.observed_years != previous.observed_years
        ):
            raise ContractError("A name-only research scope does not authorize new lifespan dates")

    path = args.root / REGISTER
    if not args.apply:
        print(json.dumps({"apply": False, "people": sorted(reviewed)}, indent=2))
        LOGGER.info("Validated %d reviewed lifetime replacements", len(reviewed))
        return 0
    if not args.expected_digest:
        raise ContractError("Applying lifetime records requires --expected-digest from a reviewed audit")
    lock_path = args.cache_root / ".cache/research/lifetimes.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        before = path.read_bytes()
        if hashlib.sha256(before).hexdigest() != args.expected_digest:
            raise ContractError("Lifetime register changed; inspect the new revision before retrying")
        document = object_map(json.loads(before))
        document.update(updates)
        write_json(path, document)
    print(json.dumps({"apply": True, "people": sorted(reviewed), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}, indent=2))
    LOGGER.info("Saved %d reviewed lifetime replacements", len(reviewed))
    return 0


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Add lifetime inspection and explicit reviewed updates to the existing CLI.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Owning research parser registry.

    Returns:
        None: Registers required subcommands and their handlers.
    """
    group = commands.add_parser("lifetimes", help="Inspect lifetime gaps and record reviewed endpoint evidence")
    children = group.add_subparsers(dest="lifetime_command", required=True)
    audit = children.add_parser("audit", help="Print all lifetime coverage, with optional person and gap filters")
    audit.add_argument("--person", action="append", help="Stable person ID; repeat to select several")
    audit.add_argument("--gaps", action="store_true", help="Return incomplete historical records only; counts still cover everyone")
    audit.set_defaults(handler=command_audit)
    record = children.add_parser("record", help="Preview or apply a JSON map of reviewed complete person entries")
    record.add_argument("--input", type=Path, required=True)
    record.add_argument("--expected-digest", help="SHA-256 of the register inspected before preparing this batch")
    record.add_argument("--apply", action="store_true")
    record.set_defaults(handler=command_record)
