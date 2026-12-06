"""Build a companion chronological chart without inferring unknown endpoints."""

from __future__ import annotations

import json
import logging
import re
import textwrap
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from kinship.analysis.history import Lifespan
from kinship.presentation.documents.contents import with_contents
from kinship.presentation.labels import NODE_FONT_SIZE, check_labels, save_figure
from kinship.research.inventory import inventory
from kinship.research.lifetimes import coverage_rows
from kinship.storage.paths import data_root, repository_root
from kinship.storage.serialization import CONVERTER


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run render lifetimes in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "family-lifetimes"
    matplotlib.rcParams["svg.fonttype"] = "none"

    ROOT = repository_root(root)
    archive = data_root(ROOT)
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Rendering all lifetime records on one calendar")
    OUT = ROOT / "studies" / "lifetimes"
    OUT.mkdir(parents=True, exist_ok=True)
    data = CONVERTER.structure(json.loads((archive / "studies/lifetimes/lifespans.json").read_text()), dict[str, Lifespan])
    sources = set(re.findall(r"^\| (S\d+) \|", (archive / "sources" / "README.md").read_text(), re.M))
    people = {person.id: {"label": person.name, "branch": person.branch} for person in inventory(archive)}
    rows = {row.person_id: row for row in coverage_rows(archive)}
    counts = {status: sum(row.status == status for row in rows.values()) for status in sorted({row.status for row in rows.values()})}
    assert set(people) == set(data), (set(people) - set(data), set(data) - set(people))

    branches = {
        "maternal-misso-paolini": ("Maternal", "#227D6A", "#BAE8D9"),
        "paternal-doyle": ("Paternal", "#4668A2", "#CEDAF1"),
        "both": ("Subject", "#665987", "#E1D5EE"),
        "fackler-leads": ("Unlinked research identities", "#986623", "#F1E4CF"),
    }

    spans = {k: record.bounds(sources) for k, record in data.items()}

    def kind(k):
        a = data[k]
        if a.endpoint("birth") is None or a.endpoint("death") is None:
            return "partial"
        return "estimated" if (a.estimated_birth or a.estimated_death) else "complete"

    def order(k):
        if not spans[k]:
            return (True, 0, people[k]["label"])
        return (False, spans[k][0], people[k]["label"])

    # All identities share one calendar axis; missing dates stay as explicit lanes.
    first = min(span[0] for span in spans.values() if span)
    last = max(span[1] for span in spans.values() if span)
    lo, hi = (first // 10) * 10, ((last // 10) + 1) * 10
    groups = []
    lanes = []
    cursor = 0.0
    for branch, (title, edge, fill) in branches.items():
        ids = sorted((key for key, person in people.items() if person["branch"] == branch), key=order)
        if not ids:
            continue
        groups.append({"branch": title, "people": ids, "position": cursor})
        cursor += 0.65
        for key in ids:
            label = textwrap.fill(people[key]["label"], 43, break_long_words=False, break_on_hyphens=False)
            row_height = max(0.36, (label.count("\n") + 1) * 0.19 + 0.13)
            lanes.append((key, label, cursor + row_height / 2, edge, fill))
            cursor += row_height
        cursor += 0.35

    covered = [lane[0] for lane in lanes]
    assert set(covered) == set(people) and len(covered) == len(people)
    height = cursor + 2.5
    fig, ax = plt.subplots(figsize=(16, height), facecolor="#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    ax.set(xlim=(lo, hi), ylim=(cursor, -0.1), xlabel="Calendar year")
    ax.set_yticks([lane[2] for lane in lanes], [lane[1] for lane in lanes], fontsize=NODE_FONT_SIZE)
    ticks = list(range(lo, hi + 1, 40))
    ax.set_xticks(ticks)
    ax.tick_params(length=0, pad=8, labelcolor="#41546A")
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", color="#DCE5EF", linewidth=0.8)
    ax.set_axisbelow(True)
    for group in groups:
        y = group["position"] + 0.12
        ax.text(-0.03, y, group["branch"], transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=13, weight="bold")
        for tick in ticks:
            ax.text(tick, y, str(tick), ha="center", va="center", fontsize=9, color="#657386")
    for key, label, y, edge, fill in lanes:
        span = spans[key]
        if span is None:
            label = "Name-only scope" if rows[key].status == "scope-limited" else "No supported dates yet"
            ax.text(lo + 3, y, label, va="center", fontsize=NODE_FONT_SIZE, color="#657386")
            continue
        start, end = span
        state = kind(key)
        if start == end:
            ax.scatter([start], [y], s=28, facecolor="white", edgecolor=edge, zorder=3)
        else:
            ax.add_patch(
                Rectangle(
                    (start, y - 0.11),
                    end - start,
                    0.22,
                    linewidth=1.2,
                    linestyle="--" if state == "partial" else "-",
                    facecolor=fill if state != "partial" else "#F7F9FC",
                    edgecolor=edge,
                    hatch="///" if state == "estimated" else None,
                    zorder=3,
                )
            )
        # Mark the actual uncertainty window at each endpoint instead of
        # selecting one of two conflicting dates as the canonical year.
        for interval in (data[key].birth_year_range, data[key].death_year_range):
            if interval is not None:
                ax.add_patch(
                    Rectangle(
                        (interval[0], y - 0.16),
                        interval[1] - interval[0],
                        0.32,
                        facecolor=fill,
                        edgecolor=edge,
                        hatch="////",
                        linewidth=1.0,
                        zorder=4,
                    )
                )
    fig.text(0.045, 1 - 0.35 / height, "Family lifetimes", fontsize=23, weight="bold", color="#183049")
    fig.text(0.045, 1 - 0.77 / height, "Which recorded lives and dated observations overlap in time?", fontsize=12, color="#41546A")
    fig.text(
        0.045,
        1 - 1.04 / height,
        f"{counts.get('both-endpoints', 0)} with both endpoints | {counts.get('partial', 0)} partial | "
        f"{counts.get('undated', 0)} undated | {counts.get('scope-limited', 0)} name-only",
        fontsize=10,
        color="#41546A",
    )
    fig.text(0.045, 0.51 / height, "Filled: both endpoints   |   Hatched: estimated endpoint   |   Dashed: known portion only", fontsize=10)
    fig.text(
        0.045,
        0.22 / height,
        "Hatched end caps: conflicting or bounded years. Open circle: one year. Unknown dates are never extended to the present.",
        fontsize=10,
    )
    fig.subplots_adjust(left=0.36, right=0.96, top=1 - 1.55 / height, bottom=1.25 / height)
    check_labels(fig)
    for ext in ("png", "svg"):
        save_figure(fig, OUT / f"family-lifetimes.{ext}")
    plt.close(fig)
    coverage = {
        "stem": "family-lifetimes",
        "people": covered,
        "groups": groups,
        "year_bounds": [lo, hi],
        "counts": counts,
        "records": CONVERTER.unstructure(tuple(rows.values())),
    }
    (OUT / "coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")
    for obsolete in OUT.iterdir():
        if re.fullmatch(r"family-lifetimes-\d+\.(png|svg)", obsolete.name) or obsolete.name == "pages.json":
            obsolete.unlink()
    links = "../../pkg/kinship-data/src/kinship_data"
    readme = [
        "# Family lifetimes by calendar year",
        "",
        "[Open the full lifetime chart](family-lifetimes.svg) | [Download PNG](family-lifetimes.png)",
        "",
        "Which recorded lives and dated observations overlap in time?",
        "",
        f"All {len(people)} people appear once, including identities without supported dates. Follow their lives left to right on a shared calendar, with separate groups for maternal, paternal, subject and unlinked records. An unlinked candidate remains a candidate.[^dates]",
        "",
        "- **Filled box:** birth to death where both years are supported. Hatching flags an approximate endpoint.",
        "- **Hatched end cap:** the inclusive range of supported years for that endpoint. Conflicting records are not silently reconciled.",
        "- **Dashed box:** only the record-supported portion of a life. An uncertain endpoint is not a birth or death year.",
        "- **Open circle:** one recorded year, including birth and death within the same calendar year.",
        "- **No supported dates yet:** the identity remains visible while endpoint research is incomplete.",
        "- **Name-only scope:** dates have not been researched under the approved privacy boundary.",
        "",
        "Census-derived years are estimates. No box extends to the present by default, and being named as having predeceased someone does not establish a death year. Family-approved names do not authorize unpublished birth dates.",
        "",
        f"Coverage: **{counts.get('both-endpoints', 0)} with both endpoints**, **{counts.get('partial', 0)} partial**, "
        f"**{counts.get('undated', 0)} undated** and **{counts.get('scope-limited', 0)} name-only**. "
        "Both endpoints can still be approximate, conflicting, or attached to a provisional family link.",
        "",
        "The coverage record keeps every person's sources, qualifications and next record to pursue.[^coverage]",
        "",
        "## Every person's retained dates",
        "",
        "| Person | Birth year | Death year | Coverage | Sources and qualifications |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows.values():
        endpoints = [str(value[0]) if value[0] == value[1] else f"{value[0]}-{value[1]}" for value in (row.birth, row.death) if value]
        birth = endpoints[0] if row.birth else "Unknown"
        death = endpoints[-1] if row.death else "Unknown"
        note = f"{', '.join(row.sources)}. {row.note}".strip(". ").replace("|", "\\|").replace("\n", " ")
        readme.append(f"| {row.name} | {birth} | {death} | {row.status} | {note} |")
    readme.extend(
        [
            "",
            "## Maintain these dates",
            "",
            "Regenerate with `poetry run kinship-study lifetimes`. The [lifetime workflow](../../docs/research.md#lifetime-coverage) explains reviewing and recording new dates.",
            "",
            f"[^dates]: [Retained dates and source IDs]({links}/studies/lifetimes/lifespans.json) and [source register]({links}/sources/README.md).",
            "[^coverage]: [Complete per-person coverage and next records](coverage.json).",
            "",
        ]
    )
    (OUT / "README.md").write_text(with_contents("\n".join(readme)))
    logging.info("Rendered one lifetime plot with %d people and %d dated lanes", len(people), sum(v is not None for v in spans.values()))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
