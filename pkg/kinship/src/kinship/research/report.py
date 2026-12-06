"""
Summarize retained per-person research coverage and open evidence gaps.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from kinship.presentation.documents.contents import with_contents
from kinship.storage.paths import data_root

if TYPE_CHECKING:
    pass

from kinship.research.inventory import inventory, profiles, source_urls
from kinship.research.journal import load_attempts

__all__ = ["escape", "render_report", "RESEARCH_START", "RESEARCH_END"]


def escape(value: str) -> str:
    """
    Keep externally sourced text inside a Markdown table cell.

    Args:
        value (str): Citation or summary text.

    Returns:
        str: Escaped single-line text.
    """
    return value.replace("|", "\\|").replace("\n", " ")


def render_report(root: Path) -> str:
    """
    Render current research coverage while retaining every individual.

    Args:
        root (Path): Archive root.

    Returns:
        str: Deterministic Markdown report derived from current source records.
    """
    root = data_root(root)
    people = inventory(root)
    records = profiles(root)
    attempts = load_attempts(root)
    urls = source_urls(root)
    searched = {person_id for attempt in attempts for person_id in attempt.person_ids}
    matched = sum(row.obituary_status == "matched" for row in records.values())
    lines = [
        "# Research register",
        "",
        "Every named person and unresolved identity has a row. A search receipt records only the scope actually checked.",
        "",
        f"{len(people)} people; {len(searched)} included in retained search receipts; {matched} with a matched personal obituary.",
        "",
        "Newspaper research remains open. Search results, OCR excerpts, and family-tree hints are not verified newspaper articles. "
        "An access failure is not evidence that a record does not exist.",
        "",
        "[Archive coverage](archives.md) | [Search receipts](searches.jsonl) | [Structured person data](people.json) | "
        "[Research commands](https://github.com/emmeowzing/kinship/blob/research/kinship-records-and-readability/docs/research.md)",
        "",
        "## People",
        "",
        "| Person | Life and work | Own obituary | Research and next records |",
        "| --- | --- | --- | --- |",
    ]
    for person in sorted(people, key=lambda item: (item.branch, item.name, item.id)):
        row = records[person.id]
        name = f"[{person.name}](../{person.folder}/README.md)" if person.folder else person.name
        citations = " ".join(f"[{source}]({urls[source]})" for source in row.sources)
        obituaries = " ".join(f"[{escape(item.title)}]({item.url}) ({item.status}: {escape(item.match)})" for item in row.obituaries)
        status = row.obituary_status + (": " + obituaries if obituaries else "")
        checked = [attempt for attempt in attempts if person.id in attempt.person_ids]
        latest = f"{checked[-1].observed_at[:10]}: {checked[-1].provider}, {checked[-1].outcome}. " if checked else "No recorded search. "
        next_steps = " ".join(row.next_steps)
        lines.append(f"| {name} | {escape(row.summary)} {citations} | {status} | {escape(latest + row.reason + ' ' + next_steps)} |")
    return with_contents("\n".join(lines) + "\n")


RESEARCH_START = "<!-- RESEARCH_START -->"

RESEARCH_END = "<!-- RESEARCH_END -->"
