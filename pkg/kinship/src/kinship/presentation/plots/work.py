"""
Render source-bound occupational categories and complete service callouts.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

from kinship.analysis.work import WORK_PATH, load_work, summarize_work
from kinship.domain.people import Profile
from kinship.presentation.documents.contents import with_contents
from kinship.presentation.labels import check_labels, save_figure
from kinship.research.inventory import inventory, source_urls
from kinship.storage.paths import data_root, repository_root
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

COLORS = ("#227D6A", "#4668A2", "#665987", "#AD7952", "#986623", "#73879B", "#AD5276", "#477F89")


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Write a work pie, all observation rows and an explicit coverage receipt.

    Args:
        root (Path | None): Existing source workspace, or the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing validated evidence tables and plot files.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "work-observations"
    root = repository_root(root)
    archive = data_root(root)
    records = load_work(archive)
    profiles = Codec(tuple[Profile, ...]).read(archive / "research/people.json")
    summary = summarize_work(records, profiles)
    names = {person.id: person.name for person in inventory(archive)}
    citations = source_urls(archive)
    destination = root / "studies/work-and-service"
    destination.mkdir(parents=True, exist_ok=True)
    logging.info("Rendering %d work observations for %d identities", len(records), len(names))
    count = sum(value for _, value in summary.categories)

    fig, ax = plt.subplots(figsize=(13, 7), facecolor="#F7F9FC")
    if count:
        wedges, _, _ = ax.pie(
            [value for _, value in summary.categories],
            colors=COLORS,
            startangle=90,
            counterclock=False,
            autopct=lambda percent: f"{percent:.1f}%" if percent >= 4 else "",
            pctdistance=0.73,
            wedgeprops={"edgecolor": "#F7F9FC", "linewidth": 2},
            textprops={"fontsize": 11, "color": "white", "weight": "bold"},
        )
        fig.legend(
            wedges,
            [f"{category}: {value}" for category, value in summary.categories],
            loc="center left",
            bbox_to_anchor=(0.58, 0.49),
            frameon=False,
            fontsize=11,
        )
    else:
        ax.text(0.5, 0.5, "No supported civilian work recorded", ha="center", transform=ax.transAxes)
    ax.set_aspect("equal")
    fig.text(0.045, 0.95, "Recorded work across the family", fontsize=22, weight="bold", color="#183049")
    fig.text(0.045, 0.90, "Which kinds of civilian work are supported by the retained evidence?", fontsize=12, color="#41546A")
    fig.text(
        0.045,
        0.08,
        f"{count} unique person-category pairs across {len(summary.civilian_people)} people. Multiple careers can count in multiple slices.\n"
        f"{len(summary.unrecorded_people)} historical people have no supported civilian-work entry; "
        f"{len(summary.restricted_people)} identities remain outside historical research scope.\n"
        "Military and civic contributions are listed separately. Missing evidence does not mean a person did no work.",
        fontsize=10,
        color="#41546A",
        linespacing=1.5,
    )
    fig.subplots_adjust(left=0.04, right=0.56, bottom=0.19, top=0.83)
    check_labels(fig)
    for extension in ("svg", "png"):
        save_figure(fig, destination / f"occupations.{extension}", dpi=220)
    plt.close(fig)
    receipt = CONVERTER.unstructure(summary)
    receipt.update(
        {"record_ids": [row.id for row in records], "source_sha256": hashlib.sha256((archive / WORK_PATH).read_bytes()).hexdigest()}
    )
    (destination / "coverage.json").write_text(json.dumps(receipt, indent=2) + "\n")

    lines = [
        "# Work and military service",
        "",
        "Which kinds of work and service are supported by the retained evidence?",
        "",
        "[![Recorded occupations](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/work-and-service/occupations.png)](occupations.svg)",
        "",
        f"The pie counts **{count} unique person-category pairs across {len(summary.civilian_people)} people**, "
        "not all people or a single occupation per life. Repeated census observations do not add slices. "
        "A person with several careers contributes once to each supported category. Household work does not imply paid employment; "
        "a named employer without a job title remains in the unknown-role category.",
        "",
        f"The full inventory contains {len(names)} people: {len(summary.unrecorded_people)} historical identities have no supported civilian-work entry "
        f"and {len(summary.restricted_people)} have restricted research scope. "
        "Source-supported service here includes obituaries and official publications; it does not imply a complete personnel file.",
        "",
        "Each entry below preserves its source and uncertainty. Individual postings remain separate from unit history, "
        "and a named employer does not establish ownership.[^methods]",
        "",
    ]
    for kind, title in (
        ("military", "Every retained military-service observation"),
        ("civilian", "Civilian occupations"),
        ("civic", "Public office and community contributions"),
    ):
        lines.extend([f"## {title}", "", "| Person | Date | Role / organization | Evidence | Limits |", "| --- | --- | --- | --- | --- |"])
        for row in sorted((row for row in records if row.kind == kind), key=lambda row: (names[row.person_id], row.date, row.id)):
            links = "".join(f"[^{key}]" for key in row.sources)
            role = row.role + (f"; {row.organization}" if row.organization else "")
            lines.append(
                f"| {names[row.person_id]} | {row.date} | {role.replace('|', '/')} | {row.status}: {links} | {row.note.replace('|', '/')} |"
            )
        lines.append("")
    lines.extend(["## Research coverage", "", "Historical identities without supported civilian work:", ""])
    lines.extend(f"- [{names[key]}](../family-tree/people.md#{key})" for key in summary.unrecorded_people)
    lines.extend(["", "Regenerate with `poetry run kinship-study work`. Query with `poetry run kinship --root . work list`.", ""])
    lines.extend(["## Sources", ""])
    lines.extend(f"[^{key}]: [{key}]({citations[key]})" for key in sorted({key for row in records for key in row.sources}))
    lines.extend(
        [
            "",
            "[^methods]: [Work register](../../pkg/kinship-data/src/kinship_data/research/work.json), "
            "[assignment research](../../pkg/kinship-data/src/kinship_data/research/service-assignments.md) and "
            "[employment and business review](../../pkg/kinship-data/src/kinship_data/research/work-and-service.md).",
            "",
        ]
    )
    (destination / "README.md").write_text(with_contents("\n".join(lines)))
    logging.info("Wrote occupation pie and %d sourced service callouts", len(summary.military_people))
    return 0
