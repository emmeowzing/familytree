"""Regenerate country counts and the expandable kinship network."""

from __future__ import annotations

import csv
import json
import logging
from collections import Counter
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx

from kinship.paths import data_root, repository_root
from kinship.relationships import Relationship, relationship_rows
from kinship.research import CONVERTER
from kinship.tools.plot_labels import NODE_FONT_SIZE, check_labels
from kinship.tools.render_complete_kinship import render_complete_kinship
from kinship.tools.render_kinship_tree import render_kinship_tree
from kinship.tools.render_relatives import render_relatives
from kinship.topology import load_topology


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run render studies in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "family-history"

    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Rendering birthplace counts and kinship overview")

    base = repository_root(root)
    archive = data_root(base)
    load_topology(archive)
    study = base / "studies"
    country = study / "country-density"
    country.mkdir(parents=True, exist_ok=True)
    with (archive / "studies/country-density/birthplaces.csv").open() as s:
        rows = list(csv.DictReader(s))
    assert len(rows) == len({x["id"] for x in rows}), "Country counts must not duplicate a person"
    counts = Counter((row["country"], row["branch"]) for row in rows)
    countries = list(dict.fromkeys(row["country"] for row in rows))
    branches = {"maternal": "#197B68", "paternal": "#405C8C"}
    fig, ax = plt.subplots(figsize=(9, 4.4))
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    left = [0] * len(countries)
    for branch, color in branches.items():
        vals = [counts[c, branch] for c in countries]
        if any(vals):
            ax.barh(countries, vals, left=left, color=color, label=branch.title(), height=0.46)
        left = [a + b for a, b in zip(left, vals)]
    for y, x in enumerate(left):
        ax.text(x + 0.13, y, str(x), va="center", color="#172841", weight="bold", fontsize=NODE_FONT_SIZE)
    ax.set_xlim(0, max(left) + 2)
    ax.invert_yaxis()
    ax.set_xlabel("Identified people with a sourced birthplace")
    ax.tick_params(length=0, labelsize=NODE_FONT_SIZE)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", alpha=0.21)
    ax.set_axisbelow(True)
    fig.legend(frameon=False, loc="upper right", bbox_to_anchor=(0.94, 0.86), ncol=2)
    fig.text(0.1, 0.96, "Recorded family birthplaces", fontsize=19, weight="bold", va="top", color="#172841")
    fig.text(0.1, 0.88, "Where were the people with sourced birthplaces born?", fontsize=10, va="top", color="#526178")
    fig.text(
        0.1,
        0.04,
        "Record counts, not ancestry percentages. Original and transcribed birthplaces; unresolved candidates excluded.",
        fontsize=8,
        color="#526178",
    )
    fig.subplots_adjust(left=0.20, right=0.94, top=0.79, bottom=0.20)
    check_labels(fig)
    for ext in ("png", "svg"):
        figure_path = country / f"country-density.{ext}"
        fig.savefig(figure_path, dpi=170, metadata={"Date": None} if ext == "svg" else {})
        if ext == "svg":
            figure_path.write_text("\n".join(line.rstrip() for line in figure_path.read_text().splitlines()) + "\n")
    plt.close(fig)

    network = study / "kinship-network"
    network.mkdir(parents=True, exist_ok=True)
    data = json.loads((archive / "family.json").read_text())
    G = nx.MultiGraph()
    generation_links = []
    couples = json.loads((archive / "studies/network-overrides.json").read_text())
    for branch in data["branches"]:
        for n in branch["people"]:
            id = n["id"]
            G.add_node(id, label=n["label"], status=n["status"], branch=branch["id"], folder=n.get("folder", ""))
            if id in couples["couples"]:
                G.nodes[id].update(label="", status="junction")
                for child, label in couples["couples"][id]:
                    G.add_node(child, label=label, status=n["status"], branch=branch["id"], folder=n.get("folder", ""))
                    G.add_edge(child, id, status=n["status"], kind="household")
                    generation_links.append((child, id, 0))
        for n in branch["people"]:
            if n.get("parent"):
                # An ancestral household connects to its actual child, not that child's spouse.
                child = couples.get("lineage_person", {}).get(n["id"], n["id"])
                G.add_edge(n["parent"], child, status=n["status"], kind="parent-child")
                generation_links.append((child, n["parent"], 1))
    for n in couples.get("candidate_nodes", []):
        G.add_node(n["id"], label=n["label"], status="unresolved", branch=n["branch"], folder="")
    # The established ancestor layout has a narrower contract than the evidence
    # graph. New descendants and partial relationships get their own typed pages.
    ancestry_nodes = set(G) | {"tree-proband"}
    current_nodes = set()
    for n in couples.get("relationship_nodes", []):
        assert n["id"] not in G, n
        G.add_node(n["id"], label=n["label"], status=n["status"], branch=n["branch"], folder=n.get("folder", ""))
        if n["id"] not in ancestry_nodes:
            current_nodes.add(n["id"])
    for e in couples.get("extra_edges", []):
        assert e["a"] in G and e["b"] in G, e
        G.add_edge(
            e["a"],
            e["b"],
            status=e["status"],
            kind=e["kind"],
            relation_from=e["a"],
            relation_to=e["b"],
            sources=",".join(e.get("sources", [])),
            label=e.get("label", ""),
            basis=e.get("basis", ""),
            date=e.get("date", ""),
        )
        if e["kind"] in {"spouse", "sibling", "possible sibling"}:
            generation_links.append((e["b"], e["a"], 0))
        elif e["kind"] in {"parent-child", "reported father", "possible parent of Thomas"}:
            generation_links.append((e["b"], e["a"], 1))
    nx.write_graphml(G, network / "kinship-network.graphml")
    ancestry = nx.Graph(G.subgraph(ancestry_nodes))
    ancestry_links = [link for link in generation_links if link[0] in ancestry and link[1] in ancestry]
    render_kinship_tree(ancestry, network, ancestry_links)
    render_complete_kinship(ancestry, network, ancestry_links, couples.get("lineage_person", {}))
    names = {key: value["label"] for key, value in G.nodes(data=True)}
    statements = CONVERTER.structure(couples.get("extra_edges", []), list[Relationship])
    rows = relationship_rows(names, statements, frozenset(current_nodes))
    render_relatives(rows, names, frozenset(current_nodes), study / "current-relatives")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
