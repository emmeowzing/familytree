"""Build a companion chronological chart without inferring unknown endpoints."""
import json
from pathlib import Path
import re

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "family-lifetimes"
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
import networkx as nx
from plot_labels import check_header_room, check_labels

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "studies" / "lifetimes"
G = nx.read_graphml(ROOT / "studies" / "kinship-network" / "kinship-network.graphml")
data = json.loads((OUT / "lifespans.json").read_text())
sources = set(re.findall(r"^\| (S\d+) \|", (ROOT/"sources"/"README.md").read_text(), re.M))
people = {k:v for k,v in G.nodes(data=True) if v["label"]}
assert set(people) == set(data), (set(people) - set(data), set(data) - set(people))

branches = {
    "maternal-misso-paolini": ("Maternal", "#227D6A", "#BAE8D9"),
    "paternal-doyle": ("Paternal", "#4668A2", "#CEDAF1"),
    "both": ("Subject", "#665987", "#E1D5EE"),
}
def bounds(row):
    b,d = row.get("birth_year"), row.get("death_year")
    obs = sorted(row.get("observed_years", []))
    values = obs + [i for i in (b,d) if i is not None]
    assert all(isinstance(i, int) and 1400 <= i <= 2100 for i in values), row
    if b is not None and d is not None:
        assert b < d, row
    assert all(b is None or b <= i for i in obs), row
    assert all(d is None or i <= d for i in obs), row
    assert set(row["sources"]).issubset(sources), row
    assert not values or row["sources"], row
    if not values:
        return None
    return min(values),max(values)

spans = {k:bounds(v) for k,v in data.items()}
def kind(k):
    a=data[k]
    if a.get("birth_year") is None or a.get("death_year") is None:
        return "partial"
    return "estimated" if (a.get("estimated_birth") or a.get("estimated_death")) else "complete"
def order(k):
    if not spans[k]:
        return (True,0,people[k]["label"])
    return (False,spans[k][0],people[k]["label"])

columns=[]
positions={}
for branch in branches:
    ids=sorted((k for k,n in people.items() if n["branch"]==branch),key=order)
    if not ids:
        continue
    left=len(columns)
    columns.extend(ids)
    positions[branch]=(left,len(columns)-1)
    columns.append(None)
columns.pop()
first=min(a[0] for a in spans.values() if a)
last=max(a[1] for a in spans.values() if a)
lo=(first//10)*10
hi=((last//10)+1)*10

fig=plt.figure(figsize=(max(13,len(columns)*0.32+2),15),facecolor="#F7F9FC")
gs=fig.add_gridspec(2,1,height_ratios=[2.45,10.4],left=.068,right=.987,bottom=.095,top=.89,hspace=.024)
names=fig.add_subplot(gs[0])
ax=fig.add_subplot(gs[1],sharex=names)
for axis in (names,ax):
    axis.set_facecolor("#F7F9FC")
    axis.set_xlim(-.55,len(columns)-.45)
    for s in axis.spines.values():
        s.set_visible(False)
names.set(ylim=(0,1.0))
names.axis("off")
ax.set(ylim=(lo,hi),xticks=[])
ax.set_axisbelow(True)
ax.grid(axis="y",color="#DCE5EF",linewidth=.8)
ax.set_yticks(sorted(set([lo,hi]+list(range(((lo+19)//20)*20,hi,20)))))
ax.tick_params(axis="y",length=0,pad=6,labelcolor="#41546A")
ax.set_ylabel("Calendar year",color="#41546A",fontsize=10,labelpad=12)
rule_y = .855
name_labels = []
for branch,(a,b) in positions.items():
    title, edge, _=branches[branch]
    names.text((a+b)/2,.97,title,ha="center",va="top",weight="bold",fontsize=9,color=edge)
    names.hlines(rule_y,a-.39,b+.39,color=edge,linewidth=1.1,alpha=.55)
for x,k in enumerate(columns):
    if k is None:
        continue
    label=people[k]["label"]
    if spans[k] is None:
        label+=" *"
    _,edge,fill=branches[people[k]["branch"]]
    name_labels.append(names.text(x,.025,label,va="bottom",ha="center",rotation=90,fontsize=7.2,
                                  color=edge if spans[k] else "#657386"))
    if spans[k] is None:
        continue
    start,end=spans[k]
    row=data[k]
    state=kind(k)
    if end==start:
        ax.scatter([x],[start],marker="o",s=20,facecolors="white",edgecolors=edge,linewidths=1.2,zorder=4)
        continue
    linestyle={"complete":"solid","estimated":"solid","partial":"dashed"}[state]
    ax.add_patch(Rectangle((x-.30,start),.60,end-start,
                           linewidth=1.1,linestyle=linestyle,
                           facecolor=fill if state!="partial" else "#F7F9FC",
                           edgecolor=edge,hatch="///" if state=="estimated" else None,zorder=3))
    if state=="partial":
        for y,confirmed in ((start,"birth_year" in row and not row.get("estimated_birth")),(end,"death_year" in row and not row.get("estimated_death"))):
            ax.hlines(y,x-.30,x+.30,color=edge,linewidth=1.1,
                      linestyle="solid" if confirmed else "dotted",zorder=4)

fig.text(.068,.967,"Family lifetimes",fontsize=26,weight="bold",color="#183049",va="top")
fig.text(.068,.928,"Recent years are at the top. Scroll down to go back in time.",
         fontsize=12,color="#41546A",va="top")
fig.legend(handles=[
 Patch(facecolor="#BAE8D9",edgecolor="#227D6A",label="Birth and death years documented"),
 Patch(facecolor="#BAE8D9",edgecolor="#227D6A",hatch="///",label="At least one endpoint estimated"),
 Patch(facecolor="#F7F9FC",edgecolor="#227D6A",linestyle="dashed",label="Known portion only; an endpoint is missing"),
 Line2D([0],[0],color="#227D6A",marker="o",markerfacecolor="white",linestyle="none",label="Single dated record"),
 Line2D([0],[0],color="none",label="* No dates plotted"),
 ],loc="lower left",bbox_to_anchor=(.066,.033),frameon=False,ncol=3,fontsize=9)
renderer = check_labels(fig)
check_header_room(names, name_labels, rule_y, renderer)
for ext in ("png","svg"):
    p=OUT/f"family-lifetimes.{ext}"
    fig.savefig(p,dpi=170,metadata={"Date":None} if ext=="svg" else {})
    if ext=="svg":
        p.write_text("\n".join(i.rstrip() for i in p.read_text().splitlines())+"\n")
plt.close(fig)
print(f"{len(people)} people; {sum(v is not None for v in spans.values())} dated lanes")
