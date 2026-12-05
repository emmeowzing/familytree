"""Check local links, branch parent structure, census images, and graph integrity."""

from __future__ import annotations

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

from kinship.paths import data_root, repository_root
from kinship.topology import load_topology


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run validate in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Checking source structure, links and generated graph")

    root = repository_root(root)
    archive = data_root(root)
    load_topology(archive)
    doc = json.loads((archive / "family.json").read_text())
    people = []
    for b in doc["branches"]:
        rooted = {n["id"]: n for n in b["people"]}
        people.extend(rooted)
        for n in rooted.values():
            f = archive / n["folder"]
            assert (f / "README.md").is_file(), f
            # A declared research grouping does not promote uncertain parentage.
            # Both forms still require the exact registered parent directory.
            if n.get("directory_parent"):
                assert not n.get("parent") and n["status"] == "unresolved", n["id"]
            directory_parent = n.get("parent") or n.get("directory_parent")
            if directory_parent:
                assert f.parent == archive / rooted[directory_parent]["folder"], f
            else:
                assert f.parent == archive / "trees" / b["id"], f
    assert len(people) == len(set(people))
    for f in root.rglob("*.md"):
        if any(part.startswith(".") for part in f.relative_to(root).parts):
            continue
        for link in re.findall(r"\]\(([^)]+)\)", f.read_text()):
            u = urlsplit(link)
            if not u.scheme and u.path:
                assert (f.parent / unquote(u.path)).is_file(), (f, link)
    for f in archive.joinpath("sources").glob("*.jpg"):
        with Image.open(f) as im:
            im.verify()
    # Verify retained archival bytes against the reviewed custody manifest.
    checksummed = set()
    for line in archive.joinpath("sources/checksums.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = (archive / "sources" / name).resolve()
        assert path.is_relative_to((archive / "sources").resolve()), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
        checksummed.add(name)
    assert checksummed == {path.name for path in (archive / "sources").iterdir() if path.suffix in {".jpg", ".png", ".pdf"}}
    with archive.joinpath("studies/country-density/birthplaces.csv").open() as f:
        ids = [r["id"] for r in csv.DictReader(f)]
    assert len(ids) == len(set(ids))
    G = nx.read_graphml(root / "studies/kinship-network/kinship-network.graphml", force_multigraph=True)
    assert all(id in G for id in people)
    # Siblings and cousins may also touch the subject. Preserve the exact
    # parentage contract without treating every kinship edge as a parent.
    subject_parents = {person for _, person, edge in G.edges("tree-proband", data=True) if edge["kind"] == "parent-child"}
    assert subject_parents == {"maternal-link", "doyle-start"}
    overrides = json.loads((archive / "studies/network-overrides.json").read_text())
    assert all(node["id"] in G for node in overrides.get("relationship_nodes", []))
    for edge in overrides.get("extra_edges", []):
        assert any(
            generated["kind"] == edge["kind"]
            and generated["status"] == edge["status"]
            and generated.get("sources", "") == ",".join(edge.get("sources", []))
            and generated.get("label", "") == edge.get("label", "")
            for generated in G[edge["a"]][edge["b"]].values()
        )
    assert nx.has_path(G, "misso-paolini", "doyle-parents")
    assert all(
        e.get("status") in {"documented", "transcription-supported", "family-reported", "unresolved"} for *_, e in G.edges(data=True)
    )
    outline = subprocess.check_output(["tree", "-d", "--noreport", "trees"], text=True, cwd=archive).strip()
    assert outline in root.joinpath("docs/tree-index.md").read_text()
    print(
        f"{len(people)} tree entries; {G.number_of_nodes()} graph nodes; {len(ids)} unique sourced birthplaces; local links and census files valid."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
