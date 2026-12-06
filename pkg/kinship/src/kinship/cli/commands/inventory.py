"""
Dispatch read-only person inventories, research routes and proposed search terms.
"""

from __future__ import annotations

import argparse
import json
import logging
from typing import TYPE_CHECKING

from kinship.storage.serialization import CONVERTER

if TYPE_CHECKING:
    pass

from kinship.research.inventory import inventory, inventory_graph, profiles, research_routes

LOGGER = logging.getLogger("kinship.research")

__all__ = ["command_inventory", "command_frontier", "command_plan"]


def command_inventory(args: argparse.Namespace) -> int:
    """
    Print recursively discovered people without side effects.

    Args:
        args (argparse.Namespace): Validated CLI arguments.

    Returns:
        int: Zero after emitting structured inventory.
    """
    print(json.dumps(CONVERTER.unstructure(inventory(args.root, args.start)), indent=2))
    return 0


def command_frontier(args: argparse.Namespace) -> int:
    """
    Emit bounded research routes and unresolved records without contacting archives.

    Args:
        args (argparse.Namespace): Root, starting person and maximum relationship depth.

    Returns:
        int: Zero after writing the route inventory to stdout.
    """
    people, adjacent = inventory_graph(args.root)
    records = profiles(args.root)
    routes = research_routes(adjacent, args.start, args.max_depth)
    result = []
    for person_id in sorted(people):
        row = records[person_id]
        route = routes.get(person_id)
        result.append(
            {
                "person_id": person_id,
                "route": route,
                "hops": len(route) - 1 if route is not None else None,
                "scope": "within-depth" if route is not None else "outside-depth-or-unlinked",
                "search_allowed": row.search_allowed,
                "evidence_status": people[person_id].status,
                "breadcrumb": row.breadcrumb or row.summary,
                "next_steps": row.next_steps,
                "exhausted": False,
            }
        )
    print(json.dumps({"start": args.start, "max_depth": args.max_depth, "people": result}, indent=2))
    LOGGER.info("Mapped %d reachable people; %d outside the selected depth/component", len(routes), len(people) - len(routes))
    return 0


def command_plan(args: argparse.Namespace) -> int:
    """
    Print reproducible search queries without submitting them.

    Args:
        args (argparse.Namespace): Validated CLI arguments.

    Returns:
        int: Zero after emitting the plan.

    Raises:
        ValueError: A selected person is absent from the inventory.
    """
    records = profiles(args.root)
    if args.person and not set(args.person).issubset(records):
        raise ValueError("Unknown person selector")
    result = []
    for person in inventory(args.root):
        if args.person and person.id not in args.person:
            continue
        row = records[person.id]
        result.append(
            {
                "person_id": person.id,
                "allowed": row.search_allowed,
                "reason": row.reason,
                "queries": [f'"{name}"' for name in [person.name, *row.aliases]],
                "places": row.places,
                "obituary_status": row.obituary_status,
                "next_steps": row.next_steps,
            }
        )
    print(json.dumps(result, indent=2))
    return 0
