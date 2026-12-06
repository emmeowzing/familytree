"""
Resolve the complete person inventory, research routes, profiles and source register.
"""

from __future__ import annotations

import re
from collections import deque
from pathlib import Path
from typing import TYPE_CHECKING

from kinship.domain.people import Person, Profile
from kinship.graph.topology import load_topology
from kinship.storage.paths import data_root
from kinship.storage.schema import Codec

if TYPE_CHECKING:
    pass

__all__ = ["inventory_graph", "research_routes", "inventory", "profiles", "source_urls"]


def inventory_graph(root: Path) -> tuple[dict[str, Person], dict[str, set[str]]]:
    """
    Expand household and research links into a person-level navigation graph.

    The topology loader rejects duplicate IDs, unknown relationship types and
    dangling references before navigation is projected.

    Args:
        root (Path): Existing archive root.

    Returns:
        tuple[dict[str, Person], dict[str, set[str]]]: People and undirected research neighbors.

    """
    topology = load_topology(root)
    return {person.id: person for person in topology.people}, topology.neighbors()


def research_routes(adjacent: dict[str, set[str]], start: str, max_depth: int) -> dict[str, list[str]]:
    """
    Find one shortest research route per reachable person, preserving cycles safely.

    Args:
        adjacent (dict[str, set[str]]): Explicit undirected neighbors, unchanged by this function.
        start (str): Known starting person.
        max_depth (int): Maximum number of relationship hops, from zero to 25.

    Returns:
        dict[str, list[str]]: Stable shortest routes including the starting person.

    Raises:
        ValueError: The start, graph endpoints, or depth are invalid.
    """
    if start not in adjacent:
        raise ValueError(f"Unknown person: {start}")
    if not 0 <= max_depth <= 25:
        raise ValueError("max-depth must be between 0 and 25")
    if any(not neighbors.issubset(adjacent) for neighbors in adjacent.values()):
        raise ValueError("Dangling research relationship")
    routes = {start: [start]}
    pending = deque([start])
    while pending:
        current = pending.popleft()
        if len(routes[current]) - 1 >= max_depth:
            continue
        for neighbor in sorted(adjacent[current]):
            if neighbor not in routes:
                routes[neighbor] = [*routes[current], neighbor]
                pending.append(neighbor)
    return routes


def inventory(root: Path, start: str | None = None) -> list[Person]:
    """
    Traverse connected relatives once, expanding couples into individuals.

    Args:
        root (Path): Existing archive root.
        start (str | None): Optional person restricting traversal to its component.

    Returns:
        list[Person]: Deterministically ordered people, including unlinked leads by default.

    Raises:
        ValueError: IDs are duplicated, relationships dangle, or start is unknown.
    """
    people, adjacent = inventory_graph(root)
    if start is not None and start not in people:
        raise ValueError(f"Unknown person: {start}")
    pending = deque([start] if start else sorted(people))
    visited: set[str] = set()
    result: list[Person] = []
    while pending:
        person_id = pending.popleft()
        if person_id in visited:
            continue
        visited.add(person_id)
        result.append(people[person_id])
        pending.extend(sorted(adjacent[person_id] - visited))
    return result


def profiles(root: Path) -> dict[str, Profile]:
    """
    Load reviewed per-person search and obituary metadata.

    Args:
        root (Path): Archive root.

    Returns:
        dict[str, Profile]: Records indexed by stable person ID.

    Raises:
        ValueError: Coverage, IDs, source references, or obituary status are inconsistent.
    """
    root = data_root(root)
    rows = Codec(tuple[Profile, ...]).read(root / "research/people.json")
    result = {row.person_id: row for row in rows}
    expected = {person.id for person in inventory(root)}
    if len(result) != len(rows) or set(result) != expected:
        raise ValueError("Research profiles must cover every person exactly once")
    registered = source_urls(root)
    for row in rows:
        if not set(row.sources).issubset(registered):
            raise ValueError(f"Unregistered summary source: {row.person_id}")
        if not row.search_allowed and not row.reason:
            raise ValueError(f"Restricted search requires a reason: {row.person_id}")
        matched = [item for item in row.obituaries if item.status == "matched"]
        if (row.obituary_status == "matched") != bool(matched):
            raise ValueError(f"Obituary status and evidence disagree: {row.person_id}")
        for item in row.obituaries:
            if not item.match or not item.url.startswith("https://"):
                raise ValueError(f"Obituary needs a public citation and identity assessment: {row.person_id}")
            if item.source_id and item.source_id not in registered:
                raise ValueError(f"Unregistered obituary source: {item.source_id}")
    return result


def source_urls(root: Path) -> dict[str, str]:
    """
    Read the canonical source register used by the timeline renderer.

    Args:
        root (Path): Archive root.

    Returns:
        dict[str, str]: Source IDs and primary public URLs.
    """
    root = data_root(root)
    return dict(re.findall(r"^\| (S\d+) \| \[[^\]]+\]\(([^)]+)\)", (root / "sources/README.md").read_text(), re.M))
