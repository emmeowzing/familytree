"""
Render the complete evidence graph with independent identities and parallel claims.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import textwrap
from itertools import combinations
from pathlib import Path

import graphviz
import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as PlotPath

from kinship.hierarchy import ancestor_ids, hierarchy_levels
from kinship.topology import Topology

PALETTE = {
    "maternal-misso-paolini": "#227D6A",
    "paternal-doyle": "#4668A2",
    "both": "#665987",
    "fackler-leads": "#986623",
}
PARENT_KINDS = {"parent-child", "biological-parent-child", "adoptive-parent-child", "foster-parent-child", "step-parent-stepchild"}
SYMMETRIC_KINDS = {
    "spouse",
    "former-spouse",
    "partner",
    "former-partner",
    "sibling",
    "half-sibling",
    "step-sibling",
    "cousin",
    "co-resident",
    "business-associate",
    "possible-same-person",
    "household-association",
}

SHADES = {
    "documented": ("#E8F4EF", "#6DAD98"),
    "transcription-supported": ("#E5EEF8", "#6B8CB0"),
    "family-reported": ("#FFF3DB", "#C79A4D"),
    "unresolved": ("#EDF1F6", "#98AAC0"),
    "record-named": ("#E5EEF8", "#6B8CB0"),
    "tree-anchor": ("#E8F4EF", "#6DAD98"),
}


def evidence_graph(topology: Topology) -> nx.MultiDiGraph:
    """
    Project all people, household memberships and source-bound edges without merging claims.

    Args:
        topology (Topology): Complete validated archive topology, unchanged by projection.

    Returns:
        nx.MultiDiGraph: Newly owned graph; source selectors are stable multiedge keys.
    """
    graph = nx.MultiDiGraph()
    for person in topology.people:
        graph.add_node(person.id, label=person.name, status=person.status, branch=person.branch, folder=person.folder, node_type="person")
    for household in topology.households:
        graph.add_node(household.id, label="Household", status="junction", branch="", folder="", node_type="household")
        for member in household.members:
            graph.add_edge(
                member,
                household.id,
                key=f"{household.input}/{member}",
                kind="household",
                status="documented",
                sources="",
                label="Membership only",
                input=household.input,
                layer="membership",
                basis="Layout membership, not an inferred marriage",
                date="",
            )
    for link in topology.lineage:
        graph.add_edge(
            link.ancestor,
            link.child,
            key=link.input,
            kind="ancestry-layout",
            status=link.status,
            sources=",".join(link.sources),
            label="Ancestry layout",
            input=link.input,
            layer="lineage",
            basis="Original directory lineage; no extra biological-parent claim",
            date="",
        )
    for claim in topology.relationships:
        relation = claim.relationship
        graph.add_edge(
            relation.a,
            relation.b,
            key=claim.input,
            kind=relation.kind,
            status=relation.status,
            sources=",".join(relation.sources),
            label=relation.label,
            input=claim.input,
            layer="claim",
            basis=relation.basis,
            date=relation.date,
        )
    return graph


def presentation_graph(graph: nx.MultiDiGraph) -> tuple[nx.MultiDiGraph, dict[str, dict]]:
    """
    Bundle repeat lines and supported paths while retaining a receipt for every source edge.

    The input remains unchanged. Non-person fanout connectors explicitly represent
    unassigned intervening generations; they never stand in for a named parent.
    """
    display = nx.MultiDiGraph()
    display.add_nodes_from(graph.nodes(data=True))
    accounting = {}
    grouped = {}
    ancestry = nx.DiGraph()
    household_paths = {}
    for left, right, key, edge in graph.edges(keys=True, data=True):
        if edge["layer"] == "lineage":
            if graph.nodes[left]["node_type"] == "household":
                for member, _, member_key, membership in graph.in_edges(left, keys=True, data=True):
                    if membership["layer"] == "membership":
                        ancestry.add_edge(member, right, keys=[member_key, key])
                        household_paths[member, right] = [member_key, key]
            else:
                ancestry.add_edge(left, right, keys=[key])
        elif edge["kind"] in {"parent-child", "biological-parent-child", "adoptive-parent-child"}:
            ancestry.add_edge(left, right, keys=[key])

    # Keep evidence status separate even when two sources describe the same pair.
    for left, right, key, edge in graph.edges(keys=True, data=True):
        kind = edge["kind"]
        if kind in {"parent-child", "biological-parent-child", "adoptive-parent-child"} and (left, right) in household_paths:
            accounting[key] = {"mode": "shared household ancestry path", "source_path": household_paths[left, right]}
            continue
        path = []
        if kind in {"grandparent-grandchild", "great-grandparent-great-grandchild"} and left in ancestry and right in ancestry:
            try:
                candidate = nx.shortest_path(ancestry, left, right)
            except nx.NetworkXNoPath:
                candidate = []
            expected = 3 if kind == "grandparent-grandchild" else 4
            if len(candidate) == expected:
                path = [source for a, b in zip(candidate, candidate[1:]) for source in ancestry[a][b]["keys"]]
        if kind in {"sibling", "half-sibling"} and left in ancestry and right in ancestry:
            common = sorted(set(ancestry.predecessors(left)) & set(ancestry.predecessors(right)))
            if common:
                parent = common[0]
                path = ancestry[parent][left]["keys"] + ancestry[parent][right]["keys"]
        if path:
            accounting[key] = {"mode": "relationship retained in statement register; existing ancestry path shown", "source_path": path}
            continue
        a, b = sorted((left, right)) if kind in SYMMETRIC_KINDS else (left, right)
        signature = (a, b, kind, edge["status"])
        grouped.setdefault(signature, []).append((key, edge))

    pending = []
    fanouts = {}
    for (left, right, kind, status), entries in grouped.items():
        if kind in {"grandparent-grandchild", "great-grandparent-great-grandchild", "listed-grandchild"}:
            fanouts.setdefault((left, kind, status), []).append((right, entries))
        else:
            pending.append((left, right, entries))
    for index, ((left, kind, status), children) in enumerate(sorted(fanouts.items())):
        if len(children) == 1:
            right, entries = children[0]
            pending.append((left, right, entries))
            continue
        group = f"layout-descendants-{index}"
        generations = 3 if kind == "great-grandparent-great-grandchild" else 2
        label = "Great-grandchildren" if generations == 3 else "Grandchildren"
        if kind == "listed-grandchild":
            label = "Listed grandchildren"
        display.add_node(
            group,
            label=label + "\nParents not assigned",
            node_type="generation-group",
            branch=graph.nodes[left]["branch"],
            status=status,
            folder="",
            ancestor=left,
            delta=1,
        )
        all_entries = [entry for _, entries in children for entry in entries]
        pending.append((left, group, all_entries))
        pending.extend((group, right, entries) for right, entries in children)

    for index, (left, right, entries) in enumerate(pending):
        identifier = f"line-{index}"
        detail = dict(entries[0][1])
        keys = [key for key, _ in entries]
        detail["source_keys"] = keys
        detail["details"] = "\n".join(
            f"{key}: {edge['label'] or edge['kind']}; {edge['status']}; {edge['sources']}" for key, edge in entries
        )
        display.add_edge(left, right, key=identifier, **detail)
        for key in keys:
            accounting.setdefault(key, {"mode": "drawn bundle", "display_edges": []})["display_edges"].append(identifier)
    assert set(accounting) == {key for _, _, key in graph.edges(keys=True)}
    return display, accounting


def _render_view(topology: Topology, graph: nx.MultiDiGraph, destination: Path, archive: Path, stem: str, title: str) -> dict:
    """Write one source-accounted top-down hierarchy and return its coverage receipt."""
    display, accounting = presentation_graph(graph)
    hierarchy = hierarchy_levels(topology, "tree-proband")
    levels = {node: hierarchy.levels[node] for node in graph}
    for node, record in display.nodes(data=True):
        if record["node_type"] == "generation-group":
            levels[node] = levels[record["ancestor"]] + record["delta"]
    dot = graphviz.Digraph(stem, engine="dot", strict=False)
    dot.attr(
        bgcolor="#F7F9FC",
        rankdir="BT",
        nodesep="0.28",
        ranksep="1.05",
        splines="ortho",
        outputorder="edgesfirst",
        fontname="DejaVu Sans",
        fontsize="22",
        fontcolor="#183049",
        labelloc="t",
        pad="0.45",
        newrank="true",
        dpi="240",
    )
    dot.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fillcolor="white",
        fontname="DejaVu Sans",
        fontsize="14",
        margin="0.18,0.16",
        penwidth="1.4",
    )
    dot.attr("edge", fontname="DejaVu Sans", fontsize="10", color="#227D6A", fontcolor="#41546A", arrowsize="0.55", penwidth="1.4")
    for node, record in display.nodes(data=True):
        if record["node_type"] == "household":
            dot.node(node, label="", shape="point", width="0.10", color="#778697", tooltip=f"Household layout: {node}")
            continue
        label = "\n".join(textwrap.wrap(record["label"], 25, break_long_words=False, break_on_hyphens=False))
        if record["node_type"] == "generation-group":
            label = record["label"]
        if node in hierarchy.unplaced:
            label += "\nGeneration unplaced"
        attrs = {
            "label": graphviz.escape(label),
            "color": PALETTE.get(record["branch"], "#986623"),
            "tooltip": f"{node}: {record['status']}",
        }
        if record["status"] in {"unresolved", "family-reported"}:
            attrs["style"] = "rounded,filled,dashed"
        if record["node_type"] == "generation-group":
            attrs.update(shape="box", style="rounded,dashed", fontsize="11")
        if record["folder"]:
            attrs["URL"] = os.path.relpath(archive / record["folder"] / "README.md", destination)
        dot.node(node, **attrs)
    for level in sorted(set(levels.values())):
        with dot.subgraph(name=f"level_{level}") as rank:
            rank.attr(rank="same")
            for node in sorted(display):
                if levels[node] == level:
                    rank.node(node)
    compact = {
        "grandparent-grandchild": "G",
        "listed-grandchild": "listed G",
        "great-grandparent-great-grandchild": "GG",
        "step-parent-stepchild": "step",
        "spouse": "spouse",
        "former-spouse": "former spouse",
        "partner": "partner",
        "former-partner": "former partner",
        "listed-companion": "named",
        "possible-same-person": "identity?",
        "household-association": "household",
        "niece-nephew-aunt-uncle": "niece-aunt",
        "co-resident": "co-resident",
    }
    for left, right, key, edge in display.edges(keys=True, data=True):
        kind = edge["kind"]
        uncertain = edge["status"] in {"unresolved", "family-reported"}
        color = "#227D6A"
        if kind in {"spouse", "former-spouse", "partner", "former-partner", "listed-companion"}:
            color = "#665987"
        elif kind in {"sibling", "sibling-in-law", "half-sibling", "step-sibling", "cousin"}:
            color = "#4668A2"
        elif edge["layer"] == "membership":
            color = "#778697"
        if uncertain:
            color = "#A87634"
        forward = levels[right] > levels[left]
        dot.edge(
            left,
            right,
            id=key,
            xlabel=compact.get(kind, "")
            if "generation-group" not in {display.nodes[left]["node_type"], display.nodes[right]["node_type"]}
            else "",
            tooltip=edge["details"],
            style="dashed" if uncertain else "solid",
            color=color,
            constraint="true" if forward else "false",
            minlen=str(max(1, levels[right] - levels[left])),
            dir="none",
        )

    logging.info(
        "Computing %s: %d people, %d source edges, %d drawn lines",
        stem,
        sum(record["node_type"] == "person" for _, record in graph.nodes(data=True)),
        graph.number_of_edges(),
        display.number_of_edges(),
    )
    positioned = dot.pipe(format="dot").decode("utf-8")
    renderer = graphviz.Source(positioned, engine="neato")
    layout = json.loads(renderer.pipe(format="json", neato_no_op=2))
    nodes = {item["name"]: item for item in layout["objects"] if "pos" in item}
    assert set(nodes) == set(display), "Graphviz omitted a displayed node"
    assert len(layout["edges"]) == display.number_of_edges(), "Graphviz dropped a drawn bundle"
    x0, y0, x1, y1 = map(float, layout["bb"].split(","))
    bounds = {}
    for name, record in nodes.items():
        x, y = map(float, record["pos"].split(","))
        w, h = float(record["width"]) * 36, float(record["height"]) * 36
        bounds[name] = (x - w, y - h, x + w, y + h)
        assert x0 - 0.1 <= x - w <= x + w <= x1 + 0.1 and y0 - 0.1 <= y - h <= y + h <= y1 + 0.1, name
    for (left, a), (right, b) in combinations(bounds.items(), 2):
        assert not (a[0] < b[2] - 0.1 and b[0] < a[2] - 0.1 and a[1] < b[3] - 0.1 and b[1] < a[3] - 0.1), (left, right)
    for left, right in display.edges():
        if levels[left] < levels[right]:
            assert bounds[left][3] < bounds[right][1], (left, right, "generation order")

    (destination / f"{stem}.dot").write_text(dot.source)
    _export_original_style(layout, display, destination, stem, title)
    nx.write_graphml(graph, destination / f"{stem}.graphml")
    receipt = {
        "people": [node for node, record in graph.nodes(data=True) if record["node_type"] == "person"],
        "households": [node for node, record in graph.nodes(data=True) if record["node_type"] == "household"],
        "claims": [key for _, _, key, edge in graph.edges(keys=True, data=True) if edge["layer"] == "claim"],
        "lineage": [key for _, _, key, edge in graph.edges(keys=True, data=True) if edge["layer"] == "lineage"],
        "memberships": sum(edge["layer"] == "membership" for *_, edge in graph.edges(data=True)),
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "display_nodes": display.number_of_nodes(),
        "display_edges": display.number_of_edges(),
        "statement_accounting": accounting,
        "dot_sha256": hashlib.sha256((destination / f"{stem}.dot").read_bytes()).hexdigest(),
        "layout_bounds_points": [x0, y0, x1, y1],
        "node_bounds_points": bounds,
        "png_dpi": 240,
        "presentation": "original Matplotlib evidence palette and rounded cards; Graphviz geometry only",
        "rank_direction": "current-to-earliest-top-down",
        "layout_levels": levels,
        "unplaced": sorted(set(hierarchy.unplaced) & set(graph)),
        "layout_conflicts": list(hierarchy.conflicts),
    }
    receipt_name = "coverage.json" if stem == "kinship-network" else f"{stem}-coverage.json"
    (destination / receipt_name).write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def render_complete_kinship(topology: Topology, destination: Path, archive: Path) -> None:
    """
    Write historical ancestry and complete current-family views of the evidence.

    Args:
        topology (Topology): All registered identities and source-bound claims.
        destination (Path): Owned generated study directory.
        archive (Path): Data owner used for links to individual profiles.

    Returns:
        None: Writes two DOT/SVG/PNG/GraphML views, coverage and a statement register.

    Raises:
        AssertionError: Coverage, node bounds or top-down generation checks fail.
        graphviz.ExecutableNotFound: The declared native Graphviz dependency is unavailable.
    """
    destination.mkdir(parents=True, exist_ok=True)
    graph = evidence_graph(topology)
    ancestors = ancestor_ids(topology, "tree-proband") | {"tree-proband"}
    groups = {group.id for group in topology.households if set(group.members) <= ancestors}
    historical = graph.subgraph(ancestors | groups).copy()
    _render_view(topology, historical, destination, archive, "kinship-ancestors", "Historical ancestry with name-only current anchors")
    _render_view(topology, graph, destination, archive, "kinship-network", "Complete family network, including current relatives")
    lines = [
        "# Relationship statement register",
        "",
        "Every source edge remains in the complete GraphML. Coverage receipts map each statement to a drawn bundle or a retained ancestry path.",
        "",
        "| From | To | Relationship | Status | Sources | Source selector |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for left, right, key, edge in graph.edges(keys=True, data=True):
        lines.append(
            f"| {graph.nodes[left]['label']} | {graph.nodes[right]['label']} | {edge['label'] or edge['kind']} | {edge['status']} | {edge['sources']} | {key} |"
        )
    (destination / "statements.md").write_text("\n".join(lines) + "\n")
    for extension in ("svg", "png"):
        (destination / f"kinship-complete.{extension}").unlink(missing_ok=True)
    logging.info("Rendered both top-down hierarchies with complete source-edge accounting")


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
        if record["node_type"] == "household":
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
            fontsize=11 if record["node_type"] == "generation-group" else 14,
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
