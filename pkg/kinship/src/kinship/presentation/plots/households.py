"""
Render complete household hierarchies using Graphviz geometry and Matplotlib cards.
"""

from __future__ import annotations

import hashlib
import json
import logging
import textwrap
from pathlib import Path

import graphviz
import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from attrs import asdict
from matplotlib.patches import FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as PlotPath

from kinship.graph.households import household_continuations, household_panels
from kinship.graph.topology import load_topology
from kinship.presentation.labels import NODE_FONT_SIZE, check_labels, label_dimensions, save_figure
from kinship.storage.paths import repository_root

PALETTE = {"maternal-misso-paolini": "#227D6A", "paternal-doyle": "#4668A2", "both": "#665987"}


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Regenerate one complete hierarchy without adding joint parentage or dropping isolates.

    Args:
        root (Path | None): Explicit workspace, or the current source checkout.
        debug (bool): Whether to enable diagnostic audit logging on stderr.

    Returns:
        int: Zero after writing the graph, figure and source-accounting manifest.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "kinship-households"
    matplotlib.rcParams["svg.fonttype"] = "none"
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    workspace = repository_root(root)
    topology = load_topology(workspace)
    panels = household_panels(topology)
    links = household_continuations(panels)
    names = {person.id: person.name for person in topology.people}
    destination = workspace / "studies/households"
    destination.mkdir(parents=True, exist_ok=True)
    logging.info("Laying out %d household panels and %d continuations for %d people", len(panels), len(links), len(names))

    graph = nx.DiGraph()
    graph.add_nodes_from(panel.id for panel in panels)
    graph.add_edges_from((link.ancestor_panel, link.descendant_panel) for link in links)
    cycles = sorted(sorted(component) for component in nx.strongly_connected_components(graph) if len(component) > 1)
    dot = graphviz.Digraph("households")
    dot.attr(rankdir="BT", nodesep="0.6", ranksep="1.2", splines="spline", pack="48", packmode="array3")
    dot.attr("node", shape="box", fontname="DejaVu Sans", fontsize=str(NODE_FONT_SIZE), margin="0.22,0.18")
    dot.attr("edge", fontname="DejaVu Sans", fontsize="9", arrowsize="0.55")
    labels = {}
    for panel in panels:
        lines = [textwrap.fill(names[person], 38) for person in panel.members]
        lines.append("")
        if panel.children:
            lines.append("Recorded child / care links")
            for child in panel.children:
                qualification = "" if child.status == "documented" else " *"
                lines.append(textwrap.fill(f"{names[child.person_id]}{qualification}", 38))
                if child.wording != "parent-child":
                    lines.append(textwrap.fill(f"  ({child.wording})", 38))
        else:
            lines.append("No child or ward link recorded")
        labels[panel.id] = "\n".join(lines)
        # Matplotlib owns the final text metrics. Reserve its measured extent
        # before Graphviz routes edges, keeping every card at the shared font size.
        text_width, text_height = label_dimensions(labels[panel.id])
        dot.node(
            panel.id,
            label=graphviz.escape(labels[panel.id]),
            width=str((text_width + 32) / 72),
            height=str((text_height + 28) / 72),
        )
    for index, link in enumerate(links):
        dot.edge(
            link.ancestor_panel,
            link.descendant_panel,
            id=f"continuation-{index}",
            label=graphviz.escape(textwrap.fill(names[link.child.person_id], 25)),
        )
    layout = json.loads(dot.pipe(format="json"))
    nodes = {node["name"]: node for node in layout.get("objects", []) if "pos" in node}
    assert set(nodes) == {panel.id for panel in panels}, "Household geometry lost a panel"
    assert len(layout.get("edges", [])) == len(links), "Household geometry lost a continuation"

    # Every component retains its own ancestry hierarchy. Pack disconnected
    # components without inventing relationships or a shared generation.
    x0, y0, x1, y1 = map(float, layout["bb"].split(","))
    padding, header, footer = 36, 110, 72
    width, height = x1 - x0 + padding * 2, y1 - y0 + header + footer
    fig = plt.figure(figsize=(width / 72, height / 72), facecolor="#F7F9FC", dpi=72)
    ax = fig.add_axes((padding / width, footer / height, (x1 - x0) / width, (y1 - y0) / height))
    try:
        ax.set(xlim=(x0, x1), ylim=(y0, y1))
        ax.axis("off")
        by_id = {f"continuation-{index}": link for index, link in enumerate(links)}
        for edge in layout.get("edges", []):
            link = by_id[edge["id"]]
            style = "-" if link.child.status == "documented" else "--"
            for operation in edge.get("_draw_", []):
                if operation["op"] in {"b", "B"}:
                    points = operation["points"]
                    curve = PlotPath(points, [PlotPath.MOVETO] + [PlotPath.CURVE4] * (len(points) - 1))
                    ax.add_patch(PathPatch(curve, fill=False, color="#8095AA", linewidth=1.1, linestyle=style, zorder=0))
            for operation in edge.get("_hdraw_", []):
                if operation["op"] == "P":
                    ax.add_patch(Polygon(operation["points"], color="#8095AA", zorder=1))
            for operation in edge.get("_ldraw_", []):
                if operation["op"] == "T":
                    ax.text(*operation["pt"], operation["text"], ha="center", va="baseline", fontsize=9, color="#41546A")

        boxes = []
        for panel in panels:
            node = nodes[panel.id]
            x, y = map(float, node["pos"].split(","))
            node_width, node_height = float(node["width"]) * 72, float(node["height"]) * 72
            color = PALETTE.get(panel.branch, "#986623")
            box = FancyBboxPatch(
                (x - node_width / 2, y - node_height / 2),
                node_width,
                node_height,
                boxstyle="round,pad=0,rounding_size=5",
                facecolor="white",
                edgecolor=color,
                linewidth=1.2,
                zorder=2,
            )
            ax.add_patch(box)
            label = ax.text(
                x, y, labels[panel.id], ha="center", va="center", fontsize=NODE_FONT_SIZE, color=color, linespacing=1.2, zorder=3
            )
            boxes.append((box, label))
        fig.text(padding / width, 1 - 24 / height, "Complete family household hierarchy", fontsize=22, weight="bold", color="#183049")
        fig.text(
            padding / width,
            1 - 52 / height,
            "How do recorded children lead into later households and parent roles?",
            fontsize=12,
            color="#41546A",
        )
        fig.text(
            padding / width,
            1 - 76 / height,
            "Earlier households below; descendants above within each component. Disconnected identities remain separate.",
            fontsize=10,
            color="#41546A",
        )
        fig.text(
            padding / width,
            42 / height,
            "Green: maternal | Blue: paternal | Purple: shared | Amber: unlinked research identity",
            fontsize=10,
        )
        fig.text(
            padding / width,
            20 / height,
            "* / dashed: qualified evidence. Continuations do not make a partner the parent of another person's child.",
            fontsize=10,
        )
        renderer = check_labels(fig)
        for box, label in boxes:
            bound = box.get_window_extent(renderer)
            text_bound = label.get_window_extent(renderer)
            assert bound.contains(text_bound.x0, text_bound.y0) and bound.contains(text_bound.x1, text_bound.y1), label.get_text()
        # Bound the raster surface while preserving full vector geometry and text.
        raster_dpi = min(160, (70_000_000 / ((width / 72) * (height / 72))) ** 0.5)
        save_figure(fig, destination / "households.svg")
        save_figure(fig, destination / "households.png", dpi=raster_dpi)
    finally:
        plt.close(fig)
    (destination / "households.dot").write_text(dot.source, encoding="utf-8")
    manifest = {
        "stem": "households",
        "people": sorted(names),
        "panels": [asdict(panel) for panel in panels],
        "continuations": [asdict(link) for link in links],
        "cycles": cycles,
        "layout": "earlier households below descendants; disconnected components packed independently",
        "raster_dpi": raster_dpi,
        "source_sha256": hashlib.sha256(json.dumps(asdict(topology), sort_keys=True).encode()).hexdigest(),
    }
    (destination / "coverage.json").write_text(json.dumps(manifest, indent=2) + "\n")
    logging.info("Wrote complete household hierarchy; %d source-cycle components retained", len(cycles))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
