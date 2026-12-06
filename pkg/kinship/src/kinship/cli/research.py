"""
Compose and dispatch the public research command interface.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from cattrs.errors import BaseValidationError

from kinship.storage.paths import bundled_root, data_root

if TYPE_CHECKING:
    from collections.abc import Sequence

from kinship.cli.commands.documents import command_render
from kinship.cli.commands.events import command_event
from kinship.cli.commands.inventory import command_frontier, command_inventory, command_plan
from kinship.cli.commands.search import command_record, command_scan, command_search

LOGGER = logging.getLogger("kinship.research")

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse once and dispatch explicit research operations.

    Args:
        argv (Sequence[str] | None): Arguments, or the current process arguments.

    Returns:
        int: Selected operation's exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Existing repository or flat archive; defaults to bundled reading data")
    parser.add_argument("--debug", action="store_true", help="Enable bounded diagnostic logs on stderr")
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inventory", help="Recursively list individuals, including couple members")
    inspect.add_argument("--start", help="Restrict traversal to this person's connected component")
    inspect.set_defaults(handler=command_inventory)
    frontier = commands.add_parser("frontier", help="Show research routes up to 25 relationship hops, without searching")
    frontier.add_argument("--start", default="tree-proband")
    frontier.add_argument("--max-depth", type=int, default=25)
    frontier.set_defaults(handler=command_frontier)
    plan = commands.add_parser("plan", help="Print search terms without network requests")
    plan.add_argument("--person", action="append")
    plan.set_defaults(handler=command_plan)
    search = commands.add_parser("search", help="Search the free Library of Congress newspaper collection")
    selection = search.add_mutually_exclusive_group(required=True)
    selection.add_argument("--person", action="append")
    selection.add_argument("--all", action="store_true")
    search.add_argument("--query", help="Override the name query for a selected person")
    search.add_argument("--max-pages", type=int, default=1)
    search.add_argument("--lccn", default="", help="Restrict to a Library of Congress newspaper control number")
    search.add_argument("--start-date", default="", help="Inclusive local filter on returned publication dates, YYYY-MM-DD")
    search.add_argument("--end-date", default="", help="Inclusive local filter on returned publication dates, YYYY-MM-DD")
    search.set_defaults(handler=command_search)
    scan = commands.add_parser("scan", help="Search downloaded PDF or UTF-8 text issues without network access")
    scan_selection = scan.add_mutually_exclusive_group(required=True)
    scan_selection.add_argument("--person", action="append")
    scan_selection.add_argument("--all", action="store_true")
    scan.add_argument("--manifest", type=Path, required=True)
    scan.add_argument("--max-pages", type=int, default=100)
    scan.set_defaults(handler=command_scan)
    record = commands.add_parser("record", help="Append reviewed external search receipts")
    record.add_argument("--input", type=Path, required=True)
    record.set_defaults(handler=command_record)
    render = commands.add_parser("render", help="Render every person's research and obituary status")
    render.add_argument("--check", action="store_true")
    render.set_defaults(handler=command_render)
    event = commands.add_parser("event", help="Preview or append a sourced, reviewed timeline event")
    event.add_argument("--person", required=True)
    event.add_argument("--input", type=Path, required=True)
    event.add_argument("--apply", action="store_true")
    event.set_defaults(handler=command_event)
    from kinship.analysis.geography import register_parser as register_geography
    from kinship.analysis.travel import register_parser
    from kinship.research.acquire import register_parser as register_acquire
    from kinship.research.lifetimes import register_parser as register_lifetimes
    from kinship.research.repositories import register_parser as register_repositories
    from kinship.research.work import register_parser as register_work
    from kinship.validation.contracts import register_parser as register_contracts

    register_acquire(commands)
    register_geography(commands)
    register_lifetimes(commands)
    register_repositories(commands)
    register_work(commands)
    register_contracts(commands)
    register_parser(commands)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting %s", args.command)
    try:
        explicit_root = args.root is not None
        args.cache_root = args.root.resolve() if explicit_root else None
        # Acquisition owns an output cache, not an archive. Its offline catalog
        # must remain usable before a dataset exists and never reads bundled data.
        if args.command != "acquire":
            args.root = data_root(args.root) if explicit_root else bundled_root()
        writes = (
            args.command in {"search", "scan", "record"}
            or (args.command == "event" and args.apply)
            or (args.command == "lifetimes" and args.lifetime_command == "record" and args.apply)
            or (args.command == "repositories" and args.repository_command == "put")
            or (args.command == "work" and args.work_command == "put")
            or (args.command == "repositories" and args.repository_command == "render" and not args.check)
            or (args.command == "render" and not args.check)
            or (args.command == "acquire" and not args.list)
            or (
                args.command == "contracts"
                and ((args.contract_command == "schema" and args.write) or (args.contract_command == "migrate" and args.apply))
            )
        )
        if writes and not explicit_root:
            LOGGER.error("Writing requires --root pointing to an editable checkout or archive")
            return 2
        result: int = args.handler(args)
    except (OSError, ValueError, KeyError, BaseValidationError) as error:
        LOGGER.error("%s: %s", type(error).__name__, error)
        return 2
    LOGGER.info("Finished %s with status %d", args.command, result)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
