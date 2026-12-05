"""
Run packaged archive renderers without importing plotting libraries during help.
"""

from __future__ import annotations

import argparse
import importlib
import logging
from collections.abc import Sequence
from pathlib import Path

from kinship.paths import repository_root

LOGGER = logging.getLogger("kinship.studies")
COMMANDS = {
    "households": ("render", "Render all household diagrams"),
    "network": ("render_studies", "Render birthplace and complete kinship studies"),
    "lifetimes": ("render_lifetimes", "Render every recorded lifespan"),
    "fackler": ("render_fackler_leads", "Render the separate Fackler research cluster"),
    "travel": ("render_travel", "Render sourced migration observations"),
    "history": ("render_history", "Render the merged linear event history"),
    "index": ("index_readmes", "Regenerate archive navigation and the root README"),
    "timelines": ("timelines", "Regenerate each person's timeline"),
    "validate": ("validate", "Check archive links, ownership and source integrity"),
}


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse one study command and lazily invoke its packaged renderer.

    Args:
        argv (Sequence[str] | None): Explicit arguments, or process arguments.

    Returns:
        int: Zero on success, two for a diagnosed source or renderer failure.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Source workspace; defaults to the current directory")
    parser.add_argument("--debug", action="store_true", help="Emit diagnostic logs on stderr")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (module, description) in COMMANDS.items():
        child = commands.add_parser(name, help=description)
        child.set_defaults(module=module)
        if name == "history":
            child.add_argument("--check", action="store_true", help="Verify saved input and artifact hashes without rendering")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting study command %s", args.command)
    try:
        root = repository_root(args.root)
        renderer = importlib.import_module(f"kinship.tools.{args.module}")
        result: object = renderer.main(root=root, debug=args.debug, **({"check": args.check} if args.command == "history" else {}))
        if not isinstance(result, int):
            LOGGER.error("Study command did not return an exit status")
            return 2
    except (OSError, ValueError, AssertionError) as error:
        LOGGER.error("%s: %s", type(error).__name__, error)
        return 2
    LOGGER.info("Finished study command %s with status %d", args.command, result)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
