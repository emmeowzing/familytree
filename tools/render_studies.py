"""Regenerate country counts and the expandable kinship network."""
from collections import Counter
from pathlib import Path
import csv, json
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"]="family-history"
import matplotlib.pyplot as plt
import networkx as nx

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
ax.legend(frameon=False,loc='lower right')
fig.text(.1,.96,"Recorded family birthplaces",fontsize=19,weight='bold',va='top',color='#172841')
fig.text(.1,.88,"A count of records, not ancestry percentages.",fontsize=10,va='top',color='#526178')
fig.text(.1,.04,"Uncounted clues: Ireland, England and Germany. See the study notes for evidence status.",fontsize=8,color='#526178')
fig.subplots_adjust(left=.20,right=.94,top=.79,bottom=.20)
for ext in ('png','svg'):
    figure_path=country/f'country-density.{ext}'
    fig.savefig(figure_path,dpi=170,metadata={'Date':None} if ext=='svg' else {})
    if ext=="svg":
        figure_path.write_text("\n".join(line.rstrip() for line in figure_path.read_text().splitlines())+"\n")
plt.close(fig)

network=study/'kinship-network'
data=json.loads((base/'family.json').read_text())
G=nx.Graph()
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
    for n in branch['people']:
        if n.get('parent'):
            G.add_edge(n['parent'],n['id'],status=n['status'],kind='parent-child')
for n in couples.get('candidate_nodes',[]):
    G.add_node(n['id'],label=n['label'],status='unresolved',branch=n['branch'],folder='')
for n in couples.get('relationship_nodes',[]):
    assert n['id'] not in G, n
    G.add_node(n['id'], label=n['label'], status=n['status'], branch=n['branch'], folder='')
for e in couples.get('extra_edges',[]):
    assert e['a'] in G and e['b'] in G,e
    G.add_edge(e['a'],e['b'],status=e['status'],kind=e['kind'])
nx.write_graphml(G,network/'kinship-network.graphml')
fig,ax=plt.subplots(figsize=(16,10))
fig.patch.set_facecolor('#F7F9FC')
ax.set_facecolor('#F7F9FC')
layout={}
join_ids={n['id'] for n in couples.get('relationship_nodes',[])}
branch_graph=G.subgraph(set(G) - join_ids)
components=sorted(nx.connected_components(branch_graph),key=lambda x: (-len(x),min(x)))
for i,component in enumerate(components):
    component_graph=G.subgraph(component)
    coords=nx.spring_layout(component_graph, seed=20261205, iterations=120)
    for key,(x,y) in coords.items():
        layout[key]=(x*.82+(i%2)*2.3,y*.78-(i//2)*2.08)
for join_id in join_ids:
    adjacent=[layout[k] for k in G[join_id]]
    assert adjacent, join_id
    layout[join_id]=tuple(sum(p[i] for p in adjacent)/len(adjacent) for i in (0,1))
for status in ('documented','family-reported','unresolved'):
    subset=[(a,b) for a,b,e in G.edges(data=True) if e['status']==status]
    nx.draw_networkx_edges(G,layout,edgelist=subset,ax=ax,edge_color='#698098',style='solid' if status=='documented' else 'dashed',width=1.4,alpha=.85)
for status,color,size in (('documented','#197B68',95),('family-reported','#AD7921',90),('unresolved','#8795A8',90),('junction','#49617C',40)):
    subset=[i for i,n in G.nodes(data=True) if n['status']==status]
    nx.draw_networkx_nodes(G,layout,nodelist=subset,node_color=color,node_size=size,ax=ax)
for k,(x,y) in layout.items():
    n=G.nodes[k]
    if n['label']:
        hubs = [j for j in G[k] if G.nodes[j]['status']=='junction']
        if hubs:
            hx,hy=layout[hubs[0]]
            dx,dy=x-hx,y-hy
            if abs(dx)<.085:
                offset,align=(0,9 if dy>0 else -13),'center'
            else:
                offset,align=(7 if dx>0 else -7,5 if dy>0 else -6),('left' if dx>0 else 'right')
        else:
            offset,align=(0,8),'center'
        ax.annotate(n['label'],(x,y),xytext=offset,textcoords='offset points',ha=align,fontsize=8.2,color='#172841',bbox=dict(facecolor='#F7F9FC',edgecolor='none',pad=.9,alpha=.92))
ax.margins(.13)
ax.axis('off')
fig.text(.05,.965,"Family connections",size=23,weight='bold',va='top',color='#172841')
fig.text(.05,.916,"Solid: documented  •  Dashed: family-reported or provisional  •  Small blue dot: shared household",size=10,color='#526178',va='top')
fig.subplots_adjust(left=.04,right=.96,top=.89,bottom=.05)
for ext in ('png','svg'):
    figure_path=network/f'kinship-network.{ext}'
    fig.savefig(figure_path,dpi=155,metadata={'Date':None} if ext=='svg' else {})
    if ext=="svg":
        figure_path.write_text("\n".join(line.rstrip() for line in figure_path.read_text().splitlines())+"\n")
plt.close(fig)
