"""
Update generated research sections without replacing manually maintained profile text.
"""

from __future__ import annotations

import argparse
import logging
from typing import TYPE_CHECKING

from kinship.domain.people import Person
from kinship.presentation.documents.contents import with_contents

if TYPE_CHECKING:
    pass

from kinship.research.inventory import inventory, profiles, source_urls
from kinship.research.report import RESEARCH_END, RESEARCH_START, render_report

LOGGER = logging.getLogger("kinship.research")

__all__ = ["command_render"]


def command_render(args: argparse.Namespace) -> int:
    """
    Regenerate or check the complete person research report.

    Args:
        args (argparse.Namespace): Root and check-mode selection.

    Returns:
        int: Nonzero if check mode finds stale generated content.
    """
    expected = render_report(args.root)
    path = args.root / "research/README.md"
    stale = not path.exists() or path.read_text() != expected
    if not args.check:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected)
    records = profiles(args.root)
    citations = source_urls(args.root)
    folders: dict[str, list[Person]] = {}
    for person in inventory(args.root):
        if person.folder:
            folders.setdefault(person.folder, []).append(person)
    for folder, people in folders.items():
        target = args.root / folder / "README.md"
        original = target.read_text()
        block = [RESEARCH_START, "## Research and obituaries", ""]
        for person in people:
            row = records[person.id]
            sources = " ".join(f"[{source}]({citations[source]})" for source in row.sources)
            block.extend([f"### {person.name}", "", row.summary + " " + sources, "", f"Own obituary: **{row.obituary_status}**.", ""])
            block.extend(f"- [{item.title}]({item.url}): {item.match}" for item in row.obituaries)
            if row.next_steps:
                block.extend(["", "Next records: " + " ".join(row.next_steps)])
            endpoint = row.breadcrumb or row.summary
            state = "Research remains open; this is not an exhausted trail." if row.search_allowed else row.reason
            block.extend(["", "Breadcrumb endpoint: " + endpoint, "", state])
            block.append("")
        block.append(RESEARCH_END)
        rendered = "\n".join(block)
        if RESEARCH_START in original:
            before, rest = original.split(RESEARCH_START, 1)
            _, after = rest.split(RESEARCH_END, 1)
            updated = before + rendered + after
        else:
            marker = "<!-- Generated navigation follows -->"
            before, sep, after = original.partition(marker)
            updated = before.rstrip() + "\n\n" + rendered + "\n\n" + sep + after
        updated = with_contents(updated)
        stale = stale or original != updated
        if not args.check:
            target.write_text(updated)
    if args.check:
        return int(stale)
    LOGGER.info("Rendered research coverage for %d people", len(inventory(args.root)))
    return 0
