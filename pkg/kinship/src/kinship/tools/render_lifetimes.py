"""Build a companion chronological chart without inferring unknown endpoints."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from kinship.history import Lifespan
from kinship.paths import data_root, repository_root
from kinship.research import CONVERTER, inventory
from kinship.tools.plot_labels import NODE_FONT_SIZE, check_labels, save_figure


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
    logging.info("Rendering paginated lifetime records")
    OUT = ROOT / "studies" / "lifetimes"
    OUT.mkdir(parents=True, exist_ok=True)
    data = CONVERTER.structure(json.loads((archive / "studies/lifetimes/lifespans.json").read_text()), dict[str, Lifespan])
    sources = set(re.findall(r"^\| (S\d+) \|", (archive / "sources" / "README.md").read_text(), re.M))
    people = {person.id: {"label": person.name, "branch": person.branch} for person in inventory(archive)}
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
        if a.birth_year is None or a.death_year is None:
            return "partial"
        return "estimated" if (a.estimated_birth or a.estimated_death) else "complete"

    def order(k):
        if not spans[k]:
            return (True, 0, people[k]["label"])
        return (False, spans[k][0], people[k]["label"])

    # Keep one fixed calendar scale on every page; pagination never drops undated people.
    first = min(span[0] for span in spans.values() if span)
    last = max(span[1] for span in spans.values() if span)
    lo, hi = (first // 10) * 10, ((last // 10) + 1) * 10
    pages = []
    covered = []
    for branch, (title, edge, fill) in branches.items():
        ids = sorted((key for key, person in people.items() if person["branch"] == branch), key=order)
        for offset in range(0, len(ids), 16):
            selected = ids[offset : offset + 16]
            page = len(pages) + 1
            covered.extend(selected)
            height = max(4.5, len(selected) * 0.42 + 2.5)
            fig, ax = plt.subplots(figsize=(11.5, height), facecolor="#F7F9FC")
            ax.set_facecolor("#F7F9FC")
            ax.set(xlim=(lo, hi), ylim=(len(selected) - 0.5, -0.5), xlabel="Calendar year")
            ax.set_yticks(range(len(selected)), [people[key]["label"] for key in selected], fontsize=NODE_FONT_SIZE)
            ax.set_xticks(range(lo, hi + 1, 40))
            ax.tick_params(length=0, pad=8, labelcolor="#41546A")
            ax.spines[:].set_visible(False)
            ax.grid(axis="x", color="#DCE5EF", linewidth=0.8)
            ax.set_axisbelow(True)
            for y, key in enumerate(selected):
                span = spans[key]
                if span is None:
                    ax.text(lo + 3, y, "No dates recorded", va="center", fontsize=NODE_FONT_SIZE, color="#657386")
                    continue
                start, end = span
                state = kind(key)
                if start == end:
                    ax.scatter([start], [y], s=28, facecolor="white", edgecolor=edge, zorder=3)
                else:
                    ax.add_patch(
                        Rectangle(
                            (start, y - 0.22),
                            end - start,
                            0.44,
                            linewidth=1.2,
                            linestyle="--" if state == "partial" else "-",
                            facecolor=fill if state != "partial" else "#F7F9FC",
                            edgecolor=edge,
                            hatch="///" if state == "estimated" else None,
                            zorder=3,
                        )
                    )
            fig.text(0.055, 1 - 0.4 / height, f"Family lifetimes: {title.lower()} records", fontsize=21, weight="bold", color="#183049")
            fig.text(0.055, 1 - 0.82 / height, "Which recorded lives and dated observations overlap in time?", fontsize=11, color="#41546A")
            fig.text(
                0.055,
                0.47 / height,
                f"Page {page}   |   Filled: both endpoints   |   Hatched: estimated endpoint   |   Dashed: known portion only",
                fontsize=9,
                color="#41546A",
            )
            fig.text(
                0.055,
                0.19 / height,
                "Open circle: one recorded year. Missing endpoints are never extended to the present. All pages share the same year scale.",
                fontsize=9,
                color="#41546A",
            )
            fig.subplots_adjust(left=0.29, right=0.96, top=1 - 1.18 / height, bottom=1.26 / height)
            check_labels(fig)
            stem = "family-lifetimes" + (f"-{page:02d}" if page > 1 else "")
            for ext in ("png", "svg"):
                save_figure(fig, OUT / f"{stem}.{ext}")
            plt.close(fig)
            pages.append({"stem": stem, "branch": title, "people": selected})
    assert set(covered) == set(people) and len(covered) == len(people)
    (OUT / "pages.json").write_text(json.dumps(pages, indent=2) + "\n")
    links = "../../pkg/kinship-data/src/kinship_data"
    readme = [
        "# Family lifetimes by calendar year",
        "",
        f"[Large PNG](family-lifetimes.png) | [Zoomable SVG](family-lifetimes.svg) | [Dates and source IDs]({links}/studies/lifetimes/lifespans.json) | [Source register]({links}/sources/README.md)",
        "",
        "Which recorded lives and dated observations overlap in time?",
        "",
        f"All {len(people)} independently registered people and unresolved identities appear exactly once on {len(pages)} pages, including those without dates. Maternal, paternal, subject and unlinked research records have separate groups. Time runs left to right on the same year scale on every page. An unlinked identity is not an additional confirmed relative.",
        "",
        "- **Filled box:** birth to death where both years are supported. Hatching flags an approximate endpoint.",
        "- **Dashed box:** only the record-supported portion of a life. An uncertain endpoint is not a birth or death year.",
        "- **Open circle:** one recorded year, including birth and death within the same calendar year.",
        "- **No dates recorded:** the identity is retained without an invented lifespan.",
        "",
        "Census-derived years are estimates. No box extends to the present by default, and being named as having predeceased someone does not establish a death year. Family-approved names do not authorize unpublished birth dates.",
        "",
        "Regenerate from the data package: `poetry run kinship-study lifetimes`.",
        "",
        "## All pages",
        "",
        "| Page | Records | Figure |",
        "| --- | --- | --- |",
    ]
    readme.extend(
        f"| {number} | {page['branch']}: {len(page['people'])} identities | [PNG]({page['stem']}.png) / [SVG]({page['stem']}.svg) |"
        for number, page in enumerate(pages, 1)
    )
    readme.extend(["", "[The page manifest](pages.json) preserves person IDs for independent coverage checks.", ""])
    (OUT / "README.md").write_text("\n".join(readme))
    logging.info(
        "Rendered %d people on %d lifetime pages; %d dated lanes", len(people), len(pages), sum(v is not None for v in spans.values())
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
