"""
Keep reconstructed cards inside the exported canvas despite independent serialization.
"""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st
from kinship.presentation.network.geometry import Bounds, enclosing_bounds


def test_canvas_contains_card_beyond_reported_graphviz_extent() -> None:
    """
    Preserve the observed wide-layout counterexample without relaxing containment.

    Returns:
        None: Verifies the actual canvas expands and neither input changes.
    """
    reported = (0.0, -0.0012, 10425.0, 7933.7)
    cards = [(10296.6644, 3517.08, 10425.3356, 3585.12)]
    assert enclosing_bounds(reported, cards) == (-1.0, -1.0012, 10426.3356, 7934.7)
    assert reported == (0.0, -0.0012, 10425.0, 7933.7)
    assert cards == [(10296.6644, 3517.08, 10425.3356, 3585.12)]
    assert enclosing_bounds(reported, []) == (-1.0, -1.0012, 10426.0, 7934.7)


@given(st.lists(st.tuples(st.integers(-10000, 10000), st.integers(-10000, 10000)), max_size=20))
def test_canvas_preserves_extents_order_independence_and_translation(points: list[tuple[int, int]]) -> None:
    """
    Check containment and translation against independently constructed rectangles.

    Args:
        points (list[tuple[int, int]]): Finite synthetic card origins.

    Returns:
        None: Verifies all rectangles, stable order and translated output.
    """
    reported = (-20.0, -10.0, 20.0, 10.0)
    cards = [(float(x), float(y), float(x + 3), float(y + 5)) for x, y in points]
    result = enclosing_bounds(reported, cards)
    assert result == enclosing_bounds(reported, reversed(cards))
    for left, bottom, right, top in [reported, *cards]:
        assert result[0] <= left <= right <= result[2]
        assert result[1] <= bottom <= top <= result[3]
    shifted = [(a + 7, b - 11, c + 7, d - 11) for a, b, c, d in [reported, *cards]]
    assert enclosing_bounds(shifted[0], shifted[1:]) == (result[0] + 7, result[1] - 11, result[2] + 7, result[3] - 11)


@pytest.mark.parametrize("bounds", [(1.0, 0.0, 0.0, 1.0), (0.0, float("nan"), 1.0, 1.0), (0.0, 0.0, float("inf"), 1.0)])
def test_canvas_rejects_invalid_geometry(bounds: Bounds) -> None:
    """
    Reject malformed geometry instead of concealing it through canvas expansion.

    Args:
        bounds (Bounds): Nonfinite or reversed rectangle.

    Returns:
        None: Verifies both reported and card rectangles are checked.
    """
    with pytest.raises(ValueError, match="finite and ordered"):
        enclosing_bounds(bounds, [])
    with pytest.raises(ValueError, match="finite and ordered"):
        enclosing_bounds((0.0, 0.0, 1.0, 1.0), [bounds])


@pytest.mark.parametrize("padding", [-1.0, float("inf"), float("nan")])
def test_canvas_rejects_invalid_padding(padding: float) -> None:
    """
    Keep the requested clearance finite and nonnegative.

    Args:
        padding (float): Invalid clearance.

    Returns:
        None: Verifies invalid padding raises a diagnostic.
    """
    with pytest.raises(ValueError, match="padding"):
        enclosing_bounds((0.0, 0.0, 1.0, 1.0), [], padding=padding)
