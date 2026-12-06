"""
Render countries and travellers without presenting census origins as routes.

The graph preserves each observation separately, including competing identity
assessments. Repeated observations are not deduplicated into invented journeys.
"""

from __future__ import annotations

import logging
import textwrap
from collections import defaultdict
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from kinship.analysis.travel import load_records
from kinship.presentation.labels import NODE_FONT_SIZE, check_labels, save_figure
from kinship.research.inventory import inventory
from kinship.storage.paths import repository_root

LOGGER = logging.getLogger("kinship.analysis.travel")


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Render country and traveller evidence from the selected source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after validated graph and figure output.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    root = repository_root(root)
    rows = load_records(root)
    people = {person.id: person for person in inventory(root)}
    destination = root / "studies/travel"
    destination.mkdir(parents=True, exist_ok=True)
    LOGGER.info("Rendering %d observations, preserving candidate identity and unknown routes", len(rows))

    graph = nx.MultiDiGraph()
    by_person = defaultdict(list)
    for row in rows:
        by_person[row.person_id].append(row)
        graph.add_node(row.person_id, kind="person", label=people[row.person_id].name)
        # Geographic normalization does not change the original country wording.
        origin = "Germany" if row.origin == "Bavaria" else row.origin
        context = "country:" + origin
        target = "country:" + row.destination
        graph.add_node(context, kind="country", label=origin)
        graph.add_node(target, kind="country", label=row.destination)
        evidence = dict(observation=row.id, identity=row.identity, date=row.date, sources=", ".join(row.sources))
        graph.add_edge(context, row.person_id, relation=row.origin_role, recorded_country=row.origin, **evidence)
        graph.add_edge(row.person_id, target, relation=row.kind, vessel=row.vessel, arrival=row.arrival, **evidence)
        if row.departure_country != "Unknown":
            departure = "country:" + row.departure_country
            graph.add_node(departure, kind="country", label=row.departure_country)
            graph.add_edge(departure, row.person_id, relation="embarkation", port=row.departure, **evidence)
    nx.write_graphml(graph, destination / "travel.graphml")

    # Order by recorded origin, then by name. Countries and people each occur
    # once; source observations remain separate edges in the exported graph.
    def origin_key(person):
        countries = ["Germany" if row.origin == "Bavaria" else row.origin for row in by_person[person]]
        return (min(countries), people[person].name, person)

    ordered = sorted(by_person, key=origin_key)
    positions = {person: (6.0, len(ordered) - i - 1) for i, person in enumerate(ordered)}
    origins = sorted({node for node in graph if node.startswith("country:") and node != "country:United States"})
    for i, node in enumerate(origins):
        positions[node] = (1.5, (len(ordered) - 1) * (1 - i / max(1, len(origins) - 1)))
    positions["country:United States"] = (10.5, (len(ordered) - 1) / 2)
    matplotlib.use("Agg")
    matplotlib.rcParams.update({"svg.hashsalt": "kinship-travel", "svg.fonttype": "none"})
    fig, ax = plt.subplots(figsize=(18, max(9, len(ordered) * 1.5)))
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    ax.set(xlim=(0, 12), ylim=(-0.7, len(ordered) - 0.3))
    ax.axis("off")
    fig.subplots_adjust(left=0.04, right=0.96, top=0.82, bottom=0.15)
    fig.text(0.04, 0.95, "Travel and migration evidence", fontsize=22, weight="bold", color="#183049")
    fig.text(
        0.04, 0.90, "Which countries, travellers and crossings are actually named in the surviving records?", fontsize=11, color="#41546A"
    )

    rendered = set()
    for a, b, data in graph.edges(data=True):
        relation = data["relation"]
        style = "context" if relation in {"birthplace", "last-residence", "recorded-country"} else data["identity"]
        token = (a, b, style)
        if token in rendered:
            continue
        rendered.add(token)
        color = {"context": "#8B98A8", "candidate": "#A87525", "matched": "#197B68"}[style]
        start, end = positions[a], positions[b]
        start = (start[0] + (1.0 if a.startswith("country:") else 1.6), start[1])
        end = (end[0] - (1.0 if b.startswith("country:") else 1.6), end[1])
        ax.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-" if style == "context" else "-|>",
                connectionstyle="arc3,rad=0.05" if style == "candidate" else "arc3,rad=0",
                linestyle={"context": ":", "candidate": "--", "matched": "-"}[style],
                color=color,
                linewidth=1.4,
                mutation_scale=12,
                zorder=1,
            )
        )
    boxes = []
    for node, (x, y) in positions.items():
        is_country = node.startswith("country:")
        label = graph.nodes[node]["label"]
        if not is_country:
            observations = by_person[node]
            details = []
            for row in sorted(observations, key=lambda item: (item.date, item.id)):
                prefix = "Candidate" if row.identity == "candidate" else "Census report"
                details.append(f"{prefix}: {row.date.split(' ')[0]}")
                if row.kind == "manifest":
                    details.append(row.vessel)
            label = "\n".join(textwrap.wrap(label, 30) + details)
        elif node == "country:Germany":
            label += "\nBavaria in S58"
        width, height = (2.0, 0.65) if is_country else (3.2, 0.84)
        box = FancyBboxPatch(
            (x - width / 2, y - height / 2),
            width,
            height,
            boxstyle="round,pad=0.02",
            facecolor="#E5EEF8" if is_country else "#E8F4EF",
            edgecolor="#6B8CB0",
            zorder=3,
        )
        ax.add_patch(box)
        artist = ax.text(x, y, label, ha="center", va="center", fontsize=NODE_FONT_SIZE, color="#183049", zorder=4)
        boxes.append((box, artist))
    fig.legend(
        handles=[
            Line2D([0], [0], color="#197B68", label="Census-reported immigration year"),
            Line2D([0], [0], color="#A87525", linestyle="--", label="Manifest with unresolved family identity"),
            Line2D([0], [0], color="#8B98A8", linestyle=":", label="Country context, not a route"),
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.07),
        ncol=3,
        frameon=False,
        fontsize=11,
    )
    fig.text(
        0.04,
        0.035,
        f"{len(rows)} observations, {len(by_person)} people. No confirmed outbound or return journey yet. Unknown ports and vessels remain unknown.",
        fontsize=11,
        color="#41546A",
    )
    renderer = check_labels(fig)
    for box, artist in boxes:
        boundary = box.get_window_extent(renderer)
        text_box = artist.get_window_extent(renderer)
        assert artist.get_fontsize() == NODE_FONT_SIZE
        assert boundary.contains(text_box.x0, text_box.y0) and boundary.contains(text_box.x1, text_box.y1), artist.get_text()
    for extension in ("svg", "png"):
        save_figure(fig, destination / f"travel.{extension}")
    plt.close(fig)
    lines = [
        "# Travel and migration evidence",
        "",
        "Countries and travellers are separate nodes. Solid green links preserve census-reported immigration years; amber dashed links are manifests whose family identity remains unresolved. Dotted grey links show country context, not a physical route.",
        "",
        "[![Countries and travellers](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/travel/travel.png)](travel.svg)",
        "",
        "[SVG](travel.svg) | [GraphML with every observation](travel.graphml) | [Structured evidence](../../pkg/kinship-data/src/kinship_data/research/travel.json) | [Search scope and port coverage](../../pkg/kinship-data/src/kinship_data/research/immigration.md)",
        "",
        "## Evidence table",
        "",
        "Observations are not unique journey counts. In particular, the two John Fackler records may concern one migration. Germany is a geographic grouping for Bavaria in S58; the original country wording remains in the data. No outbound or return journey has been established.",
        "",
        "| Traveller | Date | Evidence and identity | Departure | Arrival | Vessel | Original or source |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        images = ", ".join(f"[image {i + 1}](../../pkg/kinship-data/src/kinship_data/{path})" for i, path in enumerate(row.images))
        source = ", ".join(row.sources)
        lines.append(
            f"| {row.recorded_name} | {row.date} | {row.kind}; {row.identity} | {row.departure} | {row.arrival} | {row.vessel} | {source}"
            + (f"; {images}" if images else " (transcription; original pending)")
            + " |"
        )
    lines += [
        "",
        "## Reproduce",
        "",
        "From the repository root, with the locked Poetry environment installed:",
        "",
        "```sh",
        "poetry run kinship --root . travel",
        "poetry run kinship-study travel",
        "```",
        "",
        "Add `--debug` to the renderer for diagnostic logs on stderr. Every country/person label uses the shared 11-point size; the renderer checks label collisions and box containment.",
    ]
    (destination / "README.md").write_text("\n".join(lines) + "\n")
    return 0
    LOGGER.info("Rendered %d country/person nodes and %d evidence edges", len(graph), graph.number_of_edges())


if __name__ == "__main__":
    main()
