"""
Annotate a complete research tree while preserving its source evidence and identities.
"""

from __future__ import annotations

from collections.abc import Mapping

import networkx as nx

from kinship.analysis.evidence import ResearchEvidence

__all__ = ["research_graph", "mark_research_lines", "research_register"]


def research_graph(graph: nx.MultiDiGraph, evidence: ResearchEvidence) -> nx.MultiDiGraph:
    """
    Add visible evidence qualifications to a new full-tree projection.

    Args:
        graph (nx.MultiDiGraph): Original evidence graph, unchanged.
        evidence (ResearchEvidence): Person and statement reviews for this graph.

    Returns:
        nx.MultiDiGraph: All original nodes and edges, with additional display metadata.
    """
    result = graph.copy()
    for person, review in evidence.people.items():
        row = result.nodes[person]
        row["source_label"] = row["label"]
        row["research_flag"] = bool(review.reasons)
        row["research_reasons"] = "; ".join(review.reasons)
        row["profile_sources"] = ",".join(review.sources)
        detail = " / ".join(review.reasons) if review.reasons else review.status.replace("-", " ")
        row["label"] = f"{row['label']}\n{detail}"
    for _, _, key, row in result.edges(keys=True, data=True):
        review = evidence.statements.get(key)
        row["research_flag"] = review is not None and bool(review.reasons)
        row["research_reasons"] = "; ".join(review.reasons) if review is not None else ""
    return result


def mark_research_lines(display: nx.MultiDiGraph, evidence: ResearchEvidence, source_paths: Mapping[str, tuple[str, ...]]) -> None:
    """
    Mark routed lines using all contributing claims and retained ancestry paths.

    Args:
        display (nx.MultiDiGraph): Owned drawing projection to annotate after bundling.
        evidence (ResearchEvidence): Original statement-level limitations.
        source_paths (Mapping[str, tuple[str, ...]]): Retained paths used instead of drawing duplicate claims.

    Returns:
        None: Changes drawing flags only; evidence status and geometry stay intact.
    """
    # A suppressed duplicate may carry weaker evidence than the drawn path.
    # Highlight that path too, while retaining each original status in the register.
    flagged = {key for key, review in evidence.statements.items() if review.reasons}
    pending = list(flagged)
    while pending:
        for key in source_paths.get(pending.pop(), ()):
            if key not in flagged:
                flagged.add(key)
                pending.append(key)
    for _, _, _, edge in display.edges(keys=True, data=True):
        sources = edge.get("source_keys", [])
        edge["research_flag"] = bool(flagged.intersection(sources))


def research_register(graph: nx.MultiDiGraph, evidence: ResearchEvidence) -> str:
    """
    Render a complete, source-bound table of highlighted people and statements.

    Args:
        graph (nx.MultiDiGraph): Original evidence graph with unmodified source labels.
        evidence (ResearchEvidence): Reviews computed from retained records.

    Returns:
        str: Markdown with exact statuses, reasons, citations and source selectors.
    """
    lines = [
        "# Unconfirmed and citation-limited research",
        "",
        "Which retained identities and relationships still need independent corroboration?",
        "",
        "[Open the expanded research tree](kinship-unconfirmed.svg) | [All three family views](README.md)",
        "",
        "This view admits every registered person and relationship, including disconnected candidates, family reports and single-source leads. "
        "Amber dashed cards flag unresolved, family-reported, record-named or name-only identities, or profiles with fewer than two distinct citations. "
        "Amber dashed relationship lines flag unresolved or family-reported claims, or claims with fewer than two citations. "
        "Other people and claims provide recorded context; they are not certified as corroborated. "
        "Citation IDs count records, not independent confirmations, and evidence about one fact does not confirm every other fact about a person.",
        "",
        "The full graph retains original relationship wording, statuses and source IDs. "
        "A possible-same-person link never merges identities. No missing parent, date or marriage is supplied, "
        "and approved name-only limits for current relatives still apply. Household connectors and repeated-person lines are drawing context.",
        "",
        "## People needing review",
        "",
        "Person citation counts below use the reviewed profile's sources only, not citations borrowed from relatives or relationship statements.",
        "",
        "| Person | Original status | Reason for highlight | Profile sources |",
        "| --- | --- | --- | --- |",
    ]
    for person, review in evidence.people.items():
        if review.reasons:
            label = str(graph.nodes[person]["label"]).replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| {label} (`{person}`) | {review.status} | {'; '.join(review.reasons)} | {', '.join(review.sources) or 'None'} |"
            )
    lines.extend(
        [
            "",
            "## Relationship and lineage statements needing review",
            "",
            "Each row keeps its own evidence status even when the drawing shares a line with another statement.",
            "",
            "| From | To | Recorded claim | Original status | Reason for highlight | Sources | Source selector |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for left, right, key, row in graph.edges(keys=True, data=True):
        review = evidence.statements.get(key)
        if review is not None and review.reasons:
            cells = [
                graph.nodes[left]["label"],
                graph.nodes[right]["label"],
                row["label"] or row["kind"],
                review.status,
                "; ".join(review.reasons),
                ", ".join(review.sources) or "None",
                key,
            ]
            lines.append("| " + " | ".join(str(cell).replace("|", "\\|").replace("\n", " ") for cell in cells) + " |")
    lines.extend(
        [
            "",
            "[Source register](../../pkg/kinship-data/src/kinship_data/sources/README.md) | [Coverage receipt](kinship-unconfirmed-coverage.json)",
            "",
        ]
    )
    return "\n".join(lines)
