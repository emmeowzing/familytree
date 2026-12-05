"""Check local links, branch parent structure, census images, and graph integrity."""

import csv
import hashlib
import json
import logging
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

import networkx as nx
from PIL import Image

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logging.info("Checking source structure, links and generated graph")

root = Path(__file__).resolve().parents[1]
doc = json.loads((root / "family.json").read_text())
people = []
for b in doc["branches"]:
    rooted = {n["id"]: n for n in b["people"]}
    people.extend(rooted)
    for n in rooted.values():
        f = root / n["folder"]
        assert (f / "README.md").is_file(), f
        # A declared research grouping does not promote uncertain parentage.
        # Both forms still require the exact registered parent directory.
        if n.get("directory_parent"):
            assert not n.get("parent") and n["status"] == "unresolved", n["id"]
        directory_parent = n.get("parent") or n.get("directory_parent")
        if directory_parent:
            assert f.parent == root / rooted[directory_parent]["folder"], f
        else:
            assert f.parent == root / "trees" / b["id"], f
assert len(people) == len(set(people))
for f in root.rglob("*.md"):
    if any(part.startswith(".") for part in f.relative_to(root).parts):
        continue
    for link in re.findall(r"\]\(([^)]+)\)", f.read_text()):
        u = urlsplit(link)
        if not u.scheme and u.path:
            assert (f.parent / unquote(u.path)).is_file(), (f, link)
for f in root.joinpath("sources").glob("*.jpg"):
    with Image.open(f) as im:
        im.verify()
# Verify retained archival bytes against the reviewed custody manifest.
checksummed = set()
for line in root.joinpath("sources/checksums.sha256").read_text().splitlines():
    digest, name = line.split("  ", 1)
    path = (root / "sources" / name).resolve()
    assert path.is_relative_to((root / "sources").resolve()), name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
    checksummed.add(name)
assert checksummed == {path.name for path in (root / "sources").iterdir() if path.suffix in {".jpg", ".png", ".pdf"}}
with root.joinpath("studies/country-density/birthplaces.csv").open() as f:
    ids = [r["id"] for r in csv.DictReader(f)]
assert len(ids) == len(set(ids))
G = nx.read_graphml(root / "studies/kinship-network/kinship-network.graphml")
assert all(id in G for id in people)
assert set(G["tree-proband"]) == {"maternal-link", "doyle-start"}
assert all(G["tree-proband"][p]["kind"] == "parent-child" for p in G["tree-proband"])
assert nx.has_path(G, "misso-paolini", "doyle-parents")
assert all(e.get("status") in {"documented", "transcription-supported", "family-reported", "unresolved"} for *_, e in G.edges(data=True))
outline = subprocess.check_output(["tree", "-d", "--noreport", "trees"], text=True, cwd=root).strip()
assert outline in root.joinpath("docs/tree-index.md").read_text()
print(
    f"{len(people)} tree entries; {G.number_of_nodes()} graph nodes; {len(ids)} unique sourced birthplaces; local links and census files valid."
)
