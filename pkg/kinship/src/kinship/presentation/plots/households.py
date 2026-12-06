"""
Render all household and individual parentage panels on one complete canvas.
"""

from __future__ import annotations

import json
import logging
import textwrap
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from attrs import asdict
from matplotlib.patches import FancyBboxPatch

from kinship.graph.households import household_panels
from kinship.graph.topology import load_topology
from kinship.presentation.labels import NODE_FONT_SIZE, check_labels, save_figure
from kinship.storage.paths import repository_root


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Regenerate one household plot with exact person and parentage coverage.

    Args:
        root (Path | None): Explicit workspace, or the current source checkout.
        debug (bool): Whether to enable diagnostic audit logging on stderr.

    Returns:
        int: Zero after writing the complete plot and coverage manifest.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "kinship-households"
    matplotlib.rcParams["svg.fonttype"] = "none"
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    workspace = repository_root(root)
    topology = load_topology(workspace)
    panels = household_panels(topology)
    names = {person.id: person.name for person in topology.people}
    destination = workspace / "studies/households"
    destination.mkdir(parents=True, exist_ok=True)
    logging.info("Rendering %d household panels covering all %d people on one canvas", len(panels), len(names))

    # Pack complete panels into three columns within one figure. No family or
    # source claim is split across files, and individual parentage stays explicit.
    columns = 3
    width = columns * 10.5
    occupied = [0.0] * columns
    positions = []
    for panel in panels:
        panel_height = max(1.6, len(panel.children) * 0.72 + 0.9)
        column = min(range(columns), key=lambda index: (occupied[index], index))
        positions.append((panel, column * 10.5, occupied[column], panel_height))
        occupied[column] += panel_height + 0.25
    body_height = max(occupied, default=2.0)
    height = body_height + 2.2
    fig, ax = plt.subplots(figsize=(width, height), facecolor="#F7F9FC")
    try:
        ax.set(xlim=(0, width), ylim=(body_height, 0))
        ax.axis("off")
        colors = {"maternal-misso-paolini": "#227D6A", "paternal-doyle": "#4668A2", "both": "#665987"}
        for panel, left, top, panel_height in positions:
            center = top + panel_height / 2
            color = colors.get(panel.branch, "#986623")
            parent_label = "\n".join(textwrap.fill(names[person], 28) for person in panel.members)
            ax.add_patch(
                FancyBboxPatch((left + 0.2, center - 0.55), 3.35, 1.1, boxstyle="round,pad=.04", facecolor="white", edgecolor=color)
            )
            ax.text(left + 1.88, center, parent_label, ha="center", va="center", fontsize=NODE_FONT_SIZE, weight="bold", color=color)
            if not panel.children:
                ax.text(left + 4.68, center, "No child or ward link recorded", va="center", fontsize=10, color="#657386")
            for index, child in enumerate(panel.children):
                y = top + 0.6 + index * 0.72
                ax.plot(
                    [left + 3.6, left + 4.1, left + 4.1, left + 4.55],
                    [center, center, y, y],
                    color=color,
                    linewidth=1.1,
                    linestyle="-" if child.status == "documented" else "--",
                    zorder=0,
                )
                label = textwrap.fill(names[child.person_id], 38)
                if child.wording != "parent-child":
                    label += "\n" + textwrap.fill(child.wording, 42)
                ax.text(left + 4.68, y, label, va="center", fontsize=NODE_FONT_SIZE, color="#183049")
            ax.plot([left + 0.2, left + 10], [top + panel_height + 0.12] * 2, color="#DCE5EF", linewidth=0.8)
        fig.text(0.02, 1 - 0.42 / height, "Complete family households and parentage", fontsize=22, weight="bold", color="#183049")
        fig.text(
            0.02, 1 - 0.83 / height, "Which people and households have recorded child or care relationships?", fontsize=11, color="#41546A"
        )
        fig.text(
            0.02,
            0.55 / height,
            "Green: maternal | Blue: paternal | Purple: shared branch | Amber: unlinked research identity",
            fontsize=10,
            color="#41546A",
        )
        fig.text(
            0.02,
            0.23 / height,
            "Solid: documented | Dashed: qualified evidence. A person-specific claim never assigns their partner the same parentage.",
            fontsize=10,
            color="#41546A",
        )
        fig.subplots_adjust(left=0.01, right=0.99, top=1 - 1.2 / height, bottom=1 / height)
        check_labels(fig)
        for extension in ("png", "svg"):
            save_figure(fig, destination / f"households.{extension}")
    finally:
        plt.close(fig)
    manifest = {"stem": "households", "people": sorted(names), "panels": [asdict(panel) for panel in panels]}
    (destination / "coverage.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # Remove only superseded generated pages after the replacement passed its
    # source-coverage and geometry checks.
    for branch in ("maternal-misso-paolini", "paternal-doyle"):
        for extension in ("png", "svg"):
            (destination / f"{branch}.{extension}").unlink(missing_ok=True)
            for previous in destination.glob(f"{branch}-[0-9][0-9].{extension}"):
                previous.unlink()
    (destination / "pages.json").unlink(missing_ok=True)
    logging.info("Wrote one household plot with complete coverage")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
