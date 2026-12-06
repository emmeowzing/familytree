"""Guard rendered study labels against collisions and figure clipping."""

from itertools import combinations

from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.figure import Figure
from matplotlib.text import Text

NODE_FONT_SIZE = 14


def label_dimensions(label: str) -> tuple[float, float]:
    """
    Measure the actual shared card font before requesting external layout geometry.

    Args:
        label (str): Complete card text, including intentional line breaks.

    Returns:
        tuple[float, float]: Text width and height in points at the shared size and line spacing.
    """
    figure = Figure(figsize=(1, 1), dpi=72)
    renderer = RendererAgg(72, 72, 72)
    text = Text(0, 0, label, fontsize=NODE_FONT_SIZE, linespacing=1.2)
    text.set_figure(figure)
    bounds = text.get_window_extent(renderer)
    return bounds.width, bounds.height


def save_figure(figure, path, dpi=160):
    """
    Save a plot and normalize insignificant SVG line-ending whitespace.

    Args:
        figure: Matplotlib figure owned by the calling renderer.
        path: Destination pathlib path; SVG and raster formats are supported.
        dpi: Raster export resolution.

    Returns:
        None: Writes the figure without changing its visual content.
    """
    figure.savefig(path, dpi=dpi, metadata={"Date": None} if path.suffix == ".svg" else {})
    if path.suffix == ".svg":
        path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")


def check_labels(fig, clearance_pt=2):
    """Measure drawn text, including rotated labels, ticks and legends."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    margin = renderer.points_to_pixels(clearance_pt / 2)
    labels = []
    for artist in fig.findobj(Text):
        if not artist.get_visible() or not artist.get_text().strip():
            continue
        box = artist.get_window_extent(renderer).padded(margin)
        if not all(fig.bbox.contains(*corner) for corner in (box.min, box.max)):
            raise ValueError(f"Label is too close to the figure boundary: {artist.get_text()!r}")
        labels.append((artist.get_text(), box))
    collisions = [(a, b) for (a, ab), (b, bb) in combinations(labels, 2) if ab.overlaps(bb)]
    if collisions:
        raise ValueError(f"Plot labels need at least {clearance_pt:g} pt of clearance: {collisions}")
    return renderer


def check_header_room(axis, labels, rule_y, renderer, clearance_pt=3):
    """Keep rotated names from touching the divider above them."""
    y = axis.transData.transform((0, rule_y))[1]
    for label in labels:
        tip = label.get_window_extent(renderer).y1
        if y - tip < renderer.points_to_pixels(clearance_pt):
            raise ValueError(f"Lifetime header needs more room for {label.get_text()!r}")
