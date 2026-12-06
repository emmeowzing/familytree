"""
Run packaged archive renderers without importing plotting libraries during help.
"""

from __future__ import annotations

import argparse
import importlib
import logging
from collections.abc import Sequence
from pathlib import Path

from kinship.graph.chronology import DEFAULT_TIME_BAND_YEARS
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
    "contents": ("kinship.presentation.documents.contents", "Update or check every maintained README table of contents"),
}


def render_all(
    root: Path,
    debug: bool,
    generation_lenience: int = DEFAULT_GENERATION_LENIENCE,
    layout_mode: str = "chronological",
    time_band_years: int = DEFAULT_TIME_BAND_YEARS,
) -> int:
    """
    Refresh all owned studies in dependency order using retained offline evidence.

    Args:
        root (Path): Existing source workspace.
        debug (bool): Whether each generator emits diagnostic logs.
        generation_lenience (int): Extra rows within a calendar/dependency stage or legacy generation.
        layout_mode (str): Household chronology, or the retained generation layout for network views.
        time_band_years (int): Calendar band size for chronological placement.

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
        "contents",
        "validate",
    )
    for command in order:
        LOGGER.info("Refreshing study stage %s", command)
        renderer = importlib.import_module(COMMANDS[command][0])
        result: object = renderer.main(
            root=root,
            debug=debug,
            **(
                {"generation_lenience": generation_lenience, "time_band_years": time_band_years}
                if command in {"network", "households"}
                else {}
            ),
            **({"layout_mode": layout_mode} if command == "network" else {}),
        )
        if not isinstance(result, int):
            raise ValueError(f"Study {command} did not return an exit status")
        if result:
            return result
    return 0


def add_layout_options(parser: argparse.ArgumentParser, *, network: bool) -> None:
    """
    Register consistent household and network display controls.

    Args:
        parser (argparse.ArgumentParser): Owned subcommand parser.
        network (bool): Whether this command can select the retained generation view.

    Returns:
        None: Adds options without importing a renderer or reading archive data.
    """
    parser.add_argument(
        "--row-lenience",
        "--generation-lenience",
        dest="generation_lenience",
        type=int,
        choices=range(5),
        default=DEFAULT_GENERATION_LENIENCE,
        help="Extra rows per calendar/dependency stage or legacy generation (default: %(default)s)",
    )
    parser.add_argument(
        "--time-band-years",
        type=int,
        choices=range(1, 51),
        default=DEFAULT_TIME_BAND_YEARS,
        metavar="1-50",
        help="Years per chronological display band; no missing date is inferred (default: %(default)s)",
    )
    if network:
        parser.add_argument(
            "--layout",
            dest="layout_mode",
            choices=("chronological", "generations"),
            default="chronological",
            help="Network layout, defaulting to dated household occurrences",
        )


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
    add_layout_options(all_command, network=True)
    for name, (module, description) in COMMANDS.items():
        child = commands.add_parser(name, help=description)
        child.set_defaults(module=module)
        if name in {"history", "family", "contents"}:
            child.add_argument("--check", action="store_true", help="Verify saved input and artifact hashes without rendering")
        if name in {"network", "households"}:
            add_layout_options(child, network=name == "network")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting study command %s", args.command)
    try:
        root = repository_root(args.root)
        if args.command == "all":
            all_result = render_all(root, args.debug, args.generation_lenience, args.layout_mode, args.time_band_years)
            LOGGER.info("Finished all study stages with status %d", all_result)
            return all_result
        renderer = importlib.import_module(args.module)
        result: object = renderer.main(
            root=root,
            debug=args.debug,
            **({"check": args.check} if args.command in {"history", "family", "contents"} else {}),
            **(
                {"generation_lenience": args.generation_lenience, "time_band_years": args.time_band_years}
                if args.command in {"network", "households"}
                else {}
            ),
            **({"layout_mode": args.layout_mode} if args.command == "network" else {}),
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
