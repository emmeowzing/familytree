"""Regenerate country counts and the expandable kinship network."""

from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

from kinship.analysis.geography import birthplace_coverage, load_geography
from kinship.graph.chronology import DEFAULT_TIME_BAND_YEARS
from kinship.graph.layers import DEFAULT_GENERATION_LENIENCE
from kinship.graph.relationships import relationship_rows
from kinship.graph.topology import load_topology
from kinship.presentation.documents.contents import with_contents
from kinship.presentation.labels import check_labels
from kinship.presentation.network.render import render_complete_kinship
from kinship.presentation.plots.relatives import render_relatives
from kinship.research.inventory import profiles
from kinship.storage.paths import data_root, repository_root


def main(
    root: Path | None = None,
    debug: bool = False,
    generation_lenience: int = DEFAULT_GENERATION_LENIENCE,
    layout_mode: str = "chronological",
    time_band_years: int = DEFAULT_TIME_BAND_YEARS,
) -> int:
    """
    Run render studies in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.
        generation_lenience (int): Extra display rows allowed within each generation.
        layout_mode (str): Household chronology, or the retained generation layout.
        time_band_years (int): Calendar band size for chronological placement.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    matplotlib.use("Agg")
    matplotlib.rcParams.update({"svg.hashsalt": "family-history", "svg.fonttype": "none"})

    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Rendering birthplace counts and kinship overview")

    base = repository_root(root)
    archive = data_root(base)
    topology = load_topology(archive)
    study = base / "studies"
    country = study / "country-density"
    country.mkdir(parents=True, exist_ok=True)
    coverage = birthplace_coverage(topology, load_geography(archive), profiles(archive))
    labels = {"unknown": "No reviewed birthplace", "restricted": "Name-only / restricted", "conflicting": "Conflicting countries"}
    categories = {
        person: (country + (" (candidate)" if status == "candidate" else "")) if country else labels[status]
        for person, (country, status) in coverage.items()
    }
    countries = sorted(set(categories.values()), key=lambda country: (country in labels.values(), country))
    branches = {
        "maternal-misso-paolini": ("Maternal", "#197B68"),
        "paternal-doyle": ("Paternal", "#405C8C"),
        "other": ("Other / shared", "#665987"),
    }
    counts = Counter((categories[person.id], person.branch if person.branch in branches else "other") for person in topology.people)
    fig, ax = plt.subplots(figsize=(12, 3 + len(countries) * 0.48), facecolor="#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    left = [0] * len(countries)
    for branch, (label, color) in branches.items():
        values = [counts[country, branch] for country in countries]
        ax.barh(countries, values, left=left, color=color, label=label, height=0.50)
        left = [a + b for a, b in zip(left, values)]
    for y, count in enumerate(left):
        ax.text(count + 0.5, y, str(count), va="center", color="#172841", weight="bold", fontsize=11)
    assert sum(left) == len(topology.people)
    ax.set_xlim(0, max(left) + 8)
    ax.invert_yaxis()
    ax.set_xlabel("Independent identities, counted once")
    ax.tick_params(length=0, labelsize=11)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", alpha=0.21)
    ax.set_axisbelow(True)
    fig.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.08, 0.84), ncol=3)
    fig.text(0.08, 0.97, "Recorded family birthplaces and coverage", fontsize=19, weight="bold", va="top", color="#172841")
    fig.text(
        0.08, 0.90, "Which birth countries are supported, and whose birthplace remains unknown?", fontsize=11, va="top", color="#526178"
    )
    fig.text(
        0.08,
        0.035,
        "Record counts, not ancestry percentages. Candidate identities remain separate; residence never supplies a birthplace.",
        fontsize=9,
        color="#526178",
    )
    fig.subplots_adjust(left=0.28, right=0.95, top=0.74, bottom=0.18)
    check_labels(fig)
    for extension in ("png", "svg"):
        path = country / f"country-density.{extension}"
        fig.savefig(path, dpi=240, metadata={"Date": None} if extension == "svg" else {})
        if extension == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)
    (country / "coverage.json").write_text(
        json.dumps({person: {"country": value[0], "status": value[1]} for person, value in coverage.items()}, indent=2) + "\n"
    )
    rows = [
        "# Birthplace evidence and coverage",
        "",
        "Which birth countries are supported, and whose birthplace remains unknown?",
        "",
        "[![Birthplace coverage](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/country-density/country-density.png)](country-density.svg)",
        "",
        f"All {len(topology.people)} people appear exactly once. The chart separates supported and candidate birthplaces, conflicting countries, unknown birthplaces and name-only records. Repeated census or book observations do not add people. These are record counts, not ethnicity or ancestry percentages.[^birthplaces]",
        "",
        "[Explore the world map](../world-map/README.md)",
        "",
        "| Category | People |",
        "| --- | --- |",
    ]
    rows.extend(f"| {label} | {count} |" for label, count in zip(countries, left))
    rows.extend(
        [
            "",
            "[^birthplaces]: [Per-person coverage](coverage.json), [reviewed place evidence](../../pkg/kinship-data/src/kinship_data/research/geography/locations.json) and [original birthplace transcription](../../pkg/kinship-data/src/kinship_data/studies/country-density/birthplaces.csv).",
        ]
    )
    (country / "README.md").write_text(with_contents("\n".join(rows) + "\n"))

    network = study / "kinship-network"
    network.mkdir(parents=True, exist_ok=True)
    render_complete_kinship(topology, network, archive, generation_lenience, layout_mode, time_band_years)
    names = {person.id: person.name for person in topology.people}
    statements = tuple(claim.relationship for claim in topology.relationships)
    selected = frozenset(names)
    rows = relationship_rows(names, statements, selected)
    render_relatives(rows, names, selected, study / "current-relatives")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
