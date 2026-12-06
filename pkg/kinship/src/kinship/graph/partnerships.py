"""
Group recorded partners for adjacent display without supplying missing parentage.
"""

from __future__ import annotations

import hashlib

from attrs import frozen

from kinship.graph.topology import Topology

__all__ = ["PartnerPair", "PartnerBlock", "aligned_partner_positions", "partner_pairs", "partner_blocks"]

PARTNER_KINDS = frozenset({"spouse", "former-spouse", "partner", "former-partner"})


@frozen
class PartnerPair:
    """
    Bind two adjacent identities to an existing or presentation-only connector.

    Attributes:
        left (str): First identity in the displayed row.
        right (str): Second identity in the displayed row.
        connector (str): Existing household or deterministic presentation node.
        household (bool): Whether the connector already belongs to the source topology.
    """

    left: str
    right: str
    connector: str
    household: bool


@frozen
class PartnerBlock:
    """
    Keep an entire partner chain contiguous within one generation row.

    Attributes:
        sequence (tuple[str, ...]): Alternating people and their intervening connectors.
        pairs (tuple[PartnerPair, ...]): Recorded pairs in left-to-right order.
    """

    sequence: tuple[str, ...]
    pairs: tuple[PartnerPair, ...]


def partner_pairs(topology: Topology, included: frozenset[str]) -> tuple[PartnerPair, ...]:
    """
    Collect independent recorded pairs without imposing a one-row partner limit.

    Args:
        topology (Topology): Complete source-bound graph, unchanged by this query.
        included (frozenset[str]): People and household connectors retained in a view.

    Returns:
        tuple[PartnerPair, ...]: Stable pairs; household membership remains distinct from marriage.
    """
    pairs: dict[tuple[str, str], tuple[str, bool]] = {}
    for household in topology.households:
        if household.id in included and len(household.members) == 2 and set(household.members) <= included:
            left, right = sorted(household.members)
            pairs[left, right] = (household.id, True)
    for claim in topology.relationships:
        relation = claim.relationship
        if relation.kind in PARTNER_KINDS and {relation.a, relation.b} <= included:
            left, right = sorted((relation.a, relation.b))
            identity = hashlib.sha256(f"{left}\0{right}".encode()).hexdigest()[:16]
            pairs.setdefault((left, right), (f"layout-partners-{identity}", False))
    return tuple(PartnerPair(left, right, connector, household) for (left, right), (connector, household) in sorted(pairs.items()))


def partner_blocks(topology: Topology, included: frozenset[str]) -> tuple[PartnerBlock, ...]:
    """
    Arrange supported partner chains without copying identities or inventing marriages.

    Household pairs are layout groups only. Named companions, siblings and other
    co-residents do not become partnerships. Multiple spouses use both sides of
    their shared person when the recorded component is a simple path.

    Args:
        topology (Topology): Complete source-bound family graph, unchanged by this query.
        included (frozenset[str]): Person and household IDs included in this view.

    Returns:
        tuple[PartnerBlock, ...]: Deterministic disjoint rows with one connector per pair.

    Raises:
        ValueError: A cycle or more than two partners cannot all be immediate neighbors
            in one row without duplicating a person.
    """
    pairs = {(pair.left, pair.right): (pair.connector, pair.household) for pair in partner_pairs(topology, included)}

    neighbors: dict[str, set[str]] = {}
    for left, right in pairs:
        neighbors.setdefault(left, set()).add(right)
        neighbors.setdefault(right, set()).add(left)
    if any(len(items) > 2 for items in neighbors.values()):
        raise ValueError("Adjacent partner rows support at most two partners per identity")

    blocks: list[PartnerBlock] = []
    visited: set[str] = set()
    for start in sorted(person for person, adjacent in neighbors.items() if len(adjacent) == 1):
        if start in visited:
            continue
        current = start
        sequence = [current]
        ordered: list[PartnerPair] = []
        while True:
            visited.add(current)
            onward = neighbors[current] - visited
            if not onward:
                break
            following = next(iter(onward))
            left, right = sorted((current, following))
            connector, is_household = pairs[left, right]
            ordered.append(PartnerPair(current, following, connector, is_household))
            sequence.extend((connector, following))
            current = following
        blocks.append(PartnerBlock(tuple(sequence), tuple(ordered)))
    if visited != set(neighbors):
        raise ValueError("A partnership cycle cannot have every pair adjacent in a single row")
    return tuple(blocks)


def aligned_partner_positions(
    positions: dict[str, tuple[float, float, float]], blocks: tuple[PartnerBlock, ...]
) -> dict[str, tuple[float, float, float]]:
    """
    Order partners and intervening junctions inside their reserved layout intervals.

    Args:
        positions (dict[str, tuple[float, float, float]]): Node center x, center y and width in points.
        blocks (tuple[PartnerBlock, ...]): Disjoint partner chains with reserved horizontal spans.

    Returns:
        dict[str, tuple[float, float, float]]: Fresh positions preserving each row's extent and all node widths.

    Raises:
        ValueError: A block is missing, spans several rows or cannot fit without overlap.
    """
    aligned = dict(positions)
    for block in blocks:
        if not set(block.sequence) <= positions.keys():
            raise ValueError("Every partner and connector needs a layout position")
        row = [positions[node] for node in block.sequence]
        if max(y for _, y, _ in row) - min(y for _, y, _ in row) > 0.1:
            raise ValueError("Partner positions must share one row")
        left = min(x - width / 2 for x, _, width in row)
        right = max(x + width / 2 for x, _, width in row)
        space = right - left - sum(width for _, _, width in row)
        if space < -0.1:
            raise ValueError("Partner row cannot fit its cards without overlap")
        gap = max(0.0, space) / (len(row) - 1)
        cursor = left
        for node in block.sequence:
            _, y, width = positions[node]
            aligned[node] = (cursor + width / 2, y, width)
            cursor += width + gap
    return aligned
