"""Regenerate country counts and the expandable kinship network."""
from collections import Counter
from pathlib import Path
import csv, json
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"]="family-history"
import matplotlib.pyplot as plt
import networkx as nx
from plot_labels import check_labels

base=Path(__file__).resolve().parents[1]
study=base/'studies'
country=study/'country-density'
with (country/'birthplaces.csv').open() as s:
    rows=list(csv.DictReader(s))
assert len(rows)==len({x['id'] for x in rows}), 'Country counts must not duplicate a person'
counts=Counter((row['country'],row['branch']) for row in rows)
countries=list(dict.fromkeys(row['country'] for row in rows))
branches={"maternal":"#197B68","paternal":"#405C8C"}
fig,ax=plt.subplots(figsize=(9,4.4))
fig.patch.set_facecolor('#F7F9FC')
ax.set_facecolor('#F7F9FC')
left=[0]*len(countries)
for branch,color in branches.items():
    vals=[counts[c,branch] for c in countries]
    if any(vals):
        ax.barh(countries,vals,left=left,color=color,label=branch.title(),height=.46)
    left=[a+b for a,b in zip(left,vals)]
for y,x in enumerate(left):
    ax.text(x+.13,y,str(x),va='center',color='#172841',weight='bold')
ax.set_xlim(0,max(left)+2)
ax.invert_yaxis()
ax.set_xlabel("Identified people with a sourced birthplace")
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
ax.grid(axis='x',alpha=.21)
ax.set_axisbelow(True)
fig.legend(frameon=False, loc="upper right", bbox_to_anchor=(.94,.86), ncol=2)
fig.text(.1,.96,"Recorded family birthplaces",fontsize=19,weight='bold',va='top',color='#172841')
fig.text(.1,.88,"A count of records, not ancestry percentages.",fontsize=10,va='top',color='#526178')
fig.text(.1,.04,"Uncounted clues: Ireland, England and Germany. See the study notes for evidence status.",fontsize=8,color='#526178')
fig.subplots_adjust(left=.20,right=.94,top=.79,bottom=.20)
check_labels(fig)
for ext in ('png','svg'):
    figure_path=country/f'country-density.{ext}'
    fig.savefig(figure_path,dpi=170,metadata={'Date':None} if ext=='svg' else {})
    if ext=="svg":
        figure_path.write_text("\n".join(line.rstrip() for line in figure_path.read_text().splitlines())+"\n")
plt.close(fig)

network=study/'kinship-network'
data=json.loads((base/'family.json').read_text())
G=nx.Graph()
generation_links=[]
couples=json.loads((study/'network-overrides.json').read_text())
for branch in data['branches']:
    for n in branch['people']:
        id=n['id']
        G.add_node(id,label=n['label'],status=n['status'],branch=branch['id'],folder=n.get('folder',''))
        if id in couples['couples']:
            G.nodes[id].update(label='',status='junction')
            for child,label in couples['couples'][id]:
                G.add_node(child,label=label,status='documented',branch=branch['id'],folder=n.get('folder',''))
                G.add_edge(child,id,status='documented',kind='household')
                generation_links.append((child,id,0))
    for n in branch['people']:
        if n.get('parent'):
            G.add_edge(n['parent'],n['id'],status=n['status'],kind='parent-child')
            generation_links.append((n['id'],n['parent'],1))
for n in couples.get('candidate_nodes',[]):
    G.add_node(n['id'],label=n['label'],status='unresolved',branch=n['branch'],folder='')
for n in couples.get('relationship_nodes',[]):
    assert n['id'] not in G, n
    G.add_node(n['id'], label=n['label'], status=n['status'], branch=n['branch'], folder='')
for e in couples.get('extra_edges',[]):
    assert e['a'] in G and e['b'] in G,e
    G.add_edge(e['a'],e['b'],status=e['status'],kind=e['kind'])
    if e['kind']=='spouse':
        generation_links.append((e['b'],e['a'],0))
    elif e['kind'] in {'parent-child','reported father','possible parent of Thomas'}:
        generation_links.append((e['b'],e['a'],1))
nx.write_graphml(G,network/'kinship-network.graphml')
from render_kinship_tree import render_kinship_tree
render_kinship_tree(G, network, generation_links, {
    "fackler-allis":"pearl-allis",
    "clement-allis-household":"clement-allis",
    "oliver-allis-household":"oliver-allis",
    "james-allis-household":"james-allis",
    "thomas-allis-household":"thomas-allis",
})
