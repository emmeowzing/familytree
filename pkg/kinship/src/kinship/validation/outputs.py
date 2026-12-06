"""Check local links, branch parent structure, census images, and graph integrity."""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

import networkx as nx
from attrs import asdict
from markdown_it import MarkdownIt
from PIL import Image

from kinship.analysis.evidence import research_evidence
from kinship.domain.events import Lifespan
from kinship.graph.chronology import chronological_rows
from kinship.graph.hierarchy import hierarchy_levels
from kinship.graph.topology import load_topology
from kinship.presentation.network.chronological import chronological_projection
from kinship.presentation.network.projection import evidence_graph
from kinship.research.inventory import profiles
from kinship.storage.paths import data_root, repository_root
from kinship.storage.schema import Codec


def markdown_links(document: str) -> tuple[str, ...]:
    """
    Read inline destinations, including links inside the archive's footnote definitions.

    Args:
        document (str): Maintained Markdown source.

    Returns:
        tuple[str, ...]: Inline destinations, excluding code, raw HTML and reference-only links.
    """
    # Footnote definitions contain prose and links, not ordinary reference-link URLs.
    pending = list(MarkdownIt("commonmark").disable("reference").parse(document))
    destinations: list[str] = []
    while pending:
        token = pending.pop()
        destination = token.attrGet("href") if token.type == "link_open" else token.attrGet("src") if token.type == "image" else None
        if destination is not None:
            destinations.append(destination)
        pending.extend(token.children or ())
    return tuple(destinations)


def maintained_markdown(root: Path) -> tuple[Path, ...]:
    """
    Select maintained Markdown without traversing ignored browser build copies.

    Args:
        root (Path): Existing source checkout.

    Returns:
        tuple[Path, ...]: Sorted tracked or nonignored Markdown files, excluding symlinks.
    """
    names = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, text=True).split(
        "\0"
    )
    return tuple(
        sorted(
            root / name
            for name in set(names)
            if name.endswith(".md")
            and not any(part.startswith(".") for part in Path(name).parts)
            and (root / name).is_file()
            and not (root / name).is_symlink()
        )
    )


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
    for f in maintained_markdown(root):
        for link in markdown_links(f.read_text()):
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
    if receipt.get("layout_mode") == "chronological":
        projection = chronological_projection(
            topology, evidence_graph(topology), Codec(dict[str, Lifespan]).read(archive / "studies/lifetimes/lifespans.json")
        )
        chronology = chronological_rows(
            {node: anchor.year for node, anchor in projection.anchors.items()},
            projection.dependencies,
            projection.partners,
            dict.fromkeys(projection.display, 1.0),
            receipt["generation_lenience"],
            receipt["time_band_years"],
        )
        assert receipt["layout_conflicts"] == [asdict(conflict) for conflict in chronology.conflicts]
    else:
        assert set(receipt["layout_conflicts"]) == set(hierarchy_levels(topology, "tree-proband").conflicts)

    # The relaxed view must preserve evidence even though its cards and line
    # styles intentionally emphasize leads that still need corroboration.
    research = nx.read_graphml(root / "studies/kinship-network/kinship-unconfirmed.graphml", force_multigraph=True)
    review = json.loads((root / "studies/kinship-network/kinship-unconfirmed-coverage.json").read_text())
    assert set(research) == set(G)
    assert set(research.edges(keys=True)) == set(G.edges(keys=True))
    for node, row in G.nodes(data=True):
        assert research.nodes[node].get("source_label", research.nodes[node]["label"]) == row["label"]
        assert research.nodes[node]["status"] == row["status"]
    for left, right, key, edge in G.edges(keys=True, data=True):
        assert all(research[left][right][key].get(field) == value for field, value in edge.items())
    expected_review = research_evidence(topology, profiles(archive))
    assert review["evidence_review"] == json.loads(json.dumps(asdict(expected_review)))
    assert set(review["people"]) == active
    assert set(review["statement_accounting"]) == set(receipt["statement_accounting"])
    assert set(review["input_sha256"]) == {
        "family.json",
        "studies/network-overrides.json",
        "studies/fackler-leads/relationships.json",
        "research/people.json",
        "studies/lifetimes/lifespans.json",
    }
    for name, digest in review["input_sha256"].items():
        assert hashlib.sha256((archive / name).read_bytes()).hexdigest() == digest, f"Stale research view: {name}"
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
