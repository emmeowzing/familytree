"""
Render every branch as paginated household diagrams with readable labels.

Households are navigation groups. Only the identified child is connected to an
ancestral household; a child's spouse is never silently assigned those parents.
"""

from __future__ import annotations

import json
import logging
import textwrap
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from kinship.paths import data_root, repository_root
from kinship.tools.plot_labels import NODE_FONT_SIZE, check_labels, save_figure


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run render in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "kinship-households"
    matplotlib.rcParams["svg.fonttype"] = "none"

    ROOT = repository_root(root)
    archive = data_root(ROOT)
    (ROOT / "studies/households").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    data = json.loads((archive / "family.json").read_text())
    extra = json.loads((archive / "studies/network-overrides.json").read_text())
    labels = {key: name for members in extra["couples"].values() for key, name in members}
    manifest = {}
    for branch in data["branches"]:
        nodes = {node["id"]: node for node in branch["people"]}
        # Join both folder ancestry and explicit person-level parentage. A person
        # already shown as somebody's child can still be a parent in another panel.
        member_nodes = {
            member_id: node for node in nodes.values() for member_id, _ in extra["couples"].get(node["id"], [[node["id"], node["label"]]])
        }
        visible_people = member_nodes | {node["id"]: node for node in extra.get("relationship_nodes", [])}
        groups = []
        expected_edges = set()
        rendered_edges = set()
        for node in nodes.values():
            parent_ids = {key for key, _ in extra["couples"].get(node["id"], [[node["id"], node["label"]]])}
            children_by_person = {}
            for child in nodes.values():
                if child.get("parent") == node["id"]:
                    person = extra.get("lineage_person", {}).get(child["id"], child["id"])
                    children_by_person[person] = {**child, "display_person": person}
            explicit = {}
            for edge in extra["extra_edges"]:
                if edge["kind"] == "parent-child" and edge["a"] in parent_ids and edge["b"] in visible_people:
                    explicit.setdefault(edge["b"], []).append(edge)
                    expected_edges.add((edge["a"], edge["b"]))
            for person, edges in explicit.items():
                # A couple panel must never imply an unsourced second parent.
                if {edge["a"] for edge in edges} != parent_ids:
                    raise ValueError(f"Partial-couple parentage needs an individual panel: {node['id']} -> {person}")
                statuses = {edge["status"] for edge in edges}
                status = next(iter(statuses)) if len(statuses) == 1 else "unresolved"
                children_by_person[person] = {**visible_people[person], "display_person": person, "status": status}
                rendered_edges.update((edge["a"], person) for edge in edges)
            if children_by_person:
                groups.append((node, list(children_by_person.values())))
        shown = {node["id"] for node, children in groups} | {child["id"] for node, children in groups for child in children}
        for node in nodes.values():
            if node["id"] not in shown:
                groups.append((node, []))
                shown.add(node["id"])
        assert set(nodes) <= shown, set(nodes) - shown
        assert rendered_edges == expected_edges, expected_edges - rendered_edges
        pages = []
        for page, offset in enumerate(range(0, len(groups), 2), 1):
            selected = groups[offset : offset + 2]
            heights = [max(2.3, len(children) * 0.62 + 0.9) for _, children in selected]
            height = sum(heights) + 2.2
            fig, ax = plt.subplots(figsize=(10.5, height), facecolor="#F7F9FC")
            ax.set(xlim=(0, 10), ylim=(sum(heights), 0))
            ax.axis("off")
            top = 0
            for (parent, children), panel_height in zip(selected, heights):
                center = top + panel_height / 2
                members = extra["couples"].get(parent["id"], [[parent["id"], parent["label"]]])
                parent_label = "\n".join(name for key, name in members)
                color = "#227D6A" if branch["id"] == "maternal-misso-paolini" else "#4668A2"
                ax.add_patch(FancyBboxPatch((0.2, center - 0.55), 3.35, 1.1, boxstyle="round,pad=.04", facecolor="white", edgecolor=color))
                ax.text(1.88, center, parent_label, ha="center", va="center", fontsize=NODE_FONT_SIZE, weight="bold", color=color)
                for index, child in enumerate(children):
                    y = top + 0.6 + index * 0.62
                    child_id = child.get("display_person", extra.get("lineage_person", {}).get(child["id"], child["id"]))
                    name = labels.get(child_id, child["label"])
                    ax.plot(
                        [3.6, 4.1, 4.1, 4.55],
                        [center, center, y, y],
                        color=color,
                        linewidth=1.1,
                        linestyle="-" if child["status"] == "documented" else "--",
                        zorder=0,
                    )
                    ax.text(4.68, y, textwrap.fill(name, 40), va="center", fontsize=NODE_FONT_SIZE, color="#183049")
                top += panel_height
                if top < sum(heights):
                    ax.axhline(top, color="#DCE5EF", linewidth=0.8)
            fig.text(0.06, 1 - 0.42 / height, branch["title"], fontsize=19, weight="bold", color="#183049")
            fig.text(0.06, 1 - 0.83 / height, "Which children are linked to each parent or household?", fontsize=11, color="#41546A")
            fig.text(
                0.06,
                0.55 / height,
                f"Page {page} of {(len(groups) + 1) // 2}   |   Solid: documented   |   Dashed: transcription, family report or unresolved",
                fontsize=10,
                color="#41546A",
            )
            fig.text(
                0.06,
                0.23 / height,
                "Only the identified child is connected. See profiles for spouses, dates, sources and disputed identities.",
                fontsize=9,
                color="#41546A",
            )
            fig.subplots_adjust(left=0.035, right=0.965, top=1 - 1.2 / height, bottom=1 / height)
            check_labels(fig)
            stem = branch["id"] + (f"-{page:02d}" if page > 1 else "")
            for ext in ("png", "svg"):
                save_figure(fig, ROOT / "studies/households" / f"{stem}.{ext}")
            plt.close(fig)
            pages.append(stem)
        manifest[branch["id"]] = pages
        logging.info("Rendered %s: %d household pages covering %d entries", branch["id"], len(pages), len(shown))
    (ROOT / "studies/households/pages.json").write_text(json.dumps(manifest, indent=2) + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
