"""
Render paginated relationship statements without guessing missing generations.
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

from kinship.relationships import RelationshipRow
from kinship.tools.plot_labels import check_labels, save_figure

ROWS_PER_PAGE = 6


def render_relatives(rows: Sequence[RelationshipRow], names: Mapping[str, str], selected: frozenset[str], destination: Path) -> None:
    """
    Write readable relationship pages, a complete index and an evidence receipt.

    Args:
        rows (Sequence[RelationshipRow]): Validated statements in deterministic display order.
        names (Mapping[str, str]): Complete identity labels.
        selected (frozenset[str]): Newly registered family identities covered by this view.
        destination (Path): Owned study directory for generated files.

    Returns:
        None: Writes PNG, SVG, Markdown and JSON outputs; closes each owned figure.

    Raises:
        AssertionError: Label validation detects an overlap in a generated page.
        OSError: An output cannot be written.
    """
    destination.mkdir(parents=True, exist_ok=True)
    logging.info("Rendering %d relationship rows for %d selected identities", len(rows), len(selected))
    pages: list[dict[str, object]] = []
    index = [
        "# Current relatives and descendant relationships",
        "",
        "Every row preserves a source statement. Grandchildren, stepchildren and listed companions retain their own relationship types; missing parents are not invented.",
        "",
        "[Family-confirmed names and open links](../../pkg/kinship-data/src/kinship_data/research/current-relatives.md) | [All research profiles](../../pkg/kinship-data/src/kinship_data/research/README.md) | [Source register](../../pkg/kinship-data/src/kinship_data/sources/README.md)",
        "",
        f"{len(selected)} registered identities and {len(rows)} relationship rows are retained here. Source-era survivors are not assumed to be living today. Some first-name-only records may eventually resolve to the same person.",
        "",
        "## Relationship pages",
        "",
        "| Page | Statements | Images |",
        "| --- | --- | --- |",
    ]
    for start in range(0, len(rows), ROWS_PER_PAGE):
        page = start // ROWS_PER_PAGE + 1
        selected_rows = rows[start : start + ROWS_PER_PAGE]
        stem = f"relationships-{page:03d}"
        fig, ax = plt.subplots(figsize=(12, 8.5), facecolor="#F7F9FC")
        try:
            ax.set(xlim=(0, 12), ylim=(0, 8.5))
            ax.axis("off")
            fig.text(0.04, 0.95, f"Family relationships | {page}", fontsize=21, color="#183049", weight="bold")
            fig.text(0.04, 0.902, "Who is linked, and what relationship does the evidence actually state?", fontsize=11, color="#41546A")
            for offset, row in enumerate(selected_rows):
                y = 7.0 - offset * 1.08
                status = row.relation.status if row.relation else "unresolved"
                wording = row.relation.wording if row.relation else "No recorded relationship"
                sources = row.relation.sources if row.relation else ()
                color = "#A87634" if status in {"unresolved", "family-reported"} else "#227D6A"
                for x, label in ((2.0, row.left), (10.0, row.right)):
                    ax.add_patch(
                        FancyBboxPatch((x - 1.72, y - 0.36), 3.44, 0.72, boxstyle="round,pad=.04", facecolor="white", edgecolor=color)
                    )
                    ax.text(x, y, textwrap.fill(label, 27), ha="center", va="center", fontsize=10, color="#183049")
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
                0.037,
                "Arrows follow the recorded wording. A listed companion is not an inferred spouse or parent.",
                fontsize=9,
                color="#41546A",
            )
            fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.05)
            check_labels(fig)
            for extension in ("png", "svg"):
                save_figure(fig, destination / f"{stem}.{extension}")
        finally:
            plt.close(fig)
        pages.append({"page": page, "stem": stem, "start": start, "count": len(selected_rows)})
        index.append(f"| {page} | {start + 1}-{start + len(selected_rows)} | [PNG]({stem}.png) / [SVG]({stem}.svg) |")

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
    (destination / "README.md").write_text("\n".join(index))
    statements = [asdict(row) for row in rows]
    digest = hashlib.sha256(json.dumps(statements, sort_keys=True).encode()).hexdigest()
    receipt = {"statement_sha256": digest, "selected_people": sorted(selected), "rows": statements, "pages": pages}
    (destination / "relationships.json").write_text(json.dumps(receipt, indent=2) + "\n")
    logging.info("Rendered %d relationship pages with complete statement and identity indexes", len(pages))
