"""Regenerate directory listings and source links from the structured tree."""

from __future__ import annotations

import json
import logging
import os
import subprocess
from pathlib import Path

import networkx as nx

from kinship.presentation.documents.contents import with_contents
from kinship.presentation.documents.overview import Overview, render_overview
from kinship.research.inventory import source_urls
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
        path.write_text(with_contents(old + "\n" + marker + "\n\n" + tail.rstrip() + "\n"))

    def rel(src, dst):
        return os.path.relpath(source_path(root, dst), source_path(root, src).parent)

    def link(src, dst, label):
        return f"[{label}]({rel(src, dst)})"

    asset = "https://raw.githubusercontent.com/emmeowzing/kinship/research/political-activity-and-affiliations/"
    households = json.loads((root / "studies/households/coverage.json").read_text())
    relatives = json.loads((root / "studies/current-relatives/relationships.json").read_text())
    work = json.loads((root / "studies/work-and-service/coverage.json").read_text())
    for b in data["branches"]:
        folder = f"trees/{b['id']}/README.md"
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
        source_path(root, folder).write_text(with_contents("\n".join(content) + "\n"))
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
    ancestry = json.loads((root / "studies/kinship-network/kinship-ancestors-coverage.json").read_text())
    history = json.loads((root / "studies/event-history/receipt.json").read_text())
    geography = json.loads((root / "studies/world-map/coverage.json").read_text())
    overview = Overview(
        people=len(relatives["selected_people"]),
        ancestors=len(ancestry["people"]),
        civilian=len(work["civilian_people"]),
        military=len(work["military_people"]),
        relationships=len(relatives["rows"]),
        observations=history["observations"],
        places=len(geography["places"]),
        sources=source_urls(archive),
    )
    (root / "README.md").write_text(render_overview(overview))
    (root / "docs/tree-index.md").write_text(
        "# Family directory index\n\nGenerated from `family.json` profile folders.\n\n```text\n" + outline + "\n```\n"
    )
    chart_docs = [
        "# Household diagrams",
        "",
        "Which children are linked to each parent or household?",
        "",
        f"[![Chronological households]({asset}studies/households/households.png)](households.svg)",
        "",
        f"Follow all {len(households['people'])} people from earlier households above to their children below. Every partnership has its own junction; repeated cards carry matching person references. A later partner does not inherit earlier children. Undated and unlinked identities remain visible.[^households]",
        "",
        "[Explore the relationship chart](../current-relatives/README.md) | [Browse every person](../family-tree/people.md)",
        "",
        "[^households]: [Household ownership, dates and coverage](coverage.json) and [chronology method](../../docs/studies.md#family-views). Lateral statements remain in the complete network.",
        "",
    ]
    (root / "studies/households/README.md").write_text(with_contents("\n".join(chart_docs)))
    graph = nx.read_graphml(root / "studies/kinship-network/kinship-network.graphml")
    individuals = sum(node["node_type"] == "person" for _, node in graph.nodes(data=True))
    junctions = len(graph) - individuals
    ancestry = json.loads((root / "studies/kinship-network/kinship-ancestors-coverage.json").read_text())
    complete = json.loads((root / "studies/kinship-network/coverage.json").read_text())
    research = json.loads((root / "studies/kinship-network/kinship-unconfirmed-coverage.json").read_text())
    flagged_people = sum(bool(row["reasons"]) for row in research["evidence_review"]["people"].values())
    flagged_statements = sum(bool(row["reasons"]) for row in research["evidence_review"]["statements"].values())
    network_docs = [
        "# Kinship network",
        "",
        "How do current relatives and earlier generations connect?",
        "",
        "Follow dated households from earlier records above to later records below. Children branch beneath their recorded household or parent. Each partnership has its own junction, and matching person references identify repeated cards across households. Dotted lines connect occurrences of the same person; dashed relationship lines retain uncertainty.[^layout]"
        if complete.get("layout_mode") == "chronological"
        else "The selected generation view places the current family above earlier generations. Partner junctions and named lower stems preserve each person's ancestry.[^layout]",
        "",
        "## Historical ancestry",
        "",
        f"[![Historical ancestry]({asset}studies/kinship-network/kinship-ancestors.png)](kinship-ancestors.svg)",
        "",
        f"{len(ancestry['people'])} independent people, including name-only current anchors, occupy {ancestry['display_row_count']} display rows. Repeated cards are occurrences of those people, not additional ancestors.[^ancestors]",
        "",
        "[Open the full ancestry view](kinship-ancestors.svg) | [Browse its people](../family-tree/directory.md)",
        "",
        "## All current and historical relatives",
        "",
        f"[![Complete family network]({asset}studies/kinship-network/kinship-network.png)](kinship-network.svg)",
        "",
        f"The complete view keeps all {individuals} independent people and {graph.number_of_edges()} source statements, including current relatives and disconnected research leads, across {complete['display_row_count']} display rows.[^complete]",
        "",
        "[Open the full network](kinship-network.svg) | [Explore the linked family tree](../family-tree/README.md)",
        "",
        "Repeated claims can share a line. Groups marked Parents not assigned identify a gap; they do not create missing ancestors. The statement register preserves every claim's wording, status and sources.[^statements]",
        "",
        "## Expanded research tree, including unconfirmed leads",
        "",
        f"[![Expanded research tree with unconfirmed leads]({asset}studies/kinship-network/kinship-unconfirmed.png)](kinship-unconfirmed.svg)",
        "",
        f"The third view retains all {len(research['people'])} people and highlights {flagged_people} identities and {flagged_statements} relationship or lineage statements for further review. "
        "Amber dashed cards and lines mark explicit uncertainty or limited citations. Other records remain visible for context; their presence does not certify independent corroboration.[^unconfirmed]",
        "",
        "[Open the expanded research tree](kinship-unconfirmed.svg) | [Read each highlight's evidence and reason](unconfirmed.md)",
        "",
        "[Households](../households/README.md) | [Relationships](../current-relatives/README.md) | [Lifetimes](../lifetimes/README.md)",
        "",
        "## Sources and settings",
        "",
        f"The saved layout is **{complete.get('layout_mode', 'generations')}**, with row lenience **{complete['generation_lenience']}**. The [layout guide](../../docs/studies.md#family-views) explains calendar bands, repeated identities and the optional generation view. All person cards use the same font size.",
        "",
        "A child birth used to place a household does not date its marriage. Cards marked undated have no inferred year; their position follows recorded relationships. Calendar bands are ordered, but row spacing is not a linear time scale.",
        "",
        "[^layout]: [Layout method and settings](../../docs/studies.md#family-views) and [research scope](../../pkg/kinship-data/src/kinship_data/research/scope.md).",
        "[^ancestors]: [Ancestry coverage](kinship-ancestors-coverage.json) and [source graph](kinship-ancestors.graphml).",
        f"[^complete]: [Coverage and line accounting](coverage.json), [source graph](kinship-network.graphml) and [layout source](kinship-network.dot). The source graph also retains {junctions} household connectors, which are not people.",
        "[^statements]: [Complete relationship statement register](statements.md).",
        "[^unconfirmed]: [Evidence register](unconfirmed.md), [coverage and input hashes](kinship-unconfirmed-coverage.json), and [source graph with original statuses](kinship-unconfirmed.graphml). Citation counts are not a measure of independent confirmation.",
        "",
    ]
    (root / "studies/kinship-network/README.md").write_text(with_contents("\n".join(network_docs)))
    studies = [
        (
            "kinship-network",
            "Historical ancestry, complete network and unconfirmed research tree",
            "Every active identity and source-bound claim, with a third view highlighting uncertain or citation-limited records",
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
