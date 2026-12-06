"""
Render every relationship statement on one complete, zoomable canvas.
"""

from __future__ import annotations

import hashlib
import json
import logging
import textwrap
from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
from attrs import asdict
from matplotlib.patches import FancyBboxPatch

from kinship.graph.relationships import RelationshipRow
from kinship.presentation.documents.contents import with_contents
from kinship.presentation.labels import NODE_FONT_SIZE, check_labels, save_figure


def render_relatives(rows: Sequence[RelationshipRow], names: Mapping[str, str], selected: frozenset[str], destination: Path) -> None:
    """
    Write one complete relationship plot, its index and evidence receipt.

    Args:
        rows (Sequence[RelationshipRow]): Validated statements in deterministic display order.
        names (Mapping[str, str]): Complete identity labels.
        selected (frozenset[str]): Newly registered family identities covered by this view.
        destination (Path): Owned study directory for generated files.

    Returns:
        None: Writes PNG, SVG, Markdown and JSON outputs; closes each owned figure.

    Raises:
        AssertionError: Label validation detects an overlap in the complete plot.
        OSError: An output cannot be written.
    """
    destination.mkdir(parents=True, exist_ok=True)
    logging.info("Rendering %d relationship rows for %d selected identities", len(rows), len(selected))
    index = [
        "# Current relatives and descendant relationships",
        "",
        "Every row preserves a source statement. Grandchildren, stepchildren and listed companions retain their own relationship types; missing parents are not invented.",
        "",
        "[Family-confirmed names and open links](../../pkg/kinship-data/src/kinship_data/research/current-relatives.md) | [All research profiles](../../pkg/kinship-data/src/kinship_data/research/README.md) | [Source register](../../pkg/kinship-data/src/kinship_data/sources/README.md)",
        "",
        f"{len(selected)} registered identities and {len(rows)} relationship rows are retained here. Source-era survivors are not assumed to be living today. Some first-name-only records may eventually resolve to the same person.",
        "",
        "## Complete relationship plot",
        "",
        "[PNG](relationships.png) | [Zoomable SVG](relationships.svg)",
    ]
    if not rows:
        raise ValueError("A relationship study requires recorded statements")
    body_height = max(2.0, len(rows) * 1.08)
    height = body_height + 2.2
    fig, ax = plt.subplots(figsize=(12, height), facecolor="#F7F9FC")
    try:
        ax.set(xlim=(0, 12), ylim=(0, body_height))
        ax.axis("off")
        fig.text(0.04, 1 - 0.42 / height, "Complete family relationships", fontsize=21, color="#183049", weight="bold")
        fig.text(
            0.04, 1 - 0.83 / height, "Who is linked, and what relationship does the evidence actually state?", fontsize=11, color="#41546A"
        )
        for offset, row in enumerate(rows):
            y = body_height - 0.55 - offset * 1.08
            status = row.relation.status if row.relation else "unresolved"
            wording = row.relation.wording if row.relation else "No recorded relationship"
            sources = row.relation.sources if row.relation else ()
            color = "#A87634" if status in {"unresolved", "family-reported"} else "#227D6A"
            for x, label in ((2.0, row.left), (10.0, row.right)):
                ax.add_patch(FancyBboxPatch((x - 1.72, y - 0.36), 3.44, 0.72, boxstyle="round,pad=.04", facecolor="white", edgecolor=color))
                ax.text(x, y, textwrap.fill(label, 27), ha="center", va="center", fontsize=NODE_FONT_SIZE, color="#183049")
            ax.annotate(
                "",
                xy=(8.18, y),
                xytext=(3.82, y),
                arrowprops={"arrowstyle": "->", "color": color, "linestyle": "--" if status == "unresolved" else "-"},
            )
            ax.text(6, y + 0.25, textwrap.fill(wording, 27), ha="center", va="bottom", fontsize=9, color="#41546A")
            evidence = status + (" | " + ", ".join(sources) if sources else "")
            ax.text(6, y - 0.17, textwrap.fill(evidence, 29), ha="center", va="top", fontsize=8, color="#41546A")
        fig.text(
            0.04,
            0.4 / height,
            "Arrows follow the recorded wording. A listed companion is not an inferred spouse or parent.",
            fontsize=9,
            color="#41546A",
        )
        fig.subplots_adjust(left=0.01, right=0.99, top=1 - 1.2 / height, bottom=1 / height)
        check_labels(fig)
        for extension in ("png", "svg"):
            save_figure(fig, destination / f"relationships.{extension}")
    finally:
        plt.close(fig)

    index.extend(["", "## Complete statement register", "", "| Subject | Relationship | Object | Evidence |", "| --- | --- | --- | --- |"])
    for row in rows:
        if row.relation:
            index.append(
                f"| {row.left} | {row.relation.wording} | {row.right} | {row.relation.status}; {', '.join(row.relation.sources)} |"
            )
        else:
            index.append(f"| {row.left} | No recorded relationship | {row.right} | unresolved |")
    index.extend(["", "## Identity index", "", "| Identity | Name |", "| --- | --- |"])
    index.extend(f"| `{key}` | {names[key]} |" for key in sorted(selected, key=lambda key: (names[key].casefold(), key)))
    index.extend(["", "Regenerate with `poetry run kinship-study network`. [Machine-readable statement receipt](relationships.json).", ""])
    (destination / "README.md").write_text(with_contents("\n".join(index)))
    statements = [asdict(row) for row in rows]
    digest = hashlib.sha256(json.dumps(statements, sort_keys=True).encode()).hexdigest()
    receipt = {
        "statement_sha256": digest,
        "selected_people": sorted(selected),
        "rows": statements,
        "plot": {"stem": "relationships", "count": len(rows)},
    }
    (destination / "relationships.json").write_text(json.dumps(receipt, indent=2) + "\n")
    for extension in ("png", "svg"):
        for previous in destination.glob(f"relationships-[0-9][0-9][0-9].{extension}"):
            previous.unlink()
    logging.info("Rendered one plot retaining all %d relationship rows", len(rows))
