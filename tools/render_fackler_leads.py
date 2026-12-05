"""Render the separate Fackler evidence and candidate graph."""

import json
import logging
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from plot_labels import check_labels, save_figure

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "fackler-leads"

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logging.info("Rendering the separate Fackler candidate graph")

folder = Path(__file__).resolve().parents[1] / "studies" / "fackler-leads"
data = json.loads((folder / "relationships.json").read_text())
graph = nx.Graph()
for key, node in data["nodes"].items():
    graph.add_node(key, **node)
for a, b, relation, confidence, sources in data["edges"]:
    assert a in graph and b in graph
    graph.add_edge(a, b, relation=relation, confidence=confidence, sources=sources)
assert graph.degree("john-fackler") == 0, "Main-tree identity needs direct evidence"
assert all(node["next"] for _, node in graph.nodes(data=True))
nx.write_graphml(graph, folder / "fackler-leads.graphml")

positions = {
    "jonathan-sr": (1.1, 4.4),
    "elizabeth-older": (3.1, 4.4),
    "charles-dayworker": (5.4, 4.4),
    "hannah-fisher": (7.5, 4.4),
    "mary-cook": (0.2, 2.5),
    "jonathan-jr": (2.0, 2.5),
    "leonard": (4.2, 2.5),
    "elizabeth-dayworker": (6.6, 2.5),
    "john-1903": (0.2, 0.5),
    "john-p-1903": (2.1, 0.5),
    "dorothy": (4.6, 0.5),
    "john-fackler": (7.1, 0.5),
}
fig, ax = plt.subplots(figsize=(13, 7))
fig.patch.set_facecolor("#f7f9fc")
ax.set_facecolor("#f7f9fc")
for confidence, color, style in [
    ("recorded", "#216554", "solid"),
    ("transcription", "#627791", "dashed"),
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
        font_size=8,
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
    ax.annotate(label, (x, y), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9, color="#182b40")
ax.set(xlim=(-0.6, 8.3), ylim=(-0.35, 5.05))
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
