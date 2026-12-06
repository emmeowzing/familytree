"""
Place ancestry-owner captions beside their branch segments with measured clearance.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from attrs import frozen
from matplotlib.transforms import Bbox

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.backend_bases import RendererBase
    from matplotlib.text import Text
    from matplotlib.transforms import BboxBase

__all__ = ["BranchCaption", "place_branch_captions"]


@frozen
class BranchCaption:
    """
    Bind one owned, unrotated text artist to its actual orthogonal branch segments.

    Attributes:
        text (Text): Owned Matplotlib caption, initially positioned by Graphviz.
        segments (tuple[tuple[tuple[float, float], tuple[float, float]], ...]): Branch segments in axis coordinates.
    """

    text: Text
    segments: tuple[tuple[tuple[float, float], tuple[float, float]], ...]


def place_branch_captions(axis: Axes, renderer: RendererBase, captions: tuple[BranchCaption, ...], reserved: tuple[BboxBase, ...]) -> int:
    """
    Place each caption at its original anchor or beside an unoccupied branch segment.

    Args:
        axis (Axes): Owned graph axis whose transforms remain fixed during placement.
        renderer (RendererBase): Renderer after final figure sizing and a completed draw.
        captions (tuple[BranchCaption, ...]): Owned captions in stable source order, modified in place.
        reserved (tuple[BboxBase, ...]): Card and junction bounds in display pixels.

    Returns:
        int: Number of relocated captions. Text, font size and source ownership remain unchanged.

    Raises:
        ValueError: Renderer metrics are not scalar, or no supported position fits without covering another label or card.
    """
    identities = {id(caption.text) for caption in captions}
    occupied = [*reserved, *(text.get_window_extent(renderer) for text in axis.texts if id(text) not in identities)]
    margin: object = renderer.points_to_pixels(2)
    separation: object = renderer.points_to_pixels(5)
    if not isinstance(margin, (int, float)) or not isinstance(separation, (int, float)):
        raise ValueError("Caption placement requires scalar renderer metrics")
    moved = 0
    for caption in captions:
        bounds = caption.text.get_window_extent(renderer)
        anchor = axis.transData.transform(caption.text.get_position())
        original = (float(anchor[0]), float(anchor[1]))
        dx, dy = bounds.x0 - original[0], bounds.y0 - original[1]
        candidates = {original}

        # Keep a displaced caption beside its own line, rather than attaching
        # an extra leader or moving it into an unrelated free area of the chart.
        for start, end in caption.segments:
            a, b = axis.transData.transform((start, end))
            for fraction in (0.25, 0.5, 0.75):
                x, y = a + fraction * (b - a)
                if abs(a[1] - b[1]) < 0.1:
                    candidates.add((float(x - bounds.width / 2 - dx), float(y + separation - dy)))
                    candidates.add((float(x - bounds.width / 2 - dx), float(y - separation - bounds.height - dy)))
                elif abs(a[0] - b[0]) < 0.1:
                    candidates.add((float(x + separation - dx), float(y - bounds.height / 2 - dy)))
                    candidates.add((float(x - separation - bounds.width - dx), float(y - bounds.height / 2 - dy)))
        for x, y in sorted(candidates, key=lambda point: ((point[0] - original[0]) ** 2 + (point[1] - original[1]) ** 2, point)):
            candidate = Bbox.from_bounds(x + dx, y + dy, bounds.width, bounds.height).padded(margin)
            if (
                not axis.figure.bbox.contains(*candidate.min)
                or not axis.figure.bbox.contains(*candidate.max)
                or any(candidate.overlaps(other) for other in occupied)
            ):
                continue
            point = axis.transData.inverted().transform((x, y))
            caption.text.set_position((float(point[0]), float(point[1])))
            occupied.append(candidate)
            moved += int((x, y) != original)
            break
        else:
            raise ValueError(f"No clear position beside the ancestry branch for {caption.text.get_text()!r}")
    return moved
