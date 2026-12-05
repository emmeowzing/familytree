"""Render the evidence graph as a top-down tree without changing relationships."""
from collections import defaultdict, deque
from itertools import combinations
import json
import shlex
import subprocess
import textwrap


ROOT = "tree-proband"
LEFT = "maternal-link"
RIGHT = "doyle-start"


def _quote(value):
    return json.dumps(value, ensure_ascii=False)


def _graphviz(source, kind):
    return subprocess.check_output(
        ["dot", f"-T{kind}"], input=source.encode("utf-8")
    )


def _generations(graph, generation_links):
    adjacent = defaultdict(list)
    for younger, older, offset in generation_links:
        adjacent[younger].append((older, offset))
        adjacent[older].append((younger, -offset))
    levels = {ROOT: 0}
    pending = deque([ROOT])
    while pending:
        node = pending.popleft()
        for other, change in adjacent[node]:
            level = levels[node] + change
            if other in levels:
                if levels[other] != level:
                    raise ValueError(f"Conflicting generation evidence: {node} and {other}")
            else:
                levels[other] = level
                pending.append(other)
    if set(levels) != set(graph) or min(levels.values()) != 0:
        raise ValueError("Each plotted node must have a generation relative to the subject")
    return levels


def render_kinship_tree(graph, destination, generation_links):
    # The vertical coordinate follows parentage, not graph-distance. A couple
    # and its household dot share a generation; only parentage advances it.
    depth = _generations(graph, generation_links)
    order = {ROOT: 0, LEFT: 1, RIGHT: 2}
    def key(node):
        n = graph.nodes[node]
        return (depth[node], order.get(node, 3), n["branch"], n["label"], node)
    ordered = sorted(graph, key=key)
    lines = [
        'digraph Kinship {',
        'graph [rankdir=TB, ordering=out, nodesep=0.18, ranksep="3.15 equally", pad=0.30,',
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
    for node in ordered:
        data = graph.nodes[node]
        node_id = _quote(node)
        if data["status"] == "junction":
            lines.append(f'{node_id} [shape=point, width=0.11, height=0.11, color="#4F6E8C", fillcolor="#4F6E8C", label=""];')
        elif node == ROOT:
            lines.append(f'{node_id} [label={_quote(data["label"])}, fontsize=18, fillcolor="#1C415D", color="#1C415D", fontcolor=white, width=1.40];')
        else:
            fill, border = colors[data["status"]]
            branch_hint = {LEFT: "Maternal branch", RIGHT: "Paternal branch"}.get(node)
            wrapped = "\n".join(textwrap.wrap(data["label"], width=17, break_long_words=False, break_on_hyphens=False))
            if branch_hint:
                wrapped += "\n" + branch_hint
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
    relations = [tuple(sorted((a,b), key=key)) for a,b in graph.edges]
    for a,b in sorted(relations, key=lambda edge: (key(edge[0]), key(edge[1]))):
        draw_edge(a,b,cross=(depth[a]==depth[b]))
    # A hidden divider keeps maternal and paternal nodes on their own side
    # even on rows where only one branch has surviving evidence.
    levels = defaultdict(list)
    for node in ordered:
        levels[depth[node]].append(node)
    ancestors_of = defaultdict(list)
    for younger, older, offset in generation_links:
        if offset:
            ancestors_of[younger].append(older)
    dividers = {0: ROOT}
    for level, nodes in levels.items():
        if not level:
            continue
        divider = dividers[level] = f"layout-divider-{level}"
        left = [n for n in nodes if graph.nodes[n]["branch"] == "maternal-misso-paolini"]
        right = [n for n in nodes if graph.nodes[n]["branch"] == "paternal-doyle"]
        assert len(left) + len(right) == len(nodes), nodes
        def household_key(node):
            if graph.nodes[node]["status"] == "junction":
                return (node, "", node)
            incident = [
                k for k, evidence in graph[node].items()
                if graph.nodes[k]["status"] == "junction" and evidence["kind"] == "household"
            ]
            family = ancestors_of[node] or incident
            return (min(family, default=node), graph.nodes[node]["label"], node)
        row = sorted(left, key=household_key) + [divider] + sorted(right, key=household_key)
        lines.append(f'{_quote(divider)} [shape=point, width=0.02, label="", style=invis, group="divider"];')
        lines.append("{ rank=same; " + "; ".join(map(_quote, row)) + "; }")
        for a,b in zip(row,row[1:]):
            lines.append(f'{_quote(a)} -> {_quote(b)} [style=invis, weight=150];')
        lines.append(f'{_quote(dividers[level-1])} -> {_quote(divider)} [style=invis, weight=200];')
    lines.append("}")
    dot = "\n".join(lines) + "\n"

    bounds = {}
    for line in _graphviz(dot, "plain").decode().splitlines():
        if line.startswith("node "):
            _, key, x, y, w, h, *_ = shlex.split(line)
            bounds[key] = tuple(map(float, (x,y,w,h)))
    assert set(bounds) == set(graph) | (set(dividers.values()) - {ROOT})
    for node in graph:
        if node == ROOT:
            continue
        x = bounds[node][0]
        pivot_x = bounds[dividers[depth[node]]][0]
        is_maternal = graph.nodes[node]["branch"] == "maternal-misso-paolini"
        assert (x < pivot_x if is_maternal else x > pivot_x), node
    bounds = {key: box for key, box in bounds.items() if key in graph}
    assert bounds[LEFT][0] < bounds[ROOT][0] < bounds[RIGHT][0], bounds
    row_y = []
    for nodes in levels.values():
        ys = [bounds[n][1] for n in nodes]
        assert max(ys) - min(ys) < 1e-3, nodes
        row_y.append(ys[0])
    assert all(y > next_y for y,next_y in zip(row_y, row_y[1:]))
    for younger, older, delta in generation_links:
        assert depth[older] - depth[younger] == delta
        if delta:
            assert bounds[younger][1] > bounds[older][1], (younger, older)
    for (a,(x,y,w,h)), (b,(u,v,s,t)) in combinations(bounds.items(),2):
        assert (abs(x-u) >= (w+s)/2 - 1e-3 or abs(y-v) >= (h+t)/2 - 1e-3), (a,b)
    for kind in ("png", "svg"):
        target = destination / f"kinship-network.{kind}"
        output = _graphviz(dot, kind)
        if kind == "svg":
            output = ("\n".join(line.rstrip() for line in output.decode().splitlines()) + "\n").encode()
        target.write_bytes(output)
    print(f"{len(bounds)} positioned nodes, one aligned row per generation, no overlapping labels")
