"""
Plot dated press, property, civil and business evidence without promoting leads.
"""

from __future__ import annotations

import hashlib
import json
import logging
import textwrap
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from kinship.analysis.geography import HistoricalRecord
from kinship.graph.topology import load_topology
from kinship.presentation.documents.contents import with_contents
from kinship.presentation.labels import check_labels, save_figure
from kinship.research.inventory import source_urls
from kinship.storage.paths import data_root, repository_root
from kinship.storage.schema import Codec

COLORS = {"press": "#4668A2", "land": "#227D6A", "business": "#665987", "census": "#73879B", "civil": "#986623", "memoir": "#AD7952"}


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Write one dated record plot with a complete sourced evidence table.

    Args:
        root (Path | None): Source workspace, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after references, labels and complete record coverage are checked.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "historical-records"
    root = repository_root(root)
    archive = data_root(root)
    source = archive / "research/historical-records.json"
    records = Codec(tuple[HistoricalRecord, ...]).read(source)
    names = {person.id: person.name for person in load_topology(archive).people}
    citations = source_urls(archive)
    assert len({record.id for record in records}) == len(records)
    for record in records:
        assert set(record.people) <= names.keys() and set(record.sources) <= citations.keys()
    ordered = sorted(records, key=lambda record: (-record.year, record.id))
    logging.info("Plotting %d retained historical documents and accounts", len(ordered))
    destination = root / "studies/press-and-land"
    destination.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(17, 2.8 + len(ordered) * 0.65), facecolor="#F7F9FC")
    ax.set_facecolor("#F7F9FC")
    lower, upper = min(record.year for record in records) - 7, max(record.year for record in records) + 7
    ax.set(xlim=(lower, upper), ylim=(len(ordered) - 0.5, -0.5), yticks=[])
    ax.set_xticks(list(range(((lower + 24) // 25) * 25, upper + 1, 25)))
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", alpha=0.18)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", labelsize=11)
    ax.set_xlabel("Year of the record or reported event", fontsize=11)
    for index, record in enumerate(ordered):
        if index % 2 == 0:
            ax.axhspan(index - 0.48, index + 0.48, color="#E9EEF3", zorder=0)
        ax.scatter([record.year], [index], s=65, color=COLORS[record.category], zorder=4)
        ax.text(
            -0.035,
            index,
            "\n".join(textwrap.wrap(f"{record.date} | {record.title}", 65)) + f"\n{record.category.title()} | {', '.join(record.sources)}",
            transform=ax.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=10.5,
            color="#183049",
            linespacing=1.25,
        )
    fig.text(0.045, 0.98, "Historical documents, work and property", fontsize=22, weight="bold", color="#183049", va="top")
    fig.text(
        0.045,
        0.955,
        "What do the retained press, business, land and civil records actually document?",
        fontsize=12,
        color="#41546A",
        va="top",
    )
    fig.legend(
        handles=[Line2D([], [], marker="o", linestyle="none", color=color, label=category.title()) for category, color in COLORS.items()],
        ncol=6,
        frameon=False,
        loc="upper left",
        bbox_to_anchor=(0.04, 0.935),
        fontsize=10,
    )
    fig.text(
        0.045,
        0.022,
        "Index entries, compiled accounts and candidate identities remain qualified in the evidence table.\nA census home value is not a sale price; a recorded $0 consideration does not establish market value.",
        fontsize=10,
        color="#41546A",
    )
    fig.subplots_adjust(left=0.55, right=0.97, top=0.89, bottom=0.075)
    check_labels(fig)
    for extension in ("svg", "png"):
        save_figure(fig, destination / f"historical-records.{extension}", dpi=240)
    plt.close(fig)
    receipt = {
        "records": [record.id for record in ordered],
        "people": sorted({person for record in records for person in record.people}),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "png_dpi": 240,
    }
    (destination / "coverage.json").write_text(json.dumps(receipt, indent=2) + "\n")
    lines = [
        "# Historical documents, work and property",
        "",
        "What do the retained press, business, land and civil records actually document?",
        "",
        "[![Historical record timeline](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/press-and-land/historical-records.png)](historical-records.svg)",
        "",
        f"Read {len(records)} retained documents across time, from press accounts and business listings to land and civil records. These observations are a starting record of the family's activities; court and transaction searches remain open.[^records]",
        "",
        "Official Orleans County index and assessment entries were located for the historical Misso property. The underlying deed images remain unavailable anonymously. The index reference 862/1469 and assessment references 862/1475 and 863/705 remain distinct, unresolved observations. No 2020 act is attributed to Roger after his 2018 death, and current owners or occupants are not cataloged.",
        "",
        "The property, Fackler and work reviews retain the identity and ownership questions behind these entries.[^reviews]",
        "",
        "| Date | Record | People | Sources | Evidence and limits |",
        "| --- | --- | --- | --- | --- |",
    ]
    for record in ordered:
        links = ", ".join(f"[{source}]({citations[source]})" for source in record.sources if citations[source]) or ", ".join(record.sources)
        title = record.title.replace("$", "\\$")
        note = record.note.replace("$", "\\$")
        lines.append(f"| {record.date} | {title} | {', '.join(names[person] for person in record.people)} | {links} | {note} |")
    lines += [
        "",
        "Regenerate with `poetry run kinship-study records`.",
        "",
        "[^records]: [Reviewed record register](../../pkg/kinship-data/src/kinship_data/research/historical-records.json) and [coverage](coverage.json).",
        "[^reviews]: [Property evidence](../../pkg/kinship-data/src/kinship_data/research/property-records.md), [Fackler identities](../../pkg/kinship-data/src/kinship_data/research/fackler-evidence.md) and [work and service](../../pkg/kinship-data/src/kinship_data/research/work-and-service.md).",
        "",
    ]
    (destination / "README.md").write_text(with_contents("\n".join(lines)))
    logging.info("Wrote one plot and a %d-record evidence table", len(records))
    return 0
