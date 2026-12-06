"""Render the separate Fackler evidence and candidate graph."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx

from kinship.domain.layout import ResearchCluster
from kinship.presentation.labels import NODE_FONT_SIZE, check_labels, save_figure
from kinship.storage.paths import data_root, repository_root
from kinship.storage.schema import Codec


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run render fackler leads in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "fackler-leads"

    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Rendering the separate Fackler candidate graph")

    root = repository_root(root)
    folder = root / "studies/fackler-leads"
    folder.mkdir(parents=True, exist_ok=True)
    data = Codec(ResearchCluster).read(data_root(root) / "studies/fackler-leads/relationships.json")
    graph = nx.Graph()
    for key, node in data.nodes.items():
        graph.add_node(key, label=node.label, status=node.status, next=node.next)
    for edge in data.edges:
        assert edge.a in graph and edge.b in graph
        graph.add_edge(edge.a, edge.b, relation=edge.wording, confidence=edge.status, sources=" ".join(edge.sources))
    assert set(graph["john-fackler"]) == {"jonathan-jr", "mary-cook"}, "Retain the cited parental bridge"
    assert all(node["next"] for _, node in graph.nodes(data=True))
    nx.write_graphml(graph, folder / "fackler-leads.graphml")

    positions = {
        "jonathan-sr": (2.0, 5.5),
        "elizabeth-older": (4.0, 5.5),
        "charles-dayworker": (7.3, 5.5),
        "hannah-fisher": (9.3, 5.5),
        "mary-cook": (3.5, 3.3),
        "jonathan-jr": (1.5, 3.3),
        "leonard": (6.5, 3.3),
        "elizabeth-dayworker": (8.5, 3.3),
        "john-1903": (6.3, 1.2),
        "john-p-1903": (8.5, 1.2),
        "dorothy": (1.5, 1.2),
        "john-fackler": (3.5, 1.2),
        "j-arthur-elson": (10.7, 1.2),
    }
    # Keep long relationship labels separated at the shared readable font size.
    fig, ax = plt.subplots(figsize=(40, 14))
    fig.patch.set_facecolor("#f7f9fc")
    ax.set_facecolor("#f7f9fc")
    for confidence, color, style in [
        ("documented", "#216554", "solid"),
        ("transcription-supported", "#627791", "dashed"),
        ("unresolved", "#aa762a", "dotted"),
    ]:
        es = [(a, b) for a, b, d in graph.edges(data=True) if d["confidence"] == confidence]
        nx.draw_networkx_edges(graph, positions, edgelist=es, edge_color=color, style=style, width=1.8, ax=ax)
        labels = {
            (a, b): graph[a][b]["relation"]
            for a, b in es
            if ("mother" not in graph[a][b]["relation"] and "father" not in graph[a][b]["relation"])
        }
        nx.draw_networkx_edge_labels(
            graph,
            positions,
            edge_labels=labels,
            rotate=False,
            font_size=NODE_FONT_SIZE,
            font_color="#405267",
            bbox={"alpha": 0.95, "color": "#f7f9fc", "pad": 2},
            ax=ax,
        )
    for key, (x, y) in positions.items():
        node = graph.nodes[key]
        color = {"record-named": "#316a7b", "unresolved": "#947042", "tree-anchor": "#197b68"}[node["status"]]
        ax.scatter(x, y, s=110, color=color, zorder=4)
        # Use two short lines on directory labels.
        label = node["label"].replace(" (1903 directory)", "\n(1903 directory)").replace(" (surname unknown)", "\n(surname unknown)")
        ax.annotate(
            label,
            (x, y),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
            fontsize=NODE_FONT_SIZE,
            color="#182b40",
            bbox={"facecolor": "#f7f9fc", "edgecolor": "none", "pad": 2},
            zorder=5,
        )
    ax.set(xlim=(0, 12.2), ylim=(0.3, 6.2))
    ax.axis("off")
    fig.text(0.08, 0.94, "Albion Fackler leads", fontsize=22, weight="bold", color="#183049")
    fig.text(0.08, 0.891, "Which Fackler identities have sourced links, and which remain unconnected?", fontsize=11, color="#405267")
    fig.text(
        0.08,
        0.063,
        "Solid: original record  •  Dashed: transcription  •  Dotted: identity hypothesis  •  Isolated nodes: no link asserted",
        fontsize=10,
        color="#405267",
    )
    fig.subplots_adjust(left=0.08, right=0.95, top=0.85, bottom=0.10)
    check_labels(fig)
    save_figure(fig, folder / "fackler-leads.svg")
    save_figure(fig, folder / "fackler-leads.png")
    plt.close(fig)
    logging.info("Rendered %d candidates and anchors", len(graph))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
