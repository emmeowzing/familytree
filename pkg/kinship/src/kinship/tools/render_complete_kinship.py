"""Draw aligned generations with adjacent couples and row-gap-only parentage links."""

import textwrap
from collections import defaultdict, deque
from itertools import combinations
from statistics import median

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

from kinship.tools.plot_labels import NODE_FONT_SIZE, check_labels

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "kinship-aligned"
matplotlib.rcParams["svg.fonttype"] = "none"

ROOT = "tree-proband"
MATERNAL, PATERNAL = "maternal-misso-paolini", "paternal-doyle"
BOX_W, BOX_H, CELL = 1.40, 0.62, 1.58
PAIR_CELL = 1.83
ROW_GAP = 1.55


def _generations(graph, links):
    adjacent = defaultdict(list)
    for younger, older, offset in links:
        adjacent[younger].append((older, offset))
        adjacent[older].append((younger, -offset))
    result = {ROOT: 0}
    todo = deque([ROOT])
    while todo:
        u = todo.popleft()
        for v, offset in adjacent[u]:
            depth = result[u] + offset
            if v in result:
                if result[v] != depth:
                    raise ValueError(f"Conflicting generation evidence: {u} and {v}")
                continue
            result[v] = depth
            todo.append(v)
    if set(result) != set(graph) or min(result.values()) != 0:
        raise ValueError("Each plotted node must have a generation relative to the subject")
    return result


def render_complete_kinship(graph, destination, generation_links, household_lineage):
    depth = _generations(graph, generation_links)
    members = {}
    pairs = {}
    partners = defaultdict(set)
    people = {k for k, n in graph.nodes(data=True) if n["status"] != "junction"}
    for n in sorted(set(graph) - people):
        pair = tuple(k for k, e in graph[n].items() if e["kind"] == "household")
        assert len(pair) == 2 and all(k in people for k in pair), n
        members[n] = pair
        pairs[frozenset(pair)] = graph[n][pair[0]]["status"]
    for a, b, e in graph.edges(data=True):
        if e["kind"] == "spouse":
            pairs[frozenset((a, b))] = e["status"]
    for a, b in pairs:
        partners[a].add(b)
        partners[b].add(a)
    for node, person in household_lineage.items():
        assert person in members[node], (node, person)
    # When a household folder has an ancestral edge, it follows one person's
    # lineage, not both spouses'. Keep the archived graph unchanged.
    parentage = defaultdict(dict)
    child_cohort = defaultdict(set)
    for younger, older, offset in generation_links:
        if not offset:
            continue
        child = household_lineage.get(younger, younger)
        assert child in people, (younger, older)
        evidence = graph[younger][older]
        parentage[child][older] = evidence["status"]
        child_cohort[older].add(child)
    # A child with sourced links to both members of a plotted couple can
    # connect once to the center of their horizontal union line.
    for child, parents in parentage.items():
        for pair in pairs:
            if pair <= parents.keys():
                a, b = sorted(pair)
                token = "view-couple:" + a + "|" + b
                members.setdefault(token, (a, b))
                status = "documented" if all(parents[k] == "documented" for k in pair) else "family-reported"
                del parents[a], parents[b]
                parents[token] = status

    xpos = {ROOT: 0.0}
    by_row = defaultdict(list)
    layout_groups = {}
    for k in people:
        by_row[depth[k]].append(k)

    def name(n):
        return graph.nodes[n]["label"], n

    for level in range(1, max(depth.values()) + 1):
        for branch in (MATERNAL, PATERNAL):
            todo = {n for n in by_row[level] if graph.nodes[n]["branch"] == branch}
            # Build partner paths first so their boxes cannot be split by a sibling.
            units = []
            while any(partners[n] for n in todo):
                start = min((n for n in todo if partners[n]), key=name)
                stack, component = [start], set()
                while stack:
                    n = stack.pop()
                    if n not in component:
                        component.add(n)
                        stack.extend(partners[n])
                assert component <= todo, component
                ends = [n for n in component if len(partners[n]) == 1]
                if len(ends) != 2 or any(len(partners[n]) > 2 for n in component):
                    raise ValueError(f"Partner network needs a dedicated multi-union layout: {component}")
                # Keep Roger on the Misso side and Phyllis on the Fackler side.
                pivot = "roger" if "roger" in ends else min(ends, key=name)
                path = [pivot]
                while next_nodes := partners[path[-1]] - set(path):
                    path.append(next(iter(next_nodes)))
                assert set(path) == component
                todo -= component
                units.append(path)
            claimed = set()

            def sibling_group(n):
                return set().union(*(members_of_family for members_of_family in child_cohort.values() if n in members_of_family))

            groups = []
            for unit in sorted(units, key=lambda a: tuple(map(name, a))):
                first, last = unit[0], unit[-1]
                left_siblings = sorted((sibling_group(first) & todo) - claimed, key=name)
                claimed.update(left_siblings)
                r = sorted((sibling_group(last) & todo) - claimed, key=name)
                claimed.update(r)
                groups.append(left_siblings + unit + r)
            unplaced = todo - claimed
            while unplaced:
                start = min(unplaced, key=name)
                cohort = (sibling_group(start) & unplaced) or {start}
                groups.append(sorted(cohort, key=name))
                unplaced -= cohort

            def key(group):
                indexed = []
                for child, older in parentage.items():
                    if child not in xpos:
                        continue
                    if any(set(members.get(p, (p,))) & set(group) for p in older):
                        indexed.append(xpos[child])
                return (median(indexed) if indexed else (0.0 if branch == MATERNAL else 1e5), tuple(map(name, group)))

            groups.sort(key=key)
            layout_groups[level, branch] = groups
            packed = []
            offset = 0.0
            for group in groups:
                for i, n in enumerate(group):
                    packed.append((n, offset))
                    following = group[i + 1] if i + 1 < len(group) else None
                    offset += PAIR_CELL if following in partners[n] else CELL
                offset += 0.27
            if packed:
                origin = -1.04 - packed[-1][1] if branch == MATERNAL else 1.04
                xpos.update({n: x + origin for n, x in packed})
    assert set(xpos) == people

    def coordinate(node):
        return xpos[node] if node in xpos else sum(xpos[n] for n in members[node]) / 2

    def recenter(level, branch):
        groups = layout_groups.get((level, branch), [])
        if not groups:
            return
        # Translate whole sibling/partner groups toward the midpoints of
        # their younger branches, preserving their internal order and limits.
        offsets = []
        blocks = []
        prefix = 0.0
        for i, group in enumerate(groups):
            start = xpos[group[0]]
            width = xpos[group[-1]] - start
            chosen = []
            for target in sorted({key for refs in parentage.values() for key in refs}):
                represented = set(members.get(target, (target,)))
                if not represented <= set(group):
                    continue
                child_xs = [xpos[child] for child, older in parentage.items() if target in older]
                midpoint = (min(child_xs) + max(child_xs)) / 2
                chosen.append(midpoint - (coordinate(target) - start))
            preferred = sum(chosen) / len(chosen) if chosen else start
            weight = len(chosen) or 0.20
            offsets.append((prefix, width))
            blocks.append([i, i, weight, (preferred - prefix) * weight])
            while len(blocks) > 1 and blocks[-2][3] / blocks[-2][2] > blocks[-1][3] / blocks[-1][2]:
                b = blocks.pop()
                a = blocks.pop()
                blocks.append([a[0], b[1], a[2] + b[2], a[3] + b[3]])
            prefix += width + CELL + 0.27
        for first, last, w, total in blocks:
            value = total / w
            if branch == MATERNAL:
                value = min(value, -1.04 - sum(offsets[-1]))
            else:
                value = max(value, 1.04)
            for i in range(first, last + 1):
                group = groups[i]
                dx = value + offsets[i][0] - xpos[group[0]]
                for n in group:
                    xpos[n] += dx

    for level in range(3, max(depth.values()) + 1):
        for branch in (MATERNAL, PATERNAL):
            recenter(level, branch)

    # Place the immediate new generations directly above their older
    # links instead of aligning everyone on the canvas center.
    for person in ("maternal-link", "doyle-start", ROOT):
        targets = [coordinate(k) for k in parentage[person]]
        assert targets, person
        xpos[person] = (min(targets) + max(targets)) / 2

    for a, b in pairs:
        assert depth[a] == depth[b] and abs(abs(xpos[a] - xpos[b]) - PAIR_CELL) < 1e-6, (a, b)

    def x(node):
        return xpos[node] if node in xpos else sum(xpos[n] for n in members[node]) / 2

    def y(node):
        lev = depth[node] if node in depth else depth[members[node][0]]
        return -ROW_GAP * lev

    xlo, xhi = min(xpos.values()) - 1.1, max(xpos.values()) + 1.1
    ylo, yhi = -ROW_GAP * max(depth.values()) - 0.75, 0.95
    fig, ax = plt.subplots(figsize=(max(12, (xhi - xlo) * 0.61), 2 + 1.5 * max(depth.values())), dpi=150)
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    ax.set(xlim=(xlo, xhi), ylim=(ylo, yhi))
    ax.axis("off")
    fig.text(0.02, 0.98, "Ancestral household layout", fontsize=22, weight="bold", color="#183049", va="top")
    fig.text(
        0.02,
        0.95,
        "How do the documented and provisional relationships connect across generations?",
        fontsize=12,
        color="#41546A",
        va="top",
    )
    fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.052)
    shades = {
        "documented": ("#E8F4EF", "#6DAD98"),
        "transcription-supported": ("#E5EEF8", "#6B8CB0"),
        "family-reported": ("#FFF3DB", "#C79A4D"),
        "unresolved": ("#EDF1F6", "#98AAC0"),
    }
    # All ancestry lines are routed through blank bands between adjacent rows.
    # Siblings sharing a parent household use one bus, rather than a fan of
    # long diagonal edges. Multiple buses in one row get different heights.
    buses = defaultdict(dict)
    target_users = defaultdict(set)
    for child, targets in parentage.items():
        for target in targets:
            target_users[target].add(child)
    for child, targets in parentage.items():
        # For one person with two distinct older boxes, use a single
        # symmetric branch without implying a marriage between those boxes.
        if len(targets) > 1 and all(t in xpos and target_users[t] == {child} for t in targets):
            upper = y(child)
            bus = upper - ROW_GAP / 2
            span = [x(child)] + [x(t) for t in targets]
            st = "-" if all(status == "documented" for status in targets.values()) else "--"
            ax.plot([x(child)] * 2, [upper - BOX_H / 2, bus], c="#8095AA", lw=0.86, ls=st, zorder=1)
            ax.plot([min(span), max(span)], [bus, bus], c="#8095AA", lw=0.86, ls=st, zorder=1)
            for t, status in targets.items():
                ax.plot([x(t)] * 2, [bus, y(t) + BOX_H / 2], c="#8095AA", lw=0.86, ls="-" if status == "documented" else "--", zorder=1)
            continue
        for target, status in targets.items():
            assert abs((y(child) - y(target)) - ROW_GAP) < 1e-6, (child, target)
            buses[(y(child), graph.nodes[child]["branch"])].setdefault(target, []).append((child, status))
    for (upper, _), groups in buses.items():
        ordered = sorted(groups.items(), key=lambda g: (x(g[0]), g[0]))
        for i, (target, children) in enumerate(ordered):
            offset = ROW_GAP * (0.30 + 0.40 * (i + 1) / (len(ordered) + 1))
            bus_y = upper - offset
            ty = y(target)
            cx = [x(child) for child, _ in children]
            tx = x(target)
            color = "#8095AA"
            solid = any(status == "documented" for _, status in children)
            st = "-" if solid else "--"
            ax.plot([min(cx + [tx]), max(cx + [tx])], [bus_y, bus_y], c=color, lw=0.86, ls=st, zorder=1)
            for child, status in children:
                ax.plot([x(child)] * 2, [upper - BOX_H / 2, bus_y], c=color, lw=0.86, ls="-" if status == "documented" else "--", zorder=1)
            # A household trunk ends at the center of a couple, not above it.
            end = ty + BOX_H / 2 if target in xpos else ty
            ax.plot([tx, tx], [bus_y, end], c=color, lw=0.93, ls=st, zorder=1)
    for pair, status in pairs.items():
        a, b = sorted(pair, key=x)
        ax.plot(
            [x(a) + BOX_W / 2, x(b) - BOX_W / 2], [y(a), y(a)], c="#875AB5", lw=1.8, ls="-" if status == "documented" else "--", zorder=2
        )

    # Lateral research links preserve their own meaning and never create a
    # union or a parent. Use separate lanes above the generation's boxes.
    associations = [
        (a, b, edge) for a, b, edge in graph.edges(data=True) if edge["kind"] in {"sibling", "possible sibling", "recorded brother-in-law"}
    ]
    for lane, (a, b, edge) in enumerate(sorted(associations, key=lambda item: (item[0], item[1]))):
        assert depth[a] == depth[b], (a, b)
        rail = y(a) + BOX_H / 2 + 0.22 + lane * 0.18
        ax.plot(
            [x(a), x(a), x(b), x(b)],
            [y(a) + BOX_H / 2, rail, rail, y(b) + BOX_H / 2],
            color="#906A36",
            linewidth=0.9,
            linestyle="-.",
            zorder=2,
        )
        ax.text(
            (x(a) + x(b)) / 2,
            rail + 0.025,
            edge["kind"],
            color="#775425",
            fontsize=8,
            ha="center",
            va="bottom",
            bbox={"facecolor": "#F7F9FC", "edgecolor": "none", "pad": 1},
            zorder=3,
        )
    # People are the visible nodes. Only a person with multiple sourced
    # unions may need a marker to disambiguate the two horizontal links.
    for a, b in pairs:
        if len(partners[a]) > 1 or len(partners[b]) > 1:
            ax.scatter([(x(a) + x(b)) / 2], [y(a)], s=9, c="#875AB5", zorder=3)
    boxes = []
    for n in sorted(people):
        w, h = BOX_W, BOX_H
        px, py = x(n), y(n)
        label = graph.nodes[n]["label"]
        if depth[n] == 1:
            suffix = "Maternal branch" if graph.nodes[n]["branch"] == MATERNAL else "Paternal branch"
            label += "\n" + suffix
        label = "\n".join(
            "\n".join(textwrap.wrap(part, width=17, break_long_words=False, break_on_hyphens=False)) for part in label.splitlines()
        )
        fill, edge = shades[graph.nodes[n]["status"]] if n != ROOT else ("#1C415D", "#1C415D")
        box = FancyBboxPatch(
            (px - w / 2, py - h / 2),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.10",
            edgecolor=edge,
            facecolor=fill,
            linewidth=0.9,
            zorder=4,
        )
        ax.add_patch(box)
        artist = ax.text(
            px,
            py,
            label,
            ha="center",
            va="center",
            fontsize=NODE_FONT_SIZE,
            color="white" if n == ROOT else "#182C44",
            weight="semibold" if n == ROOT else "normal",
            linespacing=1.02,
            zorder=5,
        )
        boxes.append((box, artist))
    for a, b in combinations(xpos, 2):
        if depth[a] == depth[b]:
            assert abs(x(a) - x(b)) > BOX_W, (a, b)
    fig.legend(
        handles=[
            Line2D([0], [0], color="#875AB5", lw=1.8, label="Partner or couple link"),
            Line2D([0], [0], color="#8095AA", lw=0.9, label="Documented parentage"),
            Line2D([0], [0], color="#8095AA", lw=0.9, ls="--", label="Family-reported or provisional"),
        ],
        ncol=3,
        loc="lower left",
        bbox_to_anchor=(0.02, 0.012),
        frameon=False,
        fontsize=9,
    )
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    # Keep every node at the shared font size. Grow the whole canvas when a
    # longer label needs more room; never make one person's name smaller.
    required_scale = 1.0
    for box, artist in boxes:
        boundary = box.get_window_extent(renderer)
        text_box = artist.get_window_extent(renderer)
        required_scale = max(required_scale, (text_box.width + 12) / boundary.width, (text_box.height + 12) / boundary.height)
    if required_scale > 1:
        fig.set_size_inches(fig.get_size_inches() * required_scale * 1.03)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    for box, artist in boxes:
        boundary = box.get_window_extent(renderer)
        text_box = artist.get_window_extent(renderer)
        assert artist.get_fontsize() == NODE_FONT_SIZE
        assert boundary.contains(text_box.x0, text_box.y0) and boundary.contains(text_box.x1, text_box.y1), artist.get_text()
    check_labels(fig)
    for ext in ("png", "svg"):
        p = destination / f"kinship-complete.{ext}"
        fig.savefig(p, dpi=150, metadata={"Date": None} if ext == "svg" else {})
        if ext == "svg":
            p.write_text("\n".join(line.rstrip() for line in p.read_text().splitlines()) + "\n")
    plt.close(fig)
    print(f"{len(people)} person boxes; {len(pairs)} adjacent partner pairs; {max(depth.values()) + 1} aligned generations")
