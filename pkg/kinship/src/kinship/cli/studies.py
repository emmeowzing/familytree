"""
Run packaged archive renderers without importing plotting libraries during help.
"""

from __future__ import annotations

import argparse
import importlib
import logging
from collections.abc import Sequence
from pathlib import Path

from kinship.graph.layers import DEFAULT_GENERATION_LENIENCE
from kinship.storage.paths import data_root, repository_root

LOGGER = logging.getLogger("kinship.cli.studies")
COMMANDS = {
    "households": ("kinship.presentation.plots.households", "Render all household diagrams"),
    "network": ("kinship.presentation.plots.network", "Render birthplace and complete kinship studies"),
    "lifetimes": ("kinship.presentation.plots.lifetimes", "Render every recorded lifespan"),
    "fackler": ("kinship.presentation.plots.fackler", "Render the separate Fackler research cluster"),
    "travel": ("kinship.presentation.plots.travel", "Render sourced migration observations"),
    "geography": ("kinship.presentation.plots.geography", "Map all reviewed historical places and explicit movements"),
    "records": ("kinship.presentation.plots.records", "Plot dated press, property, business and civil evidence"),
    "work": ("kinship.presentation.plots.work", "Plot sourced occupations and list all military service evidence"),
    "history": ("kinship.presentation.plots.history", "Render the merged linear event history"),
    "family": ("kinship.presentation.documents.family", "Render every person as Mermaid with linked sources and an ancestor directory"),
    "index": ("kinship.presentation.documents.index", "Regenerate archive navigation and the root README"),
    "timelines": ("kinship.presentation.documents.timelines", "Regenerate each person's timeline"),
    "validate": ("kinship.validation.outputs", "Check archive links, ownership and source integrity"),
    "diagrams": ("kinship.validation.diagrams", "Validate complete Mermaid syntax with the pinned local renderer"),
}


def render_all(root: Path, debug: bool, generation_lenience: int = DEFAULT_GENERATION_LENIENCE) -> int:
    """
    Refresh all owned studies in dependency order using retained offline evidence.

    Args:
        root (Path): Existing source workspace.
        debug (bool): Whether each generator emits diagnostic logs.
        generation_lenience (int): Extra display rows allowed within each kinship generation.

    Returns:
        int: First nonzero generator status, or zero after final integrity checks.

    Raises:
        ValueError: A generator does not return its declared integer exit status.
    """
    from kinship.cli.commands.documents import command_render

    status = command_render(argparse.Namespace(root=data_root(root), check=False))
    if status:
        return status
    order = (
        "timelines",
        "households",
        "network",
        "lifetimes",
        "fackler",
        "travel",
        "geography",
        "records",
        "work",
        "family",
        "history",
        "index",
        "validate",
    )
    for command in order:
        LOGGER.info("Refreshing study stage %s", command)
        renderer = importlib.import_module(COMMANDS[command][0])
        result: object = renderer.main(
            root=root, debug=debug, **({"generation_lenience": generation_lenience} if command == "network" else {})
        )
        if not isinstance(result, int):
            raise ValueError(f"Study {command} did not return an exit status")
        if result:
            return result
    return 0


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
    all_command = commands.add_parser("all", help="Refresh every study offline and validate the complete archive")
    all_command.add_argument(
        "--generation-lenience",
        type=int,
        choices=range(5),
        default=DEFAULT_GENERATION_LENIENCE,
        help="Extra rows allowed per kinship generation; 0 keeps peers aligned (default: %(default)s)",
    )
    for name, (module, description) in COMMANDS.items():
        child = commands.add_parser(name, help=description)
        child.set_defaults(module=module)
        if name in {"history", "family"}:
            child.add_argument("--check", action="store_true", help="Verify saved input and artifact hashes without rendering")
        if name == "network":
            child.add_argument(
                "--generation-lenience",
                type=int,
                choices=range(5),
                default=DEFAULT_GENERATION_LENIENCE,
                help="Extra rows allowed per generation; 0 keeps peers aligned (default: %(default)s)",
            )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting study command %s", args.command)
    try:
        root = repository_root(args.root)
        if args.command == "all":
            all_result = render_all(root, args.debug, args.generation_lenience)
            LOGGER.info("Finished all study stages with status %d", all_result)
            return all_result
        renderer = importlib.import_module(args.module)
        result: object = renderer.main(
            root=root,
            debug=args.debug,
            **({"check": args.check} if args.command in {"history", "family"} else {}),
            **({"generation_lenience": args.generation_lenience} if args.command == "network" else {}),
        )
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
