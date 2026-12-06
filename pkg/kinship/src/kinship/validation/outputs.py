"""Check local links, branch parent structure, census images, and graph integrity."""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

import networkx as nx
from PIL import Image

from kinship.graph.hierarchy import hierarchy_levels
from kinship.graph.topology import load_topology
from kinship.storage.paths import data_root, repository_root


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
    topology = load_topology(archive)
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
    active = {person.id for person in topology.people}
    assert G.is_directed()
    assert set(G) == active | {group.id for group in topology.households}
    expected = Counter(
        (
            claim.relationship.a,
            claim.relationship.b,
            claim.input,
            claim.relationship.kind,
            claim.relationship.status,
            ",".join(claim.relationship.sources),
            claim.relationship.label,
        )
        for claim in topology.relationships
    )
    actual = Counter(
        (left, right, key, edge["kind"], edge["status"], edge.get("sources", ""), edge.get("label", ""))
        for left, right, key, edge in G.edges(keys=True, data=True)
        if edge["layer"] == "claim"
    )
    assert actual == expected, "Source claims changed or lost multiplicity"
    expected_lineage = Counter((link.ancestor, link.child, link.input) for link in topology.lineage)
    actual_lineage = Counter((left, right, key) for left, right, key, edge in G.edges(keys=True, data=True) if edge["layer"] == "lineage")
    assert actual_lineage == expected_lineage
    expected_members = Counter((member, group.id) for group in topology.households for member in group.members)
    actual_members = Counter((left, right) for left, right, edge in G.edges(data=True) if edge["layer"] == "membership")
    assert actual_members == expected_members
    subject_parents = {person for person, _, edge in G.in_edges("tree-proband", data=True) if edge["kind"] == "parent-child"}
    assert subject_parents == {"maternal-link", "doyle-start"}
    receipt = json.loads((root / "studies/kinship-network/coverage.json").read_text())
    assert set(receipt["people"]) == active
    assert set(receipt["statement_accounting"]) == {key for _, _, key in G.edges(keys=True)}
    for detail in receipt["statement_accounting"].values():
        assert set(detail.get("source_path", [])) <= receipt["statement_accounting"].keys()
    assert set(receipt["layout_conflicts"]) == set(hierarchy_levels(topology, "tree-proband").conflicts)
    for study in ("households", "lifetimes"):
        coverage = json.loads((root / f"studies/{study}/coverage.json").read_text())
        assert set(coverage["people"]) == active, study
    relatives = json.loads((root / "studies/current-relatives/relationships.json").read_text())
    assert set(relatives["selected_people"]) == active
    for study in ("world-map", "country-density"):
        coverage = json.loads((root / f"studies/{study}/coverage.json").read_text())
        assert set(coverage["people"] if study == "world-map" else coverage) == active, study
    outline = subprocess.check_output(["tree", "-d", "--noreport", "trees"], text=True, cwd=archive).strip()
    assert outline in root.joinpath("docs/tree-index.md").read_text()
    print(
        f"{len(people)} tree entries; {G.number_of_nodes()} graph nodes; {len(ids)} unique sourced birthplaces; local links and census files valid."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
