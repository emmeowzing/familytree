"""
Spread generation peers over bounded display rows without changing ancestry.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from math import isfinite

from kinship.graph.partnerships import PartnerBlock

__all__ = ["DEFAULT_GENERATION_LENIENCE", "layout_layers"]

DEFAULT_GENERATION_LENIENCE = 1


def layout_layers(
    generations: Mapping[str, int],
    partners: tuple[PartnerBlock, ...],
    weights: Mapping[str, float],
    lenience: int = DEFAULT_GENERATION_LENIENCE,
) -> dict[str, int]:
    """
    Allocate up to lenience extra rows within each nominal generation.

    Args:
        generations (Mapping[str, int]): Explicit nominal levels for every displayed node.
        partners (tuple[PartnerBlock, ...]): Disjoint adjacent chains that must stay on one row.
        weights (Mapping[str, float]): Positive finite card-width estimates for every node.
        lenience (int): Extra rows allowed per generation, from zero through four.

    Returns:
        dict[str, int]: Fresh node-to-row mapping. Earlier generations always precede later ones.

    Raises:
        ValueError: Inputs are incomplete, partner chains conflict, or lenience is outside its domain.
    """
    if type(lenience) is not int or not 0 <= lenience <= 4:
        raise ValueError("Generation lenience must be an integer from 0 through 4")
    if (
        set(weights) != set(generations)
        or any(type(level) is not int for level in generations.values())
        or any(not isfinite(weight) or weight <= 0 for weight in weights.values())
    ):
        raise ValueError("Every displayed node needs an integer generation and a positive finite width estimate")

    # A partner chain is indivisible. Remaining cards, including explanatory
    # generation connectors, can occupy their own row within the same band.
    units: list[tuple[str, ...]] = []
    grouped: set[str] = set()
    for block in partners:
        members = set(block.sequence)
        if (
            not members
            or len(members) != len(block.sequence)
            or members & grouped
            or not members <= generations.keys()
            or len({generations[node] for node in members}) != 1
        ):
            raise ValueError("Partner chains must be disjoint, complete and within one nominal generation")
        units.append(block.sequence)
        grouped.update(members)
    units.extend((node,) for node in sorted(generations.keys() - grouped))
    by_generation: dict[int, list[tuple[str, ...]]] = defaultdict(list)
    for unit in units:
        by_generation[generations[unit[0]]].append(unit)

    # Largest-first balancing uses width estimates only. It does not promise
    # minimum crossings; stable IDs break ties independently of input ordering.
    rows: dict[str, int] = {}
    for generation, peers in sorted(by_generation.items()):
        loads = [0.0] * min(len(peers), lenience + 1)
        ordered = sorted(peers, key=lambda unit: (-sum(weights[node] for node in unit), tuple(sorted(unit))))
        for unit in ordered:
            lane = min(range(len(loads)), key=lambda index: (loads[index], index))
            loads[lane] += sum(weights[node] for node in unit)
            rows.update((node, generation * (lenience + 1) + lane) for node in unit)
    return rows
