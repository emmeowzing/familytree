"""
Publish the complete Mermaid family graph, linked person register and ancestor directory.
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import os
from collections.abc import Iterable
from pathlib import Path

from kinship.graph.directory import ancestor_directory
from kinship.graph.hierarchy import ancestor_ids
from kinship.graph.mermaid import mermaid_source, person_anchor
from kinship.graph.topology import load_topology
from kinship.presentation.documents.contents import with_contents
from kinship.research.inventory import profiles, source_urls
from kinship.storage.paths import data_root, repository_root

LOGGER = logging.getLogger(__name__)
INPUTS = (
    "family.json",
    "studies/network-overrides.json",
    "studies/fackler-leads/relationships.json",
    "research/people.json",
    "sources/README.md",
)


def main(root: Path | None = None, debug: bool = False, check: bool = False) -> int:
    """
    Generate all navigable people and ancestor pages from the current complete inventory.

    Args:
        root (Path | None): Existing source checkout, or current working directory.
        debug (bool): Whether diagnostic logging is enabled.
        check (bool): Whether to compare expected content without writing files.

    Returns:
        int: Zero when current or successfully written; one for stale output in check mode.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    root = repository_root(root)
    archive = data_root(root)
    destination = root / "studies/family-tree"
    topology = load_topology(root)
    people = {person.id: person for person in topology.people}
    reviewed = profiles(root)
    urls = source_urls(root)
    names = {person.id: person.name for person in topology.people}
    names.update({group.id: " / ".join(names[member] for member in group.members) for group in topology.households})
    source_text = mermaid_source(topology)
    ancestors = ancestor_directory(topology, "tree-proband")
    assert {entry.person_id for entry in ancestors} == ancestor_ids(topology, "tree-proband") | {"tree-proband"}

    def person_link(person_id: str) -> str:
        return f"[{names[person_id]}](people.md#{person_anchor(person_id)})"

    def citations(ids: Iterable[str]) -> str:
        return (
            ", ".join(f"[{identifier}]({urls[identifier]})" for identifier in sorted(set(ids)))
            or "No registered source ID on this statement"
        )

    directory = [
        "# Ancestor directory",
        "",
        "Which recorded ancestry paths lead from the subject to earlier generations?",
        "",
        "[Complete family graph](README.md) | [Every person and source](people.md)",
        "",
        "Each indentation follows an explicit ancestry claim or the retained ancestral layout. "
        "A grandparent claim stays labeled as such; no intervening parent is invented. Repeated routes link back to the same person.",
        "",
    ]
    for entry in ancestors:
        qualification = "; ".join(entry.relationships)
        if entry.repeated:
            qualification += "; already expanded above"
        directory.append("  " * entry.depth + "- " + person_link(entry.person_id) + (f" ({qualification})" if qualification else ""))
    directory.extend(
        [
            "",
            "## Complete name index",
            "",
            "All identities remain available here, including collateral relatives and disconnected candidates.",
            "",
        ]
    )
    for branch in sorted({person.branch for person in topology.people}):
        directory.extend([f"### {branch.replace('-', ' ').title()}", ""])
        directory.extend(
            f"- {person_link(person.id)}"
            for person in sorted(topology.people, key=lambda person: (person.name.casefold(), person.id))
            if person.branch == branch
        )
        directory.append("")

    register = [
        "# Every person and source",
        "",
        "[Complete family graph](README.md) | [Hierarchical ancestor directory](directory.md)",
        "",
        "Each identity has its own anchor. Shared profile folders never merge people. Relationship wording, direction and evidence status remain explicit.",
        "",
    ]
    relationships: dict[str, list[str]] = {person: [] for person in people}
    for claim in topology.relationships:
        relation = claim.relationship
        row = (
            f"{person_link(relation.a)} -> {person_link(relation.b)}: {relation.wording}; {relation.status}. {citations(relation.sources)}."
        )
        if relation.basis:
            row += " " + relation.basis
        relationships[relation.a].append(row)
        relationships[relation.b].append(row)
    household_members = {group.id: group.members for group in topology.households}
    for lineage in topology.lineage:
        parents = household_members.get(lineage.ancestor, (lineage.ancestor,))
        row = (
            " / ".join(person_link(person) for person in parents)
            + f" -> {person_link(lineage.child)}: ancestry layout; {lineage.status}. {citations(lineage.sources)}."
        )
        for person in (*parents, lineage.child):
            relationships[person].append(row)
    for person in sorted(topology.people, key=lambda person: (person.name.casefold(), person.id)):
        profile = reviewed[person.id]
        register.extend(
            [
                f'<a id="{person_anchor(person.id)}"></a>',
                "",
                f"## {person.name}",
                "",
                f"Identity evidence: {person.status}. Branch: {person.branch}.",
                "",
            ]
        )
        if person.folder:
            register.extend([f"[Profile and timeline]({os.path.relpath(archive / person.folder / 'README.md', destination)})", ""])
        register.extend(["Sources: " + citations(profile.sources) + ".", ""])
        if profile.obituaries:
            register.extend(
                f"- [{html.escape(obituary.title)}]({obituary.url}): {obituary.status}; {obituary.match}" for obituary in profile.obituaries
            )
            register.append("")
        register.extend(f"- {row}" for row in relationships[person.id])
        if not relationships[person.id]:
            register.append("No ancestry or relationship claim is registered for this identity.")
        register.append("")

    readme = [
        "# Complete family tree",
        "",
        "How does every registered relative or research candidate connect, and which records support each link?",
        "",
        f"The diagram includes **all {len(people)} people**, {len(topology.households)} household connectors, "
        f"{len(topology.lineage)} ancestry-layout links and {len(topology.relationships)} relationship statements.[^coverage]",
        "",
        "- [Mermaid diagram](#mermaid-diagram)",
        "- [Hierarchical ancestor directory](directory.md)",
        "- [Every person and source](people.md)",
        "",
        "## Mermaid diagram",
        "",
        "Select a person to open their source and relationship entry. The directory and person register provide ordinary Markdown links "
        "when a viewer disables diagram links. Dashed arrows retain provisional or family-reported claims. "
        "Small circular connectors represent existing household groups; membership alone does not assert marriage. "
        "The arrow points from the first named relationship role to the second. Unconnected candidates remain visible.",
        "",
        "```mermaid",
        source_text.rstrip(),
        "```",
        "",
        "## Regenerate",
        "",
        "From the existing checkout with its locked Python environment:",
        "",
        "```sh",
        "poetry run kinship-study family",
        "poetry run kinship-study family --check",
        "```",
        "",
        "The historical ancestry plot and complete network plot retain the larger cards and adjacent partner junctions. "
        "See [the plot study](../kinship-network/README.md) and [generation guide](../../docs/studies.md).",
        "",
        "[^coverage]: [Complete person and source register](people.md), [coverage receipt](coverage.json) and [Mermaid source](family-tree.mmd).",
        "",
    ]
    outputs = {
        "README.md": with_contents("\n".join(readme)),
        "family-tree.mmd": source_text,
        "directory.md": "\n".join(directory),
        "people.md": "\n".join(register),
    }
    receipt = {
        "people": sorted(people),
        "ancestors": sorted({entry.person_id for entry in ancestors} - {"tree-proband"}),
        "households": [group.id for group in topology.households],
        "lineage": [link.input for link in topology.lineage],
        "relationships": [claim.input for claim in topology.relationships],
        "inputs": {name: hashlib.sha256((archive / name).read_bytes()).hexdigest() for name in INPUTS},
        "outputs": {name: hashlib.sha256(content.encode()).hexdigest() for name, content in outputs.items()},
    }
    outputs["coverage.json"] = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    if check:
        stale = [
            name for name, content in outputs.items() if not (destination / name).exists() or (destination / name).read_text() != content
        ]
        LOGGER.info("Checked complete family pages: %d stale files", len(stale))
        return int(bool(stale))
    destination.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (destination / name).write_text(content)
    LOGGER.info("Rendered %d people and %d ancestor identities with source links", len(people), len(receipt["ancestors"]))
    return 0
