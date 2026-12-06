"""
Share a couple's downward stem while retaining each branch's original person endpoint.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping

import networkx as nx

from kinship.graph.partnerships import PartnerBlock, PartnerPair

__all__ = ["couple_stems"]

ANCESTRY_KINDS = frozenset(
    {
        "ancestry-layout",
        "parent-child",
        "biological-parent-child",
        "adoptive-parent-child",
        "foster-parent-child",
        "step-parent-stepchild",
        "grandparent-grandchild",
        "great-grandparent-great-grandchild",
        "listed-grandchild",
    }
)


def couple_stems(
    display: nx.MultiDiGraph,
    positions: Mapping[str, tuple[float, float, float]],
    heights: Mapping[str, float],
    blocks: tuple[PartnerBlock, ...],
) -> dict[str, tuple[float, float, float]]:
    """
    Route lower ancestry branches through one owned drawing stem per unambiguous pair.

    Args:
        display (nx.MultiDiGraph): Owned presentation graph, updated in place. Source keys and kinds remain intact.
        positions (Mapping[str, tuple[float, float, float]]): Final center x, center y and width in points for every displayed node.
        heights (Mapping[str, float]): Final height in points for every displayed node.
        blocks (tuple[PartnerBlock, ...]): Adjacent partner chains from the unchanged source topology.

    Returns:
        dict[str, tuple[float, float, float]]: Fresh positions including the non-person drawing stems.

    Raises:
        ValueError: A stem has no clearance below its couple or its generated identity already exists.
    """
    owners: dict[str, list[PartnerPair]] = defaultdict(list)
    for block in blocks:
        for pair in block.pairs:
            for node in (pair.left, pair.right, pair.connector):
                owners[node].append(pair)

    # A shared person with two partners has no unique household assignment.
    # Keep that person's existing path instead of choosing a spouse for them.
    branches: dict[str, list[tuple[str, str, str, str, dict[str, object]]]] = defaultdict(list)
    for left, right, key, edge in list(display.edges(keys=True, data=True)):
        if edge["kind"] not in ANCESTRY_KINDS or positions[left][1] == positions[right][1]:
            continue
        upper, lower = (left, right) if positions[left][1] > positions[right][1] else (right, left)
        if len(owners[upper]) == 1:
            branches[owners[upper][0].connector].append((left, right, key, upper, dict(edge)))

    result = dict(positions)
    for connector, edges in sorted(branches.items()):
        pair = owners[connector][0]
        stem = f"drawing-stem-{connector}"
        if stem in display:
            raise ValueError("A couple drawing-stem identity already exists")
        x, y, _ = positions[connector]
        bottom = min(positions[node][1] - heights[node] / 2 for node in (pair.left, pair.right, connector))
        lower_tops = [point[1] + heights[node] / 2 for node, point in positions.items() if point[1] < y - 0.1]
        gap = bottom - max(lower_tops)
        if gap <= 6:
            raise ValueError("A couple needs clearance before routing its shared stem")
        result[stem] = (x, bottom - min(24.0, gap / 3), 2.0)
        display.add_node(stem, label="", node_type="drawing-stem", status="junction", branch="", folder="", owner=connector)
        display.add_edge(
            stem,
            connector,
            key=stem,
            kind="drawing-stem",
            status="routing-only",
            layer="drawing",
            source_keys=[],
            details="Shared drawing stem; individual source endpoints are retained on its branches",
        )
        for left, right, key, upper, edge in edges:
            edge["original_endpoints"] = (left, right)
            edge["couple_stem"] = stem
            if upper != connector:
                name = display.nodes[upper]["label"]
                other = pair.right if upper == pair.left else pair.left
                first = name.split()[0]
                edge["owner_caption"] = name if display.nodes[other]["label"].split()[0] == first else first
            display.remove_edge(left, right, key)
            display.add_edge(stem if left == upper else left, stem if right == upper else right, key=key, **edge)
    return result
