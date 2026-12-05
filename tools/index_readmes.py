"""Regenerate directory listings and source links from the structured tree."""
import json, os, subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data=json.loads((root/'family.json').read_text())
marker='\n<!-- Generated navigation follows -->'
def append(path, tail, initial=None):
    old=path.read_text().split(marker,1)[0].rstrip() if path.exists() else initial
    path.write_text(old+'\n'+marker+'\n\n'+tail.rstrip()+'\n')
def rel(src,dst): return os.path.relpath(root/dst,(root/src).parent)
def link(src,dst,label): return f'[{label}]({rel(src,dst)})'
root_docs=['# Family history archive','', 'Two browsable branch trees join through Emma Doyle in the kinship graph. The maternal branch includes the Misso–Paolini and Fackler–Allis lines; the paternal branch follows the Doyle household. Older linked people may be supported by published transcriptions rather than an original image. “Earliest” means the earliest generation the evidence can connect, not the date the modern digital scan was published. No unlinked older person is inserted to fill a gap.','',
'## Family tree','',
'[![Family tree: Emma Doyle at the top, with maternal and paternal branches](studies/kinship-network/kinship-network.png)](studies/kinship-network/kinship-network.svg)','',
'Select the image for the zoomable SVG. Each row is one generation.','',
'## Lifetimes by calendar year','',
'[![Family lifetimes: vertical boxes on a calendar-year axis](studies/lifetimes/family-lifetimes.png)](studies/lifetimes/family-lifetimes.svg)','',
'Scroll downward to go back in time. A dashed box is only the portion supported by available records. See the [timeline notes and sources](studies/lifetimes/README.md).','',
'## Start here','']
for b in data['branches']:
    folder=f"trees/{b['id']}/README.md"
    root_docs += [f"- {link('README.md',folder,b['title'])} · {link('README.md',f'plots/{b["id"]}.png','chart PNG')} · {link('README.md',f'plots/{b["id"]}.svg','chart SVG')}"]
    content=[f"# {b['title']}",'','## Earliest documented or family-confirmed people','']
    for n in b['people']:
        if not n.get('parent'):
            content += [f"- {link(folder,n['folder']+'/README.md',n['label'])}: {n['detail']}."]
    content+=['','## Records and research','',f"- {link(folder,'sources/README.md','Source register')}: originals, citations and image rights.",f"- {link(folder,'leads/README.md','Open leads')}: competing identities and next evidence.",f"- {link(folder,f'plots/{b["id"]}.png','Matplotlib overview')}: generations and evidence status."]
    (root/folder).write_text('\n'.join(content)+'\n')
    for n in b['people']:
        src=n['folder']+'/README.md'
        children=[c for c in b['people'] if c.get('parent')==n['id']]
        parents=[c for c in b['people'] if c['id']==n.get('parent')]
        nav=['## Records and navigation','']
        for par in parents:
            nav += [f"- Parent level: {link(src,par['folder']+'/README.md',par['label'])}."]
        for child in children:
            nav += [f"- Child level: {link(src,child['folder']+'/README.md',child['label'])} ({child['detail']})."]
        nav += [f"- {link(src,folder,'Branch index')}: chart and earliest supported generation.",f"- {link(src,'sources/README.md','Source and photo register')}: citations, files and image notes.",f"- {link(src,'sources/historical-addresses.csv','Historical addresses')}: date and record locator.",f"- {link(src,'leads/README.md','Unverified leads')}: findings not promoted to this tree."]
        for record in n.get('records',[]):
            nav += [f"- {link(src,record['path'],record['description'])}."]
        append(root/src,'\n'.join(nav))
outline=subprocess.check_output(['tree','-d','--noreport','trees'],cwd=root,text=True).strip()
root_docs += ['', '[Country birthplace study](studies/country-density/README.md) · [NetworkX kinship graph](studies/kinship-network/README.md) · [Press and land records](studies/press-and-land/README.md)']
root_docs += ['', '[Source register](sources/README.md) · [Portraits](sources/photos.md) · [Historical addresses](sources/historical-addresses.csv) · [Evidence and open leads](leads/README.md) · [Structured family records](family.json) · [Machine-readable life timelines](timelines.json)','',
'## Directory structure','',
'From the repository root, run `tree -d --noreport trees`:','','```text',outline,'```','','## Regenerate','',
'```sh','python -m pip install -r requirements.txt','python tools/render.py','python tools/render_studies.py','python tools/render_lifetimes.py','python tools/index_readmes.py','python tools/timelines.py','python tools/validate.py','```','',
'To add a person, create the child folder and README, add a stable ID and cited relationship to family.json, append sourced events to timelines.json, and add only supported birthplace evidence to the study CSV, and regenerate and validate. Keep unverified parent hypotheses in leads and optionally add dashed edges in studies/network-overrides.json.','','Historical addresses are tied to their contemporary records; no present-day address or detailed profile for a living person is stored in the tree. Newspaper and memorial images are linked when redistribution rights are unclear. Census scans are the original pages, not redrawn proxies.','']
(root/'README.md').write_text('\n'.join(root_docs))
