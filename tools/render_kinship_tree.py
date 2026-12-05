"""Render the evidence graph as a top-down tree without changing relationships."""
from itertools import combinations
import json
import shlex
import subprocess
import textwrap

import networkx as nx

ROOT = "tree-proband"
LEFT = "maternal-link"
RIGHT = "doyle-start"


def _quote(value):
    return json.dumps(value, ensure_ascii=False)


def _graphviz(source, kind):
    return subprocess.check_output(
        ["dot", f"-T{kind}"], input=source.encode("utf-8")
    )


def render_kinship_tree(graph, destination):
    # Orient only the layout. Keep true relationship types and statuses in GraphML.
    branch_order = {LEFT: 0, RIGHT: 1}
    def key(node):
        n = graph.nodes[node]
        return (branch_order.get(node, 2), n["status"] != "junction", n["label"], node)
    spanning = nx.bfs_tree(graph, ROOT, sort_neighbors=lambda ns: sorted(ns, key=key))
    if len(spanning) != len(graph):
        raise ValueError("Every plotted kinship node must be reachable from the subject")

    depth = dict(nx.shortest_path_length(spanning, ROOT))
    lines = [
        'digraph Kinship {',
        'graph [rankdir=TB, ordering=out, nodesep=0.18, ranksep=0.58, pad=0.30,',
        '       splines=polyline, outputorder=edgesfirst, bgcolor="#F7F9FC",',
        '       label="Solid: documented   ·   Dashed: family-reported or provisional   ·   Violet: spouse link   ·   Small blue dot: household",',
        '       labelloc=b, labeljust=l, fontname="DejaVu Sans", fontsize=12, fontcolor="#3E5269"];',
        'node [shape=box, style="rounded,filled", margin="0.15,0.09",',
        '      fontname="DejaVu Sans", fontsize=12, fontcolor="#182C44", penwidth=1.15];',
        'edge [arrowhead=none, color="#687E95", penwidth=1.25];',
    ]
    colors = {
        'documented': ('#E8F4EF', '#6DAD98'),
        'family-reported': ('#FFF3DB', '#C79A4D'),
        'unresolved': ('#EDF1F6', '#98AAC0'),
    }
    for node in spanning:
        data = graph.nodes[node]
        node_id = _quote(node)
        if data["status"] == "junction":
            lines.append(f'{node_id} [shape=point, width=0.11, height=0.11, color="#4F6E8C", fillcolor="#4F6E8C", label=""];')
        elif node == ROOT:
            lines.append(f'{node_id} [label="You", fontsize=18, fillcolor="#1C415D", color="#1C415D", fontcolor=white, width=1.40];')
        else:
            fill, border = colors[data["status"]]
            label = {LEFT: "Maternal branch", RIGHT: "Paternal branch"}.get(node, data["label"])
            wrapped = "\n".join(textwrap.wrap(label, width=17, break_long_words=False, break_on_hyphens=False))
            lines.append(f'{node_id} [label={_quote(wrapped)}, fillcolor="{fill}", color="{border}"];')
    def draw_edge(a, b, cross=False):
        evidence = graph[a][b]
        options = []
        if evidence["kind"] == "spouse":
            options += ['color="#875AB5"', "penwidth=1.6"]
        if evidence["status"] != "documented":
            options.append("style=dashed")
        if cross:
            options += ["constraint=false", "weight=0"]
        lines.append(f'{_quote(a)} -> {_quote(b)} [{", ".join(options)}];')
    for a, b in spanning.edges:
        draw_edge(a, b)
    # A marriage or other collateral link can close a cycle. Draw it, but do not
    # let it reverse the hierarchy or duplicate either person.
    for a, b in graph.edges:
        if not spanning.has_edge(a,b) and not spanning.has_edge(b,a):
            if (depth[b],b) < (depth[a],a):
                a,b=b,a
            draw_edge(a,b,cross=True)
    # Large sibling groups read more easily in short columns than in a single
    # very wide row. These invisible constraints are layout only.
    for parent in spanning:
        leaves = [n for n in spanning.successors(parent) if graph.degree(n) == 1]
        if len(leaves) < 5:
            continue
        stacks = (len(leaves) + 2) // 3
        for i in range(stacks):
            col = leaves[i::stacks]
            group = _quote(f"{parent}-{i}")
            for node in col:
                lines.append(f'{_quote(node)} [group={group}];')
            for a,b in zip(col,col[1:]):
                lines.append(f'{_quote(a)} -> {_quote(b)} [style=invis, weight=45];')
    lines.append("}")
    dot = "\n".join(lines) + "\n"

    bounds = {}
    for line in _graphviz(dot, "plain").decode().splitlines():
        if line.startswith("node "):
            _, key, x, y, w, h, *_ = shlex.split(line)
            bounds[key] = tuple(map(float, (x,y,w,h)))
    assert set(bounds) == set(graph)
    assert bounds[LEFT][0] < bounds[ROOT][0] < bounds[RIGHT][0], bounds
    assert all(bounds[ROOT][1] > v[1] for k,v in bounds.items() if k != ROOT)
    for (a,(x,y,w,h)), (b,(u,v,s,t)) in combinations(bounds.items(),2):
        assert (abs(x-u) >= (w+s)/2 - 1e-3 or abs(y-v) >= (h+t)/2 - 1e-3), (a,b)
    for kind in ("png", "svg"):
        target = destination / f"kinship-network.{kind}"
        output = _graphviz(dot, kind)
        if kind == "svg":
            output = ("\n".join(line.rstrip() for line in output.decode().splitlines()) + "\n").encode()
        target.write_bytes(output)
    print(f"{len(bounds)} positioned nodes, no overlapping node/label boxes")
