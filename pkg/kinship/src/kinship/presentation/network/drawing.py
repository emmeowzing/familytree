"""
Apply the established Matplotlib cards and evidence colors to fixed graph geometry.
"""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as PlotPath

from kinship.presentation.labels import NODE_FONT_SIZE
from kinship.presentation.network.labels import BranchCaption, place_branch_captions

__all__ = ["_export_original_style", "SHADES"]


def _export_original_style(
    layout: dict,
    display: nx.MultiDiGraph,
    destination: Path,
    stem: str,
    title: str,
    *,
    chronological: bool = False,
    time_band_years: int = 25,
    research: bool = False,
) -> float:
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
        "Which retained people and relationships still need independent corroboration?"
        if research
        else "How do children connect to specific households and later partnerships over time?"
        if chronological
        else "How do the documented and provisional relationships connect across generations?",
        fontsize=12,
        color="#41546A",
        va="top",
    )
    fig.text(
        padding / width,
        1 - 77 / height,
        f"Earlier above, later below; {time_band_years}-year bands, spacing not to scale. Matching P references identify repeated people. Undated cards have no inferred date."
        if chronological
        else "Current family at the top; earlier generations below. Shared couple stems retain partner-specific branch names.",
        fontsize=10,
        color="#41546A",
        va="top",
    )
    branch_captions = []
    for edge in layout["edges"]:
        source = next(attributes for _, _, key, attributes in display.edges(keys=True, data=True) if key == edge["id"])
        kind = source["kind"]
        color = "#875AB5" if kind in {"spouse", "former-spouse", "partner", "former-partner", "listed-companion"} else "#8095AA"
        if kind in {"sibling", "half-sibling", "step-sibling", "cousin", "possible-same-person"}:
            color = "#906A36"
        if kind == "same-person":
            color = "#B1A6C4"
        if research and source.get("research_flag"):
            color = "#A87634"
        dashed = source["status"] in {"unresolved", "family-reported"} or source.get("research_flag")
        style = ":" if kind == "same-person" else "--" if dashed else "-"
        segments = []
        for operation in edge.get("_draw_", []):
            if operation["op"] in {"b", "B", "L"}:
                segments.extend(
                    ((float(a[0]), float(a[1])), (float(b[0]), float(b[1])))
                    for a, b in zip(operation["points"], operation["points"][1:])
                    if a != b
                )
            if operation["op"] in {"b", "B"}:
                points = operation["points"]
                path = PlotPath(points, [PlotPath.MOVETO] + [PlotPath.CURVE4] * (len(points) - 1))
                ax.add_patch(
                    PathPatch(
                        path,
                        fill=False,
                        edgecolor=color,
                        linewidth=1.4 if color == "#875AB5" else 1.1,
                        linestyle=style,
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
                    linestyle=style,
                    zorder=1,
                )
        for operation in edge.get("_ldraw_", []):
            if operation["op"] == "T":
                caption = ax.text(
                    *operation["pt"],
                    operation["text"],
                    fontsize=10,
                    color="#775425",
                    ha="center",
                    va="baseline",
                    bbox={"facecolor": "#F7F9FC", "edgecolor": "none", "pad": 1},
                    zorder=3,
                )
                if source.get("owner_caption"):
                    branch_captions.append(BranchCaption(caption, tuple(segments)))
    boxes = []
    couple_captions = []
    for node in layout["objects"]:
        if "pos" not in node:
            continue
        key = node["name"]
        record = display.nodes[key]
        x, y = map(float, node["pos"].split(","))
        if record["node_type"] == "drawing-stem":
            continue
        if record["node_type"] in {"household", "partnership"}:
            ax.scatter([x], [y], s=10, color="#875AB5", zorder=3)
            if caption := record.get("relationship_label"):
                width_pt, height_pt = float(node["width"]) * 72, float(node["height"]) * 72
                reserved = FancyBboxPatch(
                    (x - width_pt / 2, y - height_pt / 2),
                    width_pt,
                    height_pt,
                    boxstyle="square,pad=0",
                    facecolor="none",
                    edgecolor="none",
                )
                ax.add_patch(reserved)
                text = ax.text(
                    x,
                    y + 6,
                    caption,
                    ha="center",
                    va="bottom",
                    fontsize=NODE_FONT_SIZE,
                    color="#665987",
                    linespacing=1.2,
                    bbox={"facecolor": "#F7F9FC", "edgecolor": "none", "pad": 1},
                    zorder=5,
                )
                boxes.append((reserved, text))
                couple_captions.append(text)
            continue
        width_pt, height_pt = float(node["width"]) * 72, float(node["height"]) * 72
        fill, border = SHADES[record["status"]]
        needs_review = research and record.get("research_flag", False)
        if needs_review:
            fill, border = "#FFF3DB", "#A87634"
        highlighted = record.get("person_id", key) == "tree-proband"
        if highlighted:
            fill = "#1C415D"
            if not needs_review:
                border = fill
        box = FancyBboxPatch(
            (x - width_pt / 2, y - height_pt / 2),
            width_pt,
            height_pt,
            boxstyle="round,pad=0,rounding_size=5",
            facecolor=fill,
            edgecolor=border,
            linewidth=1.4 if needs_review else 0.9,
            linestyle="--" if needs_review else "-",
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
            color="white" if highlighted else "#182C44",
            weight="semibold" if highlighted else "normal",
            linespacing=1.1,
            zorder=5,
            url=node.get("URL"),
        )
        boxes.append((box, text))
    fig.legend(
        handles=(
            [
                Line2D([0], [0], color="#A87634", lw=1.4, ls="--", label="Unconfirmed or citation-limited (see register)"),
                Line2D([0], [0], color="#8095AA", lw=1.1, label="Recorded context; corroboration not certified"),
                Line2D([0], [0], color="#875AB5", lw=1.8, label="Partner / household junction"),
            ]
            if research
            else [
                Line2D([0], [0], color="#875AB5", lw=1.8, label="Partner or named companion"),
                Line2D([0], [0], color="#8095AA", lw=1.1, label="Sourced ancestry / household"),
                Line2D([0], [0], color="#8095AA", lw=1.1, ls="--", label="Family-reported or provisional"),
                Line2D([0], [0], color="#906A36", lw=1.1, label="Lateral relationship / identity lead"),
            ]
        )
        + ([Line2D([0], [0], color="#B1A6C4", lw=1.1, ls=":", label="Same person in another household")] if chronological else []),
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
    moved = place_branch_captions(ax, renderer, tuple(branch_captions), tuple(box.get_window_extent(renderer) for box, _ in boxes))
    logging.info("Placed %d ancestry-owner captions, relocating %d beside their own branches", len(branch_captions), moved)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    # Card containment alone missed duplicated relationship captions. Each pair
    # owns one measured label, checked against every graph label after routing.
    assert len(couple_captions) == sum(bool(record.get("relationship_label")) for _, record in display.nodes(data=True))
    clearance = renderer.points_to_pixels(2)
    for caption in couple_captions + [branch.text for branch in branch_captions]:
        bounds = caption.get_window_extent(renderer).padded(clearance)
        assert fig.bbox.contains(*bounds.min) and fig.bbox.contains(*bounds.max), caption.get_text()
        collisions = [other.get_text() for other in ax.texts if other is not caption and bounds.overlaps(other.get_window_extent(renderer))]
        assert not collisions, (caption.get_text(), collisions)
    # Complete family chronologies can be taller than their generation views.
    # Bound raster memory while keeping the full text and geometry in SVG.
    inches = fig.get_size_inches()
    raster_dpi = min(240, (70_000_000 / (inches[0] * inches[1])) ** 0.5)
    for extension in ("svg", "png"):
        path = destination / f"{stem}.{extension}"
        fig.savefig(path, dpi=raster_dpi, metadata={"Date": None} if extension == "svg" else {})
        if extension == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)
    return raster_dpi


SHADES = {
    "documented": ("#E8F4EF", "#6DAD98"),
    "transcription-supported": ("#E5EEF8", "#6B8CB0"),
    "family-reported": ("#FFF3DB", "#C79A4D"),
    "unresolved": ("#EDF1F6", "#98AAC0"),
    "record-named": ("#E5EEF8", "#6B8CB0"),
    "tree-anchor": ("#E8F4EF", "#6DAD98"),
}
