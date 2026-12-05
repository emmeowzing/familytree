"""Guard rendered study labels against collisions and figure clipping."""
from itertools import combinations

from matplotlib.text import Text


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
