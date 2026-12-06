"""Regenerate directory listings and source links from the structured tree."""

from __future__ import annotations

import json
import logging
import os
import subprocess
from pathlib import Path

import networkx as nx

from kinship.storage.paths import data_root, repository_root, source_path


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
    households = json.loads((root / "studies/households/coverage.json").read_text())
    relatives = json.loads((root / "studies/current-relatives/relationships.json").read_text())
    work = json.loads((root / "studies/work-and-service/coverage.json").read_text())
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
        f"[![Historical ancestry]({asset}studies/kinship-network/kinship-ancestors.png)](studies/kinship-network/kinship-ancestors.svg)",
        "",
        "The ancestry view follows the recorded ancestral line with approved name-only current anchors. [The complete network, including current relatives](studies/kinship-network/kinship-network.svg), uses the same top-down hierarchy. Spouses sit side by side with adjoining junctions. [The complete Mermaid family tree](studies/family-tree/README.md) links every person to sources, and the [ancestor directory](studies/family-tree/directory.md) provides clickable hierarchical navigation. [One household chart](studies/households/README.md) and [one relationship chart](studies/current-relatives/README.md) retain the complete active inventory. The [complete GraphML](studies/kinship-network/kinship-network.graphml) retains individual identities, household junctions, spouse links and provisional relationships.",
        "",
        "## Life and work",
        "",
        f"[![Recorded occupations]({asset}studies/work-and-service/occupations.png)](studies/work-and-service/README.md)",
        "",
        f"The [work and service study](studies/work-and-service/README.md) records civilian work for {len(work['civilian_people'])} people and affirmative military-service evidence for {len(work['military_people'])}. Its pie counts each supported person-category pair once, allowing several careers per person. It lists every retained service observation, including candidates, and keeps missing work histories visible.",
        "",
        "| Relative | Work and contributions supported by retained evidence |",
        "| --- | --- |",
        "| Roger L. Misso | Eastman Kodak employee, Marine Corps service in 1959-1963, parish usher and former Knights of Columbus Grand Knight. |",
        "| Janet Doyle Wooldridge and Bonnie Fackler Stremich | Janet was a nurse's aide at Orleans County Nursing Home; Bonnie worked as a certified nursing assistant for 46 years. |",
        "| James L. Fackler | Orleans County dispatcher and farmer. |",
        "| John Philip Fackler Sr., John Philip Fackler Jr. and Leonard Fackler | Cigar-making and agricultural occupations; company ownership and the identities behind some business listings remain unresolved. |",
        "| Clark Allis and Thomas Wells Allis | Clark's fruit-growing and association work; Thomas's pioneer-farming memoir and reported service as a justice of the peace. |",
        "| George N., Daniel Ganson and Wesley Alpheus Aber | Civil War service in official publications; their proposed relationship to Jeanette Aber remains unproved. |",
        "| Wesley Fillmore Barry | Farmer and later mechanic; official Civil War records identify the 8th New York Artillery and later 10th Infantry. Conflicting record details are preserved. |",
        "| Walter M. Lewis | Farmer; private in the 1st New York Artillery, Battery K then H, September 1864 to May 1865. |",
        "| Earl James Doyle | U.S. Army PFC in World War II, recorded in a VA-derived burial listing. Guarding German POWs near New York City remains family-reported. |",
        "| John Francis Panek | Two years in the Army, thirty years at Kodak, and development of Panek Farms, reported in his obituary. |",
        "| Otto Misso and Joseph Piazza Sr. | Otto's obituary reports World War II service and Harrison Radiator employment. Joseph's spouse's obituary identifies him as a veteran; branch and unit remain unknown. |",
        "| Abijah Lewis, Arthur and Ivan Barry, John M. Doyle, David G. Pratt | Carpentry in retained census and obituary evidence. |",
        "",
        "The [work, contributions and service review](pkg/kinship-data/src/kinship_data/research/work-and-service.md) provides sources, additional people and open employment, company, property and military questions. An occupation does not establish business ownership, and a draft record alone would not establish service.",
        "",
        "The [military review of all 54 ancestor identities](pkg/kinship-data/src/kinship_data/research/military-review.md) distinguishes affirmative evidence, provisional matches, bounded searches and name-only restrictions.",
        "",
        "[Service assignments](pkg/kinship-data/src/kinship_data/research/service-assignments.md) separate individual records from unit history. [International research](pkg/kinship-data/src/kinship_data/research/international-records.md) records the actual searches and remaining origin questions. The [official repository catalog](pkg/kinship-data/src/kinship_data/research/repositories.md) routes every mapped place and lists business registries for all 50 states, Canada and the referenced European countries.",
        "",
        "[One merged event history](studies/event-history/README.md) traces every recorded life along a single tall, annotated timeline, from the latest dated observation back to the earliest. [Open the full SVG](studies/event-history/family-event-history.svg).",
        "",
        "[Every person's research and obituary status](pkg/kinship-data/src/kinship_data/research/README.md) links life summaries, individual profiles, sources and next records. A notice mentioning a relative is not that relative's own obituary. Searches and archive failures are retained in [bounded receipts](pkg/kinship-data/src/kinship_data/research/searches.jsonl).",
        "",
        "[One lifetime chart](studies/lifetimes/README.md) retains every active identity, including people with no dates. [Archive coverage](pkg/kinship-data/src/kinship_data/research/archives.md) distinguishes searchable holdings from unavailable pages. Research is ongoing; no all-newspaper or complete obituary coverage is claimed.",
        "",
        "[Travel and migration](studies/travel/README.md) connects countries and travellers with retained manifest images, census-reported migration years and explicit candidate identities. [Port coverage](pkg/kinship-data/src/kinship_data/research/immigration.md) includes U.S. and Canadian arrivals, land borders, departures and returns.",
        "",
        "## Current relatives",
        "",
        "[The descendant register](pkg/kinship-data/src/kinship_data/research/current-relatives.md) includes Emma's sisters Lindsey, Serena and Jillian Doyle; confirmed cousins; both parents' named siblings; and the wider families reached through the cited notices. "
        f"[One relationship chart](studies/current-relatives/README.md) retains {len(relatives['selected_people'])} active identities and {len(relatives['rows'])} relationship or unlinked-person rows, with the source and exact relationship type beside each link. Some relatives have only a first name in a source and remain unresolved identities.",
        "",
        "The complete network plot and GraphML include these relationships. The historical ancestry view follows only the recorded ancestral line. Later-life spouses remain, but their separate families are not expanded without an independent blood connection; [scope decisions](pkg/kinship-data/src/kinship_data/research/scope.md) preserve the uncertainty. Missing parents, step relationships and named companions remain explicit; a shared surname or property does not supply a parent-child link.",
        "",
        "## Data contracts",
        "",
        "Typed attrs records and strict cattrs conversion define every person, research profile, life record, relationship, work observation and repository route. Fifteen JSON schemas are generated from those declarations. Validation checks identity coverage, source references and relationship endpoints while keeping household layout separate from genealogical claims.",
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
            f"- {link('README.md', folder, b['title'])} · {link('README.md', 'studies/households/households.png', 'chart PNG')} · {link('README.md', 'studies/households/households.svg', 'chart SVG')}"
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
            f"- {link(folder, 'studies/households/README.md', 'Household diagrams')}: one complete chart with evidence status.",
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
        "[All studies](studies/README.md) · [World map](studies/world-map/README.md) · [Country birthplace study](studies/country-density/README.md) · [NetworkX kinship graph](studies/kinship-network/README.md) · [Press and land records](studies/press-and-land/README.md)",
    ]
    root_docs += [
        "",
        "[Source register](pkg/kinship-data/src/kinship_data/sources/README.md) | [Portraits](pkg/kinship-data/src/kinship_data/sources/photos.md) | [Historical addresses](pkg/kinship-data/src/kinship_data/sources/historical-addresses.csv) | [Evidence and research skill](SKILL.md) | [Directory index](docs/tree-index.md)",
        "",
        "## Maintain the archive",
        "",
        "The `kinship` package separates domain records, storage, graphs, research, analysis, presentation, validation and CLI composition. `kinship-questions` separates questionnaire models, persistence, workflow and commands. `kinship-data` owns the bundled evidence under `pkg/kinship-data/src/kinship_data/`. Generated figures stay under `studies/`. See the [package hierarchy](docs/architecture.md). Edit the data package in this checkout, then run the offline generators:",
        "",
        "```sh",
        "poetry run kinship-study all",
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
        "Which children are linked to each parent or household?",
        "",
        f"[![All household panels]({asset}studies/households/households.png)](households.svg)",
        "",
        f"One hierarchical plot retains all {len(households['people'])} active people. Earlier households sit below descendants within each connected component. Links continue through the exact child's identity into later households or parent roles. Each panel preserves the stated parent or household owner; a partner is not silently made the parent of another person's child. Unlinked identities remain visible.",
        "",
        "[Coverage and panel ownership](coverage.json) | [Complete relationship chart](../current-relatives/README.md)",
        "",
    ]
    (root / "studies/households/README.md").write_text("\n".join(chart_docs))
    graph = nx.read_graphml(root / "studies/kinship-network/kinship-network.graphml")
    individuals = sum(node["node_type"] == "person" for _, node in graph.nodes(data=True))
    junctions = len(graph) - individuals
    ancestry = json.loads((root / "studies/kinship-network/kinship-ancestors-coverage.json").read_text())
    network_docs = [
        "# Kinship network",
        "",
        "How do current relatives and earlier generations connect?",
        "",
        "Both plots run top-down, from current family toward earlier generations, using the original evidence colors and person cards. The ancestry view includes name-only current anchors. Canvas width grows to preserve full-size names; SVG is scalable and PNG is exported at 240 dpi.",
        "",
        "## Historical ancestry",
        "",
        f"[![Historical ancestry]({asset}studies/kinship-network/kinship-ancestors.png)](kinship-ancestors.svg)",
        "",
        f"{len(ancestry['people'])} people in the recorded ancestral closure. Provisional links remain qualified. [SVG](kinship-ancestors.svg) | [PNG](kinship-ancestors.png) | [GraphML](kinship-ancestors.graphml) | [Coverage](kinship-ancestors-coverage.json)",
        "",
        "## All current and historical relatives",
        "",
        f"[![Complete family network]({asset}studies/kinship-network/kinship-network.png)](kinship-network.svg)",
        "",
        f"The GraphML contains {individuals} individual people, {junctions} household connectors and {graph.number_of_edges()} source-bound edges. Every active identity appears in this plot, including unlinked research identities. A household connector is not a person or a separate parent assertion.",
        "",
        "[SVG](kinship-network.svg) | [PNG](kinship-network.png) | [Complete GraphML](kinship-network.graphml) | [DOT](kinship-network.dot) | [Coverage and line accounting](coverage.json)",
        "",
        "Repeated claims share drawing lines. Sibling or grandparent claims already represented by an explicit ancestral path remain in the [complete statement register](statements.md). Groups marked Parents not assigned are layout connectors, never invented ancestors. The GraphML retains every original claim, including multiplicity, direction, source, status and wording.",
        "",
        "Missing parents, late-remarriage scope and uncertain identities remain explicit. [Research scope](../../pkg/kinship-data/src/kinship_data/research/scope.md) | [One household plot](../households/README.md) | [One relationship plot](../current-relatives/README.md) | [One lifetime plot](../lifetimes/README.md)",
        "",
    ]
    (root / "studies/kinship-network/README.md").write_text("\n".join(network_docs))
    studies = [
        (
            "kinship-network",
            "Historical ancestry and complete family network",
            "Every active identity and all source-bound relationship claims",
        ),
        ("households", "Households", "One complete chart with parent and household ownership"),
        ("current-relatives", "Relationships", "One complete relationship and unlinked-person chart"),
        ("lifetimes", "Lifetimes", "One calendar for every identity, including unknown dates"),
        (
            "family-tree",
            "Complete Mermaid family tree and directory",
            "Every identity and source relationship, plus the recursive ancestor directory",
        ),
        ("event-history", "Merged event history", "Every retained dated and undated life observation"),
        ("world-map", "World map", "Reviewed physical presence, property, document origins and explicit movements"),
        ("country-density", "Birthplace coverage", "Known, candidate, unknown and restricted birthplace evidence"),
        ("press-and-land", "Historical documents, work and property", "Dated press, land, business, civil, census and memoir evidence"),
        (
            "work-and-service",
            "Occupations and military service",
            "Unique supported civilian person-category pairs and every retained service observation",
        ),
        ("travel", "Travel and migration", "Retained manifest and census migration evidence"),
        ("fackler-leads", "Fackler research cluster", "Separate sourced links and unresolved identities"),
    ]
    (root / "studies/README.md").write_text(
        "# Family-history studies\n\nEach study has a rendered figure and a stated evidence scope. Domain-specific studies include only people with relevant retained evidence; they do not invent travel or employment for unknown lives.\n\n| Study | Evidence scope |\n| --- | --- |\n"
        + "\n".join(f"| [{title}]({folder}/README.md) | {scope} |" for folder, title, scope in studies)
        + "\n"
    )
    logging.info("Regenerated branch navigation and complete study index")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
