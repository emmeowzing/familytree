"""
Project separate household occurrences while preserving each person's source identity.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping

import networkx as nx
from attrs import frozen

from kinship.analysis.history import date_window
from kinship.domain.events import Lifespan
from kinship.graph.partnerships import PARTNER_KINDS, PartnerBlock, PartnerPair, partner_pairs
from kinship.graph.topology import Topology
from kinship.presentation.network.partners import connect_partners
from kinship.presentation.network.projection import presentation_graph
from kinship.presentation.network.routing import ANCESTRY_KINDS

__all__ = ["CalendarAnchor", "ChronologicalProjection", "chronological_projection"]


@frozen
class CalendarAnchor:
    """
    Identify the source observation used to place one occurrence in calendar order.

    Attributes:
        year (float | None): Source date coordinate, with None for an unknown date.
        label (str): Qualified date and event visible on the card or junction.
        basis (str): Whether placement uses a birth, partnership record or child's birth.
        sources (tuple[str, ...]): Retained source identifiers.
        input (str): Archive selector for the actual observation.
    """

    year: float | None
    label: str
    basis: str
    sources: tuple[str, ...] = ()
    input: str = ""


@frozen
class ChronologicalProjection:
    """
    Carry a complete, owned drawing projection and its source/date accounting.

    Attributes:
        display (nx.MultiDiGraph): Newly owned occurrences and source-preserving bundles.
        accounting (dict): Every original source statement's retained drawing route.
        partners (tuple[PartnerBlock, ...]): Disjoint household occurrences for adjacent display.
        anchors (dict[str, CalendarAnchor]): Source dates, including explicitly undated nodes.
        dependencies (tuple[tuple[str, str], ...]): Ancestor and identity-continuation ordering.
        occurrences (dict[str, tuple[str, ...]]): Original identity mapped to every repeated card.
    """

    display: nx.MultiDiGraph
    accounting: dict
    partners: tuple[PartnerBlock, ...]
    anchors: dict[str, CalendarAnchor]
    dependencies: tuple[tuple[str, str], ...]
    occurrences: dict[str, tuple[str, ...]]


def birth_anchor(person: str, span: Lifespan | None) -> CalendarAnchor:
    """
    Describe a reviewed birth endpoint without substituting a death or estimated age.

    Args:
        person (str): Existing independent identity.
        span (Lifespan | None): Reviewed lifespan register entry, if any.

    Returns:
        CalendarAnchor: Qualified birth observation, or an explicit unknown date.
    """
    interval = span.endpoint("birth") if span is not None else None
    if interval is None or span is None:
        return CalendarAnchor(None, "Birth date unknown", "No reviewed birth date")
    first, last = interval
    years = str(first) if first == last else f"{first}-{last}"
    prefix = "c. " if span.estimated_birth else ""
    key = "birth_year" if first == last else "birth_year_range"
    return CalendarAnchor(
        float(first),
        f"Born {prefix}{years}",
        "Birth register; a range uses its lower bound for band placement only",
        tuple(span.sources),
        f"studies/lifetimes/lifespans.json#{person}/{key}",
    )


def chronological_projection(topology: Topology, graph: nx.MultiDiGraph, lifespans: Mapping[str, Lifespan]) -> ChronologicalProjection:
    """
    Separate each recorded household from birth identities and later partnerships.

    Child paths use a shared junction only where the source already supplies that
    household or matching parent claims. One-sided parentage stays on the actual
    person's primary card. Repeated cards are presentation occurrences, never new
    people; their dashed continuations do not enter the evidence graph.

    Args:
        topology (Topology): Validated source topology, unchanged.
        graph (nx.MultiDiGraph): Complete or explicitly scoped evidence view, unchanged.
        lifespans (Mapping[str, Lifespan]): Reviewed date observations, unchanged.

    Returns:
        ChronologicalProjection: New drawing graph with complete identity and source coverage.

    Raises:
        ValueError: A generated occurrence collides with an existing identity.
    """
    display, accounting = presentation_graph(graph)
    pairs = partner_pairs(topology, frozenset(graph))
    source_blocks = tuple(PartnerBlock((pair.left, pair.connector, pair.right), (pair,)) for pair in pairs)
    connect_partners(display, accounting, source_blocks)
    people = sorted(node for node, row in graph.nodes(data=True) if row["node_type"] == "person")
    references = {person.id: f"P{index:03d}" for index, person in enumerate(sorted(topology.people, key=lambda person: person.id), start=1)}
    anchors = {person: birth_anchor(person, lifespans.get(person)) for person in people}
    occurrences = {person: [person] for person in people}
    result_blocks = []

    # The family's earliest reviewed child can place an otherwise undated
    # household. Its label names that child record, never an invented wedding.
    for pair in pairs:
        candidates = []
        partnership_dates = []
        for left, right, key, edge in graph.edges(keys=True, data=True):
            if {left, right} != {pair.left, pair.right} or edge["kind"] not in PARTNER_KINDS or not edge["date"]:
                continue
            window = date_window(edge["date"])
            if window.anchor is not None:
                partnership_dates.append(edge["date"])
                candidates.append(
                    CalendarAnchor(
                        window.start if window.start is not None else window.anchor,
                        edge["date"],
                        "Dated partnership record",
                        tuple(filter(None, edge["sources"].split(","))),
                        key,
                    )
                )
        for _, child, _, edge in display.out_edges(pair.connector, keys=True, data=True):
            if edge["kind"] not in {"ancestry-layout", "parent-child", "biological-parent-child", "adoptive-parent-child"}:
                continue
            child_anchor = anchors.get(child)
            if child_anchor is not None and child_anchor.year is not None:
                candidates.append(
                    CalendarAnchor(
                        child_anchor.year,
                        child_anchor.label.replace("Born ", "Child born "),
                        "Child's birth places this family; it does not date a marriage",
                        child_anchor.sources,
                        child_anchor.input,
                    )
                )
        anchor = (
            min(candidates, key=lambda item: (item.year, item.input))
            if candidates
            else CalendarAnchor(None, "Date unknown", "No dated partnership or linked child observation")
        )
        caption = display.nodes[pair.connector]["relationship_label"]
        display.nodes[pair.connector]["relationship_label"] = f"{caption}\n{anchor.label}"
        display.nodes[pair.connector]["partnership_dates"] = sorted(set(partnership_dates))
        anchors[pair.connector] = anchor
        copies = []
        for person in (pair.left, pair.right):
            suffix = hashlib.sha256(f"{person}\0{pair.connector}".encode()).hexdigest()[:16]
            occurrence = f"occurrence-{suffix}"
            if occurrence in display:
                raise ValueError("A generated household occurrence collides with a source identity")
            row = dict(display.nodes[person])
            row.update(
                person_id=person,
                identity_reference=references[person],
                occurrence_of=person,
                label=f"{row['label']}\nSame person {references[person]}",
            )
            display.add_node(occurrence, **row)
            anchors[occurrence] = anchor
            occurrences[person].append(occurrence)
            copies.append(occurrence)
            for left, right, key, edge in list(display.edges(keys=True, data=True)):
                if edge.get("pair_arm") and {left, right} == {person, pair.connector}:
                    display.remove_edge(left, right, key)
                    display.add_edge(
                        occurrence if left == person else left, occurrence if right == person else right, key=key, **dict(edge)
                    )
            display.add_edge(
                person,
                occurrence,
                key=f"same-person-{occurrence}",
                kind="same-person",
                status="documented",
                layer="drawing",
                source_keys=[],
                details=f"Repeated card for the same independent person {references[person]}",
                label="",
            )
        repeated_pair = PartnerPair(copies[0], copies[1], pair.connector, pair.household)
        result_blocks.append(PartnerBlock((copies[0], pair.connector, copies[1]), (repeated_pair,)))

    for person in people:
        row = display.nodes[person]
        row["person_id"] = person
        row["identity_reference"] = references[person]
        suffix = f"\n{references[person]} | repeated below" if len(occurrences[person]) > 1 else ""
        row["label"] = f"{row['label']}\n{anchors[person].label}{suffix}"
    for node in display:
        anchors.setdefault(node, CalendarAnchor(None, "Date unknown", "Undated layout connector"))
    dependencies = tuple(
        sorted((left, right) for left, right, edge in display.edges(data=True) if edge["kind"] in ANCESTRY_KINDS | {"same-person"})
    )
    return ChronologicalProjection(
        display, accounting, tuple(result_blocks), anchors, dependencies, {person: tuple(cards) for person, cards in occurrences.items()}
    )
