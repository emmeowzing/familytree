"""Render one horizontal evidence tree per branch, without network access."""
import json
from collections import deque
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"]="family-history"
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
palette = {"documented": ("#DBF3EA", "#17674F"), "family-reported": ("#FBF0D8", "#80601D"), "unresolved": ("#E9EEF5", "#5B687F")}
data = json.loads((ROOT / "family.json").read_text())
for branch in data["branches"]:
    nodes = {n["id"]: n for n in branch["people"]}
    assert len(nodes) == len(branch["people"]), "Duplicate identifiers"
    children = {n: [] for n in nodes}
    for key, node in nodes.items():
        if node.get("parent"):
            children[node["parent"]].append(key)
    roots = [k for k, n in nodes.items() if not n.get("parent")]
    q = deque((n, 0) for n in roots)
    levels = {}
    while q:
        n, level = q.popleft()
        assert n not in levels, "Repeated node"
        levels[n] = level
        q.extend((c, level + 1) for c in children[n])
    assert len(levels) == len(nodes), "Unreachable or cyclic node"
    for n in nodes.values():
        if n.get("folder"):
            assert (ROOT / n["folder"] / "README.md").is_file(), n["folder"]
    positions = {}
    row = 0
    def place(key):
        global row
        ys = [place(c) for c in children[key]]
        if ys:
            y = (ys[0] + ys[-1]) / 2
        else:
            y = row
            row += 1
        positions[key] = (levels[key] * 4, y)
        return y
    for root in roots:
        place(root)
    max_x = 4 * max(levels.values(), default=0)
    fig, ax = plt.subplots(figsize=(max(9, max_x + 4), max(4.2, row * .8 + 2)))
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    for k, (x, y) in positions.items():
        p = nodes[k].get("parent")
        if p:
            px, py = positions[p]
            dashed = nodes[k]["status"] != "documented"
            ax.plot([px+1.52, px+2, px+2, x-1.52], [py,py,y,y], color="#70839A", lw=1.4, linestyle="--" if dashed else "-", zorder=0)
    for k,(x,y) in positions.items():
        n = nodes[k]
        bg, edge = palette[n["status"]]
        ax.add_patch(FancyBboxPatch((x-1.48,y-.32),2.96,.64,boxstyle="round,pad=0.04,rounding_size=0.10",facecolor=bg,edgecolor=edge,linewidth=1))
        ax.text(x,y-.08,n["label"],ha="center",va="center",size=9.5,weight="bold",color="#172841")
        ax.text(x,y+.14,n["detail"],ha="center",va="center",size=7.7,color=edge)
    ax.set_xlim(-1.8,max_x+1.8)
    ax.set_ylim(max(1,row-.47),-.55)
    ax.axis("off")
    fig.text(.05,.955,branch["title"],size=19,weight="bold",color="#172841",va="top")
    fig.text(.05,.888,"Documented links are solid. Family-reported or unresolved links are dashed.",size=9,color="#526178",va="top")
    fig.text(.05,.035,"Family-approved names are shown without added present-day details.",size=8,color="#526178")
    fig.subplots_adjust(left=.035,right=.965,top=.83,bottom=.10)
    for ext in ("png","svg"):
        figure_path=ROOT/"plots"/f"{branch['id']}.{ext}"
        fig.savefig(figure_path,dpi=170,metadata={"Date": None} if ext=="svg" else {})
        if ext=="svg":
            figure_path.write_text("\n".join(line.rstrip() for line in figure_path.read_text().splitlines())+"\n")
    plt.close(fig)
