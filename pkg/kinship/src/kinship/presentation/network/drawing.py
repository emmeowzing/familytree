"""
Apply the established Matplotlib cards and evidence colors to fixed graph geometry.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as PlotPath

from kinship.presentation.labels import NODE_FONT_SIZE

__all__ = ["_export_original_style", "SHADES"]


def _export_original_style(layout: dict, display: nx.MultiDiGraph, destination: Path, stem: str, title: str) -> None:
    """Apply the established Matplotlib chart style to Graphviz's geometry only."""
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "kinship-aligned"
    matplotlib.rcParams["svg.fonttype"] = "none"
    x0, y0, x1, y1 = map(float, layout["bb"].split(","))
    padding, header, footer = 36, 100, 72
    width, height = x1 - x0 + padding * 2, y1 - y0 + header + footer
    fig = plt.figure(figsize=(width / 72, height / 72), facecolor="#F7F9FC")
    ax = fig.add_axes((padding / width, footer / height, (x1 - x0) / width, (y1 - y0) / height))
    ax.set(xlim=(x0, x1), ylim=(y0, y1))
    ax.axis("off")
    fig.text(padding / width, 1 - 24 / height, title, fontsize=22, weight="bold", color="#183049", va="top")
    fig.text(
        padding / width,
        1 - 57 / height,
        "How do the documented and provisional relationships connect across generations?",
        fontsize=12,
        color="#41546A",
        va="top",
    )
    fig.text(
        padding / width,
        1 - 77 / height,
        "Current family at the top; earlier generations below. Full-size names are preserved across the canvas.",
        fontsize=10,
        color="#41546A",
        va="top",
    )
    for edge in layout["edges"]:
        source = next(attributes for _, _, key, attributes in display.edges(keys=True, data=True) if key == edge["id"])
        kind = source["kind"]
        color = "#875AB5" if kind in {"spouse", "former-spouse", "partner", "former-partner", "listed-companion"} else "#8095AA"
        if kind in {"sibling", "half-sibling", "step-sibling", "cousin", "possible-same-person"}:
            color = "#906A36"
        dashed = source["status"] in {"unresolved", "family-reported"}
        for operation in edge.get("_draw_", []):
            if operation["op"] in {"b", "B"}:
                points = operation["points"]
                path = PlotPath(points, [PlotPath.MOVETO] + [PlotPath.CURVE4] * (len(points) - 1))
                ax.add_patch(
                    PathPatch(
                        path,
                        fill=False,
                        edgecolor=color,
                        linewidth=1.4 if color == "#875AB5" else 1.1,
                        linestyle="--" if dashed else "-",
                        zorder=1,
                    )
                )
            elif operation["op"] == "L":
                points = operation["points"]
                ax.plot(
                    [point[0] for point in points],
                    [point[1] for point in points],
                    color=color,
                    linewidth=1.1,
                    linestyle="--" if dashed else "-",
                    zorder=1,
                )
        for operation in edge.get("_ldraw_", []):
            if operation["op"] == "T":
                ax.text(
                    *operation["pt"],
                    operation["text"],
                    fontsize=10,
                    color="#775425",
                    ha="center",
                    va="baseline",
                    bbox={"facecolor": "#F7F9FC", "edgecolor": "none", "pad": 1},
                    zorder=3,
                )
    boxes = []
    for node in layout["objects"]:
        if "pos" not in node:
            continue
        key = node["name"]
        record = display.nodes[key]
        x, y = map(float, node["pos"].split(","))
        if record["node_type"] in {"household", "partnership"}:
            ax.scatter([x], [y], s=10, color="#875AB5", zorder=3)
            continue
        width_pt, height_pt = float(node["width"]) * 72, float(node["height"]) * 72
        fill, border = SHADES[record["status"]]
        if key == "tree-proband":
            fill, border = "#1C415D", "#1C415D"
        box = FancyBboxPatch(
            (x - width_pt / 2, y - height_pt / 2),
            width_pt,
            height_pt,
            boxstyle="round,pad=0,rounding_size=5",
            facecolor=fill,
            edgecolor=border,
            linewidth=0.9,
            zorder=4,
        )
        ax.add_patch(box)
        label = node["label"].replace("\\n", "\n")
        text = ax.text(
            x,
            y,
            label,
            ha="center",
            va="center",
            fontsize=NODE_FONT_SIZE,
            color="white" if key == "tree-proband" else "#182C44",
            weight="semibold" if key == "tree-proband" else "normal",
            linespacing=1.1,
            zorder=5,
            url=node.get("URL"),
        )
        boxes.append((box, text))
    fig.legend(
        handles=[
            Line2D([0], [0], color="#875AB5", lw=1.8, label="Partner or named companion"),
            Line2D([0], [0], color="#8095AA", lw=1.1, label="Sourced ancestry / household"),
            Line2D([0], [0], color="#8095AA", lw=1.1, ls="--", label="Family-reported or provisional"),
            Line2D([0], [0], color="#906A36", lw=1.1, label="Lateral relationship / identity lead"),
        ],
        ncol=4,
        loc="lower left",
        bbox_to_anchor=(padding / width, 20 / height),
        frameon=False,
        fontsize=10,
    )
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    required_scale = 1.0
    for box, label in boxes:
        bound = box.get_window_extent(renderer)
        text_bound = label.get_window_extent(renderer)
        required_scale = max(required_scale, (text_bound.width + 12) / bound.width, (text_bound.height + 12) / bound.height)
    if required_scale > 1:
        fig.set_size_inches(fig.get_size_inches() * required_scale * 1.03)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    for box, label in boxes:
        bound = box.get_window_extent(renderer)
        text_bound = label.get_window_extent(renderer)
        assert bound.contains(text_bound.x0, text_bound.y0) and bound.contains(text_bound.x1, text_bound.y1), label.get_text()
    for extension in ("svg", "png"):
        path = destination / f"{stem}.{extension}"
        fig.savefig(path, dpi=240, metadata={"Date": None} if extension == "svg" else {})
        if extension == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)


SHADES = {
    "documented": ("#E8F4EF", "#6DAD98"),
    "transcription-supported": ("#E5EEF8", "#6B8CB0"),
    "family-reported": ("#FFF3DB", "#C79A4D"),
    "unresolved": ("#EDF1F6", "#98AAC0"),
    "record-named": ("#E5EEF8", "#6B8CB0"),
    "tree-anchor": ("#E8F4EF", "#6DAD98"),
}
