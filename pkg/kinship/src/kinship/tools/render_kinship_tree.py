"""
Render a compact pedigree while retaining the complete relationship graph.

The overview deliberately ends at grandparents. Household pages preserve the
remaining people at readable scale; GraphML remains the full evidence model.
"""

import logging
import textwrap
from collections import defaultdict, deque

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from kinship.tools.plot_labels import NODE_FONT_SIZE, check_labels, save_figure

ROOT = "tree-proband"
LEFT = "maternal-link"
RIGHT = "doyle-start"


def _generations(graph, generation_links):
    adjacent = defaultdict(list)
    for younger, older, offset in generation_links:
        adjacent[younger].append((older, offset))
        adjacent[older].append((younger, -offset))
    levels = {ROOT: 0}
    pending = deque([ROOT])
    while pending:
        node = pending.popleft()
        for other, change in adjacent[node]:
            level = levels[node] + change
            if other in levels:
                if levels[other] != level:
                    raise ValueError(f"Conflicting generation evidence: {node} and {other}")
            else:
                levels[other] = level
                pending.append(other)
    if set(levels) != set(graph) or min(levels.values()) != 0:
        raise ValueError("Each plotted node must have a generation relative to the subject")
    return levels


def render_kinship_tree(graph, destination, generation_links):
    """
    Save a three-generation view after validating all generation constraints.

    Args:
        graph: Full NetworkX evidence graph, preserved without mutation.
        destination: Existing output directory.
        generation_links: Younger/older IDs and generation offsets.

    Returns:
        None: Writes PNG and SVG companions.
    """
    depth = _generations(graph, generation_links)
    positions = {
        ROOT: (5, 0.8),
        LEFT: (2.5, 2.5),
        RIGHT: (7.5, 2.5),
        "roger": (1.25, 4.4),
        "grandmother-link": (3.75, 4.4),
        "earl-james-doyle": (6.25, 4.4),
        "janet-barry": (8.75, 4.4),
    }
    ancestors = {ROOT}
    frontier = {ROOT}
    for _ in range(2):
        frontier = {older for younger, older, delta in generation_links if younger in frontier and delta == 1}
        ancestors.update(frontier)
    assert set(positions) == ancestors
    fig, ax = plt.subplots(figsize=(11, 6.7), facecolor="#F7F9FC")
    ax.set(xlim=(-0.1, 10.1), ylim=(5.2, -0.1))
    ax.axis("off")
    # Draw edges first so parentage ends beneath the corresponding person card.
    edges = sorted(tuple(sorted((a, b))) for a, b in graph.edges if a in positions and b in positions)
    for a, b in edges:
        edge = graph[a][b]
        x, y = positions[a]
        u, v = positions[b]
        color = "#875AB5" if edge["kind"] == "spouse" else "#73879B"
        ax.plot([x, u], [y, v], color=color, linewidth=1.6, linestyle="-" if edge["status"] == "documented" else "--", zorder=1)
    for key, (x, y) in positions.items():
        data = graph.nodes[key]
        color = "#227D6A" if data["branch"] == "maternal-misso-paolini" else "#4668A2"
        if key == ROOT:
            color = "#665987"
        ax.add_patch(
            FancyBboxPatch(
                (x - 1.12, y - 0.43),
                2.24,
                0.86,
                boxstyle="round,pad=0.03,rounding_size=.08",
                facecolor="#FFFFFF",
                edgecolor=color,
                zorder=2,
            )
        )
        label = textwrap.fill(data["label"], 20, break_long_words=False)
        ax.text(x, y, label, ha="center", va="center", color=color, fontsize=NODE_FONT_SIZE, weight="bold", zorder=3)
    fig.text(0.055, 0.95, "Kinship", fontsize=24, weight="bold", color="#183049")
    fig.text(0.055, 0.893, "How do the maternal and paternal branches connect through three generations?", fontsize=11, color="#41546A")
    fig.text(0.055, 0.065, "Solid: sourced link   |   Dashed: family-reported link   |   Violet: spouse link", fontsize=10, color="#41546A")
    fig.text(
        0.055,
        0.03,
        "Overview: 7 people. Household and descendant relationship pages retain the wider family; GraphML retains all links.",
        fontsize=9,
        color="#41546A",
    )
    fig.subplots_adjust(left=0.03, right=0.97, top=0.84, bottom=0.12)
    check_labels(fig)
    for ext in ("png", "svg"):
        save_figure(fig, destination / f"kinship-network.{ext}")
    plt.close(fig)
    logging.info("Rendered 7-person overview; validated %d full-graph generation positions", len(depth))
