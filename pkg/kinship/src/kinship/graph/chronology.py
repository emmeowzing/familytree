"""
Arrange dated household occurrences in calendar bands without supplying missing dates.
"""

from __future__ import annotations

import heapq
from collections.abc import Mapping, Sequence
from math import floor, isfinite

from attrs import frozen

from kinship.graph.layers import layout_layers
from kinship.graph.partnerships import PartnerBlock

__all__ = ["DEFAULT_TIME_BAND_YEARS", "ChronologyConflict", "ChronologyLayout", "chronological_rows"]

DEFAULT_TIME_BAND_YEARS = 25


@frozen
class ChronologyConflict:
    """
    Retain an ordering constraint that cannot govern the displayed chronology.

    Attributes:
        parent (str): Original source-side occurrence.
        child (str): Original destination occurrence.
        reason (str): Why the edge remains visible without controlling row order.
    """

    parent: str
    child: str
    reason: str


@frozen
class ChronologyLayout:
    """
    Separate source dates, relationship-based placement and final display rows.

    Attributes:
        levels (dict[str, int]): Calendar-band and dependency stages before width balancing.
        rows (dict[str, int]): Final display row, increasing from earlier to later.
        bands (dict[str, int | None]): Placement band start, or None for the undated appendix.
        undated (tuple[str, ...]): Occurrences without their own supported calendar anchor.
        conflicts (tuple[ChronologyConflict, ...]): Retained cycle or chronological contradictions.
    """

    levels: dict[str, int]
    rows: dict[str, int]
    bands: dict[str, int | None]
    undated: tuple[str, ...]
    conflicts: tuple[ChronologyConflict, ...]


def chronological_rows(
    anchors: Mapping[str, float | None],
    dependencies: Sequence[tuple[str, str]],
    partners: tuple[PartnerBlock, ...],
    weights: Mapping[str, float],
    lenience: int = 1,
    band_years: int = DEFAULT_TIME_BAND_YEARS,
) -> ChronologyLayout:
    """
    Place complete occurrences by calendar bands and explicit relationship order.

    Unknown dates stay unknown. Their placement uses the latest displayed parent
    band, or the earliest reachable dated descendant when no parent is placed.
    Components without any dated anchor follow in an explicitly undated appendix.
    Conflicting edges remain evidence, but cannot override a recorded date.

    Args:
        anchors (Mapping[str, float | None]): Supported date coordinates; None never means a guessed year.
        dependencies (Sequence[tuple[str, str]]): Parent-to-child or same-person continuation ordering.
        partners (tuple[PartnerBlock, ...]): Disjoint occurrence groups with adjacent members and one junction.
        weights (Mapping[str, float]): Positive finite widths for every occurrence.
        lenience (int): Extra rows allowed within one calendar/dependency stage, from zero through four.
        band_years (int): Calendar band size, from one through fifty years.

    Returns:
        ChronologyLayout: New placement dictionaries and explicit undated/conflict coverage.

    Raises:
        ValueError: Inputs have missing endpoints, invalid dates, overlapping groups or invalid controls.
    """
    if type(band_years) is not int or not 1 <= band_years <= 50:
        raise ValueError("Calendar bands must contain 1-50 years")
    if (
        set(anchors) != set(weights)
        or any(value is not None and (not isfinite(value) or not 1400 <= value < 2101) for value in anchors.values())
        or any(left not in anchors or right not in anchors for left, right in dependencies)
    ):
        raise ValueError("Chronology requires complete endpoints and finite supported calendar anchors")

    # A dated household occurrence is one indivisible unit. Separate occurrences
    # of the same person belong to different units and may occupy different bands.
    owner = {node: node for node in anchors}
    grouped: set[str] = set()
    for block in partners:
        members = set(block.sequence)
        if (
            not members
            or len(members) != len(block.sequence)
            or members & grouped
            or not members <= anchors.keys()
            or len({anchors[node] for node in members}) != 1
        ):
            raise ValueError("Chronological partner occurrences must be disjoint with one shared anchor")
        identity = min(members)
        owner.update((node, identity) for node in members)
        grouped.update(members)
    units = set(owner.values())
    dates = {unit: anchors[unit] for unit in units}
    edges = sorted({(owner[left], owner[right]) for left, right in dependencies if owner[left] != owner[right]})
    predecessors: dict[str, set[str]] = {unit: set() for unit in units}
    successors: dict[str, set[str]] = {unit: set() for unit in units}
    conflicts: list[ChronologyConflict] = []
    for left, right in edges:
        before, after = dates[left], dates[right]
        if before is not None and after is not None and floor(before / band_years) > floor(after / band_years):
            conflicts.append(ChronologyConflict(left, right, "Recorded date bands contradict the proposed ordering"))
            continue
        predecessors[right].add(left)
        successors[left].add(right)

    # Stable cycle cuts affect layout constraints only. Their source lines and
    # identities remain in the caller's graph and in the conflict receipt.
    remaining = {node: set(parents) for node, parents in predecessors.items()}
    ready = [node for node in units if not remaining[node]]
    heapq.heapify(ready)
    order: list[str] = []
    visited: set[str] = set()
    while len(order) < len(units):
        if not ready:
            node = min(units - visited)
            for parent in sorted(remaining[node]):
                conflicts.append(ChronologyConflict(parent, node, "Relationship cycle retained without this ordering constraint"))
                predecessors[node].remove(parent)
                successors[parent].remove(node)
            remaining[node].clear()
            heapq.heappush(ready, node)
        node = heapq.heappop(ready)
        order.append(node)
        visited.add(node)
        for child in sorted(successors[node]):
            remaining[child].discard(node)
            if not remaining[child]:
                heapq.heappush(ready, child)

    # Descendant bounds help place an undated ancestor beside its evidence.
    # These coordinates are explicitly placement metadata, never source dates.
    future: dict[str, int | None] = {}
    for node in reversed(order):
        date = dates[node]
        possible = [future[child] for child in successors[node] if future[child] is not None]
        own = floor(date / band_years) * band_years if date is not None else None
        future[node] = own if own is not None else min((value for value in possible if value is not None), default=None)
    bands: dict[str, int | None] = {}
    depths: dict[str, int] = {}
    band: int | None
    for node in order:
        date = dates[node]
        dated_parents = [bands[parent] for parent in predecessors[node] if bands[parent] is not None]
        if date is not None:
            band = floor(date / band_years) * band_years
        else:
            band = max((value for value in dated_parents if value is not None), default=future[node])
        bands[node] = band
        usable = []
        for parent in sorted(predecessors[node]):
            parent_band = bands[parent]
            if band is not None and parent_band is not None and parent_band > band:
                conflicts.append(ChronologyConflict(parent, node, "Undated placement cannot override a descendant's recorded date band"))
            else:
                usable.append(parent)
        depths[node] = max((depths[parent] + 1 for parent in usable if bands[parent] == band), default=0)

    stages = sorted({(bands[node], depths[node]) for node in units}, key=lambda item: (item[0] is None, item[0] or 0, item[1]))
    indices = {stage: index for index, stage in enumerate(stages)}
    levels = {node: indices[bands[unit], depths[unit]] for node, unit in sorted(owner.items())}
    rows = layout_layers(levels, partners, weights, lenience)
    return ChronologyLayout(
        levels,
        rows,
        {node: bands[unit] for node, unit in sorted(owner.items())},
        tuple(sorted(node for node, value in anchors.items() if value is None)),
        tuple(sorted(conflicts, key=lambda item: (item.parent, item.child, item.reason))),
    )
