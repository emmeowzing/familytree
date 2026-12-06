"""
Exercise actual text clearance without exporting or visually inspecting plot files.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

import pytest
from kinship.presentation.network.labels import BranchCaption, place_branch_captions
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

if TYPE_CHECKING:
    from matplotlib.backend_bases import RendererBase


class RenderingCanvas(Protocol):
    """
    Describe the installed Agg canvas's public rendering boundary.
    """

    def draw(self) -> None:
        """Prepare the renderer and update owned artists."""
        ...

    def get_renderer(self) -> RendererBase:
        """Return the Agg renderer retained by the canvas."""
        ...


def test_branch_captions_move_beside_their_lines_without_changing_text_or_size() -> None:
    figure = Figure(figsize=(4, 3), dpi=72)
    canvas: RenderingCanvas = FigureCanvasAgg(figure)
    axis = figure.add_subplot()
    axis.set(xlim=(-2, 2), ylim=(-2, 2))
    labels = [axis.text(0, 0, name, ha="center", fontsize=14) for name in ("Ann", "Walter")]
    segments = (((-1.0, -1.0), (1.0, -1.0)),)
    captions = tuple(BranchCaption(label, segments) for label in labels)
    canvas.draw()
    renderer = canvas.get_renderer()
    assert place_branch_captions(axis, renderer, captions, ()) == 1
    canvas.draw()
    assert not labels[0].get_window_extent(renderer).padded(2).overlaps(labels[1].get_window_extent(renderer))
    assert [(label.get_text(), label.get_fontsize()) for label in labels] == [("Ann", 14), ("Walter", 14)]
    assert place_branch_captions(axis, renderer, captions, ()) == 0
    assert all(caption.segments == segments for caption in captions)
    figure.clear()


def test_blocked_caption_fails_without_removing_or_shrinking_it() -> None:
    figure = Figure(figsize=(4, 3), dpi=72)
    canvas: RenderingCanvas = FigureCanvasAgg(figure)
    axis = figure.add_subplot()
    axis.set(xlim=(-2, 2), ylim=(-2, 2))
    text = axis.text(0, 0, "Ann", ha="center", fontsize=14)
    caption = BranchCaption(text, (((-1.0, -1.0), (1.0, -1.0)),))
    canvas.draw()
    with pytest.raises(ValueError, match="No clear position"):
        place_branch_captions(axis, canvas.get_renderer(), (caption,), (figure.bbox,))
    assert (text.get_text(), text.get_fontsize(), text.get_position()) == ("Ann", 14, (0, 0))
    figure.clear()
