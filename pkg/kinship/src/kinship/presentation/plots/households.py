"""
Render children beneath their source-owned households in chronological order.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

from attrs import asdict

from kinship.graph.chronology import DEFAULT_TIME_BAND_YEARS
from kinship.graph.households import household_continuations, household_panels
from kinship.graph.layers import DEFAULT_GENERATION_LENIENCE
from kinship.graph.partnerships import PARTNER_KINDS
from kinship.graph.topology import load_topology
from kinship.presentation.network.projection import evidence_graph
from kinship.presentation.network.render import _render_view
from kinship.presentation.network.routing import ANCESTRY_KINDS
from kinship.storage.paths import data_root, repository_root


def main(
    root: Path | None = None,
    debug: bool = False,
    generation_lenience: int = DEFAULT_GENERATION_LENIENCE,
    time_band_years: int = DEFAULT_TIME_BAND_YEARS,
) -> int:
    """
    Write a focused household chronology with every independent person retained.

    Args:
        root (Path | None): Existing source workspace, or the current directory.
        debug (bool): Whether to emit diagnostic audit logging on stderr.
        generation_lenience (int): Extra rows allowed within a calendar/dependency stage.
        time_band_years (int): Calendar band size, from one through fifty years.

    Returns:
        int: Zero after writing figures, the source graph and coverage receipt.

    Raises:
        ValueError: Dates, controls or source ownership cannot satisfy their contracts.
        AssertionError: The rendered geometry loses evidence or overlaps person cards.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    workspace = repository_root(root)
    archive = data_root(workspace)
    topology = load_topology(archive)
    graph = evidence_graph(topology)

    # Lateral associations remain in the complete network. This focused view
    # retains all people and every household, partnership and descendant claim.
    excluded = [
        (left, right, key)
        for left, right, key, edge in graph.edges(keys=True, data=True)
        if edge["kind"] not in ANCESTRY_KINDS | PARTNER_KINDS | {"household", "guardian-ward"}
    ]
    graph.remove_edges_from(excluded)
    destination = workspace / "studies/households"
    destination.mkdir(parents=True, exist_ok=True)
    logging.info(
        "Rendering %d people in chronological households; %d lateral statements remain in the complete network",
        len(topology.people),
        len(excluded),
    )
    receipt = _render_view(
        topology,
        graph,
        destination,
        archive,
        "households",
        "Children, households and later partnerships",
        generation_lenience,
        "chronological",
        time_band_years,
    )
    panels = household_panels(topology)
    receipt.update(
        panels=[asdict(panel) for panel in panels],
        continuations=[asdict(link) for link in household_continuations(panels)],
        excluded_lateral_statements=[key for _, _, key in excluded],
        layout="Earlier household observations above; children below their recorded parents or household",
        source_sha256=hashlib.sha256(json.dumps(asdict(topology), sort_keys=True).encode()).hexdigest(),
    )
    (destination / "coverage.json").write_text(json.dumps(receipt, indent=2) + "\n")
    logging.info(
        "Wrote household chronology with %d repeated cards and %d explicit date/order conflicts",
        receipt["repeated_cards"],
        len(receipt["layout_conflicts"]),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
