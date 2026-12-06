"""
Maintain shallow README navigation from parsed Markdown while preserving introductions.
"""

from __future__ import annotations

import logging
import re
import subprocess
import unicodedata
from pathlib import Path

from markdown_it import MarkdownIt

LOGGER = logging.getLogger(__name__)
START = "<!-- toc:start -->"
END = "<!-- toc:end -->"
BLOCK = re.compile(r"<!-- toc:start -->\n.*?<!-- toc:end -->\n*", re.DOTALL)


def with_contents(document: str) -> str:
    """
    Replace a marked table of contents or insert one before the first section.

    Args:
        document (str): Markdown source whose title and introductory prose stay first.

    Returns:
        str: Deterministic Markdown with level-two and level-three navigation.

    Raises:
        ValueError: Contents markers are incomplete or duplicated.
    """
    if document.count(START) != document.count(END) or document.count(START) > 1:
        raise ValueError("README has incomplete or repeated contents markers")
    marked = BLOCK.search(document)
    if START in document and marked is None:
        raise ValueError("README contents markers must occupy their own lines")
    clean = BLOCK.sub("", document)
    lines = clean.splitlines(keepends=True)
    tokens = MarkdownIt("commonmark").parse(clean)
    seen: set[str] = set()
    entries: list[str] = []
    first_section: int | None = None

    # The parser excludes fenced examples and HTML blocks. Every heading still
    # participates in slug allocation, including deeper headings omitted from the TOC.
    for index, token in enumerate(tokens):
        if token.type != "heading_open" or token.map is None:
            continue
        inline = tokens[index + 1]
        label = "".join(child.content for child in (inline.children or []) if child.type in {"text", "code_inline", "image"})
        base = "".join(
            character for character in label.lower() if unicodedata.category(character)[0] in {"L", "N", "M"} or character in " _-"
        ).replace(" ", "-")
        anchor = base
        suffix = 0
        while anchor in seen:
            suffix += 1
            anchor = f"{base}-{suffix}"
        seen.add(anchor)
        level = int(token.tag[1:])
        if level not in {2, 3}:
            continue
        if first_section is None:
            first_section = token.map[0]
        escaped = label.replace("[", "\\[").replace("]", "\\]")
        entries.append(f"{'  ' if level == 3 else ''}- [{escaped}](#{anchor})")
    if not entries or first_section is None:
        return clean
    position = len(document[: marked.start()].splitlines()) if marked else first_section
    prefix = "".join(lines[:position]).rstrip("\n") + "\n\n"
    suffix = "".join(lines[position:]).lstrip("\n")
    return prefix + START + "\n" + "\n".join(entries) + "\n" + END + "\n\n" + suffix


def write_readme(path: Path, document: str) -> None:
    """
    Write generated README content with navigation in the same ownership boundary.

    Args:
        path (Path): Existing parent directory and owned README destination.
        document (str): Generated content before navigation.

    Returns:
        None: Replaces the destination with the normalized README.
    """
    path.write_text(with_contents(document), encoding="utf-8")


def main(root: Path, debug: bool = False, check: bool = False) -> int:
    """
    Discover all maintained READMEs through Git and update or check their navigation.

    Args:
        root (Path): Existing source checkout.
        debug (bool): Whether to log bounded per-file diagnostics.
        check (bool): Whether to report drift without writing files.

    Returns:
        int: One for stale check-mode output; otherwise zero.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Checking README navigation" if check else "Updating README navigation")
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, capture_output=True, text=True, check=True
    )
    paths = sorted({root / name for name in result.stdout.split("\0") if name and Path(name).name.lower() == "readme.md"})
    changed = 0
    for path in paths:
        if not path.is_file() or path.is_symlink():
            continue
        original = path.read_text(encoding="utf-8")
        updated = with_contents(original)
        if original != updated:
            changed += 1
            LOGGER.debug("README navigation differs: %s", path.relative_to(root))
            if not check:
                path.write_text(updated, encoding="utf-8")
    LOGGER.info("README navigation: %d inspected, %d changed", len(paths), changed)
    return int(check and changed > 0)
