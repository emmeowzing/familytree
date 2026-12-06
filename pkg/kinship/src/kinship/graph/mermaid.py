"""
Export every registered person and source relationship to portable Mermaid syntax.
"""

from __future__ import annotations

import html
import re

from kinship.graph.topology import Topology

__all__ = ["person_anchor", "mermaid_source"]


def person_anchor(person_id: str) -> str:
    """
    Return a stable safe Markdown anchor for an independently registered person.

    Args:
        person_id (str): Nonempty archive identifier.

    Returns:
        str: Lowercase collision-free encoding for the supported ASCII identifier domain.

    Raises:
        ValueError: An identifier contains characters outside the archive ID convention.
    """
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", person_id):
        raise ValueError("Person links require lowercase ASCII IDs with digits or hyphens")
    return f"person-{person_id}"


def mermaid_source(topology: Topology) -> str:
    """
    Preserve all independent identities, source edges and evidence qualifications.

    Args:
        topology (Topology): Validated complete archive with no filtered identities.

    Returns:
        str: Deterministic flowchart source with links to the accompanying person register.
    """
    people = sorted(topology.people, key=lambda person: person.id)
    households = sorted(topology.households, key=lambda group: group.id)
    aliases = {person.id: f"p{index}" for index, person in enumerate(people)}
    aliases.update({group.id: f"h{index}" for index, group in enumerate(households)})
    lines = [
        "flowchart BT",
        "  %% Every registered identity is declared, including isolated research leads.",
        "  classDef documented fill:#E8F4EF,stroke:#6DAD98,color:#182C44",
        "  classDef transcribed fill:#E5EEF8,stroke:#6B8CB0,color:#182C44",
        "  classDef reported fill:#FFF3DB,stroke:#C79A4D,color:#182C44",
        "  classDef unresolved fill:#EDF1F6,stroke:#98AAC0,color:#182C44,stroke-dasharray:4 3",
        "  classDef junction fill:#875AB5,stroke:#875AB5,color:#FFFFFF",
    ]
    styles = {
        "documented": "documented",
        "tree-anchor": "documented",
        "transcription-supported": "transcribed",
        "record-named": "transcribed",
        "family-reported": "reported",
        "unresolved": "unresolved",
    }
    for person in people:
        label = html.escape(person.name, quote=True).replace("\n", " ")
        lines.append(f'  {aliases[person.id]}["{label}"]:::{styles[person.status]}')
        lines.append(f'  click {aliases[person.id]} href "people.md#{person_anchor(person.id)}" "Sources and relationships"')
    for group in households:
        lines.append(f'  {aliases[group.id]}((" ")):::junction')
        for member in group.members:
            lines.append(f"  {aliases[member]} --- {aliases[group.id]}")
    for link in topology.lineage:
        connector = "-.->" if link.status in {"unresolved", "family-reported"} else "-->"
        lines.append(f'  {aliases[link.ancestor]} {connector}|"ancestry layout"| {aliases[link.child]}')
    for claim in topology.relationships:
        relation = claim.relationship
        connector = "-.->" if relation.status in {"unresolved", "family-reported"} else "-->"
        label = html.escape(relation.kind, quote=True)
        lines.append(f'  {aliases[relation.a]} {connector}|"{label}"| {aliases[relation.b]}')
    return "\n".join(lines) + "\n"
