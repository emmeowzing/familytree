"""Regenerate directory listings and source links from the structured tree."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from pathlib import Path

import networkx as nx

from kinship.paths import data_root, repository_root, source_path


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run index readmes in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Regenerating archive navigation")

    root = repository_root(root)
    archive = data_root(root)
    data = json.loads((archive / "family.json").read_text())
    marker = "\n<!-- Generated navigation follows -->"

    def append(path, tail, initial=None):
        old = path.read_text().split(marker, 1)[0].rstrip() if path.exists() else initial
        path.write_text(old + "\n" + marker + "\n\n" + tail.rstrip() + "\n")

    def rel(src, dst):
        return os.path.relpath(source_path(root, dst), source_path(root, src).parent)

    def link(src, dst, label):
        return f"[{label}]({rel(src, dst)})"

    asset = "https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/"
    pages = json.loads((root / "studies/households/pages.json").read_text())
    relatives = json.loads((root / "studies/current-relatives/relationships.json").read_text())
    research_people = json.loads((archive / "research/people.json").read_text())
    root_docs = [
        "# Kinship",
        "",
        "A sourced family-history archive with individual timelines, obituary evidence and readable household diagrams. The maternal Misso-Paolini and Fackler-Allis branches and paternal Doyle and Barry branches connect through Emma Doyle. Unconfirmed identities remain explicit research leads.",
        "",
        "## Contents",
        "",
        "- [Quick start](#quick-start)",
        "- [Family tree](#family-tree)",
        "- [Life and work](#life-and-work)",
        "- [Current relatives](#current-relatives)",
        "- [Data contracts](#data-contracts)",
        "- [Branches and sources](#branches-and-sources)",
        "- [Maintain the archive](#maintain-the-archive)",
        "",
        "## Quick start",
        "",
        "Use Python 3.13 and Poetry. On macOS, `brew bundle` installs the native prerequisites.",
        "",
        "```sh",
        "poetry sync",
        "poetry run kinship --root . inventory",
        "poetry run kinship --root . render --check",
        "```",
        "",
        "## Family tree",
        "",
        f"[![Three-generation family pedigree]({asset}studies/kinship-network/kinship-network.png)](studies/kinship-network/kinship-network.svg)",
        "",
        "The overview shows parents and grandparents. [Ancestral household diagrams](studies/households/README.md) and [descendant relationship pages](studies/current-relatives/README.md) provide readable local views. The [complete GraphML](studies/kinship-network/kinship-network.graphml) retains individual identities, household junctions, spouse links and provisional relationships.",
        "",
        "## Life and work",
        "",
        "| Relative | Work and contributions supported by retained evidence |",
        "| --- | --- |",
        "| Roger L. Misso | Eastman Kodak employee, Marine Corps service in 1959-1963, parish usher and former Knights of Columbus Grand Knight. |",
        "| Janet Doyle Wooldridge and Bonnie Fackler Stremich | Janet was a nurse's aide at Orleans County Nursing Home; Bonnie worked as a certified nursing assistant for 46 years. |",
        "| James L. Fackler | Orleans County dispatcher and farmer. |",
        "| John Philip Fackler Sr., John Philip Fackler Jr. and Leonard Fackler | Cigar-making and agricultural occupations; company ownership and the identities behind some business listings remain unresolved. |",
        "| Clark Allis and Thomas Wells Allis | Clark's fruit-growing and association work; Thomas's first-person account of pioneer farming. |",
        "| George N., Daniel Ganson and Wesley Alpheus Aber | Civil War service in official publications; their proposed relationship to Jeanette Aber remains unproved. |",
        "",
        "The [work, contributions and service review](pkg/kinship-data/src/kinship_data/research/work-and-service.md) provides sources, additional people and open employment, company, property and military questions. An occupation does not establish business ownership, and a draft record alone would not establish service.",
        "",
        "[One merged event history](studies/event-history/README.md) traces every recorded life along a single tall, annotated timeline, from the latest dated observation back to the earliest. [Open the full SVG](studies/event-history/family-event-history.svg).",
        "",
        "[Every person's research and obituary status](pkg/kinship-data/src/kinship_data/research/README.md) links life summaries, individual profiles, sources and next records. A notice mentioning a relative is not that relative's own obituary. Searches and archive failures are retained in [bounded receipts](pkg/kinship-data/src/kinship_data/research/searches.jsonl).",
        "",
        "[Lifetime charts](studies/lifetimes/README.md) use horizontal names and numbered pages, including people with no dates. [Archive coverage](pkg/kinship-data/src/kinship_data/research/archives.md) distinguishes searchable holdings from unavailable pages. Research is ongoing; no all-newspaper or complete obituary coverage is claimed.",
        "",
        "[Travel and migration](studies/travel/README.md) connects countries and travellers with retained manifest images, census-reported migration years and explicit candidate identities. [Port coverage](pkg/kinship-data/src/kinship_data/research/immigration.md) includes U.S. and Canadian arrivals, land borders, departures and returns.",
        "",
        "## Current relatives",
        "",
        "[The descendant register](pkg/kinship-data/src/kinship_data/research/current-relatives.md) includes Emma's sisters Lindsey, Serena and Jillian Doyle; confirmed cousins; both parents' named siblings; and the wider families reached through the cited notices. "
        f"[{len(relatives['pages'])} relationship pages](studies/current-relatives/README.md) retain {len(relatives['selected_people'])} additional identities and {len(relatives['rows'])} statements, with the source and exact relationship type beside each link. Some relatives have only a first name in a source and remain unresolved identities.",
        "",
        "The complete GraphML includes these relationships. The seven-person pedigree and ancestral household layout keep their narrower scope. Missing parents, step relationships and named companions remain explicit; a shared surname or property does not supply a parent-child link.",
        "",
        "## Data contracts",
        "",
        "Typed attrs records and strict cattrs conversion define every person, research profile, life record and relationship. Eleven JSON schemas are generated from those declarations. Validation checks identity coverage, source references and relationship endpoints while keeping household layout separate from genealogical claims.",
        "",
        "```sh",
        "poetry run kinship --root . contracts check",
        "poetry run kinship --root . contracts schema --name person-record",
        "poetry run kinship --root . contracts schema --name relationship",
        "```",
        "",
        "[The contract guide](docs/contracts.md) explains relationship types, evidence status, schema generation, JSON export and the reviewed format migration. These commands read local files and need no credentials.",
        "",
        "## Branches and sources",
        "",
    ]
    for b in data["branches"]:
        folder = f"trees/{b['id']}/README.md"
        root_docs += [
            f"- {link('README.md', folder, b['title'])} · {link('README.md', f'studies/households/{b["id"]}.png', 'chart PNG')} · {link('README.md', f'studies/households/{b["id"]}.svg', 'chart SVG')}"
        ]
        content = [f"# {b['title']}", "", "## Earliest documented or family-confirmed people", ""]
        for n in b["people"]:
            if not n.get("parent"):
                content += [f"- {link(folder, n['folder'] + '/README.md', n['label'])}: {n['detail']}."]
        content += [
            "",
            "## Records and research",
            "",
            f"- {link(folder, 'sources/README.md', 'Source register')}: originals, citations and image rights.",
            f"- {link(folder, 'SKILL.md', 'Open leads')}: competing identities and next evidence.",
            f"- {link(folder, 'studies/households/README.md', 'Household diagrams')}: complete numbered pages and evidence status.",
        ]
        source_path(root, folder).write_text("\n".join(content) + "\n")
        for n in b["people"]:
            src = n["folder"] + "/README.md"
            children = [c for c in b["people"] if c.get("parent") == n["id"]]
            parents = [c for c in b["people"] if c["id"] == n.get("parent")]
            nav = ["## Records and navigation", ""]
            for par in parents:
                nav += [f"- Parent level: {link(src, par['folder'] + '/README.md', par['label'])}."]
            for child in children:
                nav += [f"- Child level: {link(src, child['folder'] + '/README.md', child['label'])} ({child['detail']})."]
            nav += [
                f"- {link(src, folder, 'Branch index')}: chart and earliest supported generation.",
                f"- {link(src, 'sources/README.md', 'Source and photo register')}: citations, files and image notes.",
                f"- {link(src, 'sources/historical-addresses.csv', 'Historical addresses')}: date and record locator.",
                f"- {link(src, 'SKILL.md', 'Unverified leads')}: findings not promoted to this tree.",
            ]
            for record in n.get("records", []):
                nav += [f"- {link(src, record['path'], record['description'])}."]
            append(source_path(root, src), "\n".join(nav))
    outline = subprocess.check_output(["tree", "-d", "--noreport", "trees"], cwd=archive, text=True).strip()
    root_docs += [
        "",
        "[Country birthplace study](studies/country-density/README.md) · [NetworkX kinship graph](studies/kinship-network/README.md) · [Press and land records](studies/press-and-land/README.md)",
    ]
    root_docs += [
        "",
        "[Source register](pkg/kinship-data/src/kinship_data/sources/README.md) | [Portraits](pkg/kinship-data/src/kinship_data/sources/photos.md) | [Historical addresses](pkg/kinship-data/src/kinship_data/sources/historical-addresses.csv) | [Evidence and research skill](SKILL.md) | [Directory index](docs/tree-index.md)",
        "",
        "## Maintain the archive",
        "",
        "The `kinship` package owns research and rendering code. `kinship-data` owns the bundled evidence under `pkg/kinship-data/src/kinship_data/`. Generated figures stay under `studies/`. Edit the data package in this checkout, then run the offline generators:",
        "",
        "```sh",
        "poetry run kinship-study households",
        "poetry run kinship-study network",
        "poetry run kinship-study lifetimes",
        "poetry run kinship-study fackler",
        "poetry run kinship-study travel",
        "poetry run kinship-study history",
        "poetry run kinship-study index",
        "poetry run kinship-study timelines",
        "poetry run kinship --root . render",
        "poetry run kinship-study validate",
        "poetry run pytest",
        "```",
        "",
        "[Research commands](docs/research.md) document inventory, query planning, bounded free searches, receipt recording and reviewed event updates. [The project skill](SKILL.md) preserves open questions, conflicting records and the recursive research workflow.",
        "",
        "Add stable IDs and cited relationships to `family.json`, events to `timelines.json`, and per-person obituary assessments to `research/people.json`. Regenerate navigation and charts. The folder tree groups households; the graph and research records keep people separate.",
        "",
        "Historical addresses belong to dated records. Current contact information and private living-person details are excluded. Original newspaper pages and memorial images are linked when redistribution rights are unclear.",
        "",
    ]
    (root / "README.md").write_text("\n".join(root_docs))
    (root / "docs/tree-index.md").write_text(
        "# Family directory index\n\nGenerated from `family.json` profile folders.\n\n```text\n" + outline + "\n```\n"
    )
    chart_docs = [
        "# Household diagrams",
        "",
        "Which children are linked to each parent or household? All branch entries appear on these numbered pages. Spouses retain their own identities; only the identified child is linked to an ancestral household.",
        "",
    ]
    for branch in data["branches"]:
        chart_docs.extend(["## " + branch["title"], ""])
        for number, stem in enumerate(pages[branch["id"]], 1):
            chart_docs.extend(
                [f"### Page {number}", "", f"[![Household page {number}]({asset}studies/households/{stem}.png)]({stem}.svg)", ""]
            )
    (root / "studies/households/README.md").write_text("\n".join(chart_docs))
    graph = nx.read_graphml(root / "studies/kinship-network/kinship-network.graphml")
    individuals = sum(node["status"] != "junction" for _, node in graph.nodes(data=True))
    junctions = len(graph) - individuals
    household_pages = sum(map(len, pages.values()))
    entries = sum(len(branch["people"]) for branch in data["branches"])
    coverage = (
        f"The GraphML contains {individuals} individual people and {junctions} household junctions. "
        f"The overview shows seven people across three generations; [{household_pages} household pages](../households/README.md) "
        f"retain all {entries} branch entries and explicit parental links. "
        f"The {len(relatives['selected_people'])} additional identities have [{len(relatives['pages'])} relationship pages](../current-relatives/README.md). "
        f"The [lifetime pages](../lifetimes/README.md) retain all {len(research_people)} research entries, including the separate unlinked identities. "
        "First-name-only identities are not assumed to be distinct real people after all future matches are resolved. "
        "The Fackler research cluster keeps candidate identities distinct from the linked ancestry."
    )
    network_readme = root / "studies/kinship-network/README.md"
    before = network_readme.read_text()
    after, count = re.subn(r"The GraphML contains [^\n]+", coverage, before, count=1)
    assert count == 1, "Network README must retain its generated coverage paragraph"
    network_readme.write_text(after)
    logging.info("Regenerated branch navigation and household page index")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
