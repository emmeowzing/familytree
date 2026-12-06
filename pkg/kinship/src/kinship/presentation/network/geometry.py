"""
Enclose the actual card geometry alongside the layout engine's reported drawing.
"""

from __future__ import annotations

from collections.abc import Iterable
from math import isfinite

__all__ = ["Bounds", "enclosing_bounds"]

Bounds = tuple[float, float, float, float]


def enclosing_bounds(reported: Bounds, cards: Iterable[Bounds], *, padding: float = 1.0) -> Bounds:
    """
    Enclose reported edges and reconstructed cards without moving their coordinates.

    Args:
        reported (Bounds): Layout engine's lower-left and upper-right coordinates in points.
        cards (Iterable[Bounds]): Card rectangles reconstructed from exported positions and inch dimensions.
        padding (float): Nonnegative outer clearance in points; one point covers current card strokes.

    Returns:
        Bounds: Fresh enclosing rectangle, including the reported extent when there are no cards.

    Raises:
        ValueError: A coordinate is nonfinite, a rectangle is reversed, or padding is invalid.
    """
    if not isfinite(padding) or padding < 0:
        raise ValueError("Drawing padding must be finite and nonnegative")
    rectangles = (reported, *cards)
    for rectangle in rectangles:
        if not all(isfinite(value) for value in rectangle) or rectangle[0] > rectangle[2] or rectangle[1] > rectangle[3]:
            raise ValueError("Drawing bounds must be finite and ordered")

    # Serialized positions and dimensions can reconstruct a card beyond bb.
    # Expand the canvas itself so containment checks still protect real output.
    return (
        min(item[0] for item in rectangles) - padding,
        min(item[1] for item in rectangles) - padding,
        max(item[2] for item in rectangles) + padding,
        max(item[3] for item in rectangles) + padding,
    )
