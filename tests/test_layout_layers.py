"""
Exercise bounded display layering independently of Graphviz's geometry.
"""

from __future__ import annotations

from itertools import combinations

import pytest
from hypothesis import given
from hypothesis import strategies as st
from kinship.graph.layers import layout_layers
from kinship.graph.partnerships import PartnerBlock, PartnerPair


@given(st.lists(st.integers(-10, 10), max_size=50), st.integers(0, 4))
def test_layers_preserve_generation_order_bounds_and_input(levels: list[int], lenience: int) -> None:
    generations = {str(index): level for index, level in enumerate(levels)}
    weights = {node: float(int(node) + 1) for node in generations}
    before = dict(generations)
    rows = layout_layers(generations, (), weights, lenience)
    assert set(rows) == set(generations)
    assert generations == before
    assert rows == layout_layers(dict(reversed(list(generations.items()))), (), weights, lenience)
    for node, generation in generations.items():
        assert 0 <= rows[node] - generation * (lenience + 1) <= lenience
    for left, right in combinations(generations, 2):
        if generations[left] != generations[right]:
            assert (rows[left] < rows[right]) == (generations[left] < generations[right])
    if not lenience:
        assert rows == generations


def test_partners_remain_together_while_peers_use_extra_rows() -> None:
    generations = {"left": -1, "junction": -1, "right": -1, "peer": -1, "child": 0}
    block = PartnerBlock(("left", "junction", "right"), (PartnerPair("left", "right", "junction", True),))
    weights = {node: 20.0 for node in generations}
    rows = layout_layers(generations, (block,), weights, 1)
    assert rows["left"] == rows["junction"] == rows["right"]
    assert rows["peer"] != rows["left"]
    assert max(rows[node] for node in generations if node != "child") < rows["child"]
    with pytest.raises(ValueError, match="Partner chains"):
        layout_layers(generations, (block, block), weights)


@pytest.mark.parametrize("lenience", [-1, 5, True])
def test_layers_reject_invalid_lenience(lenience: int) -> None:
    with pytest.raises(ValueError, match="Generation lenience"):
        layout_layers({}, (), {}, lenience)


@pytest.mark.parametrize("weights", [{}, {"person": -1.0}, {"person": float("inf")}])
def test_layers_reject_missing_or_unusable_card_weights(weights: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="width estimate"):
        layout_layers({"person": 0}, (), weights)
