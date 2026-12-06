"""
Route sourced pairs through adjacent connectors while retaining statement accounting.
"""

from __future__ import annotations

import networkx as nx

from kinship.graph.partnerships import PARTNER_KINDS, PartnerBlock


def connect_partners(display: nx.MultiDiGraph, accounting: dict, blocks: tuple[PartnerBlock, ...]) -> None:
    """Update the owned display projection, preserving each original statement key."""
    for block in blocks:
        for pair in block.pairs:
            if not pair.household:
                display.add_node(
                    pair.connector,
                    label="Partner junction",
                    node_type="partnership",
                    status="junction",
                    branch="",
                    folder="",
                )
            relations = [
                (left, right, key, dict(edge))
                for left, right, key, edge in display.edges(keys=True, data=True)
                if {left, right} == {pair.left, pair.right} and edge["kind"] in PARTNER_KINDS
            ]
            # The pair owns one caption. Its two routing arms are not two
            # relationships, and household membership alone is not a marriage.
            kinds = sorted({relation[3]["kind"] for relation in relations})
            display.nodes[pair.connector]["relationship_label"] = "\n".join(kind.replace("-", " ") for kind in kinds) or "household"
            # Existing household lines already connect the pair. Attach explicit
            # partnership evidence to those lines instead of drawing duplicate chords.
            for person in (pair.left, pair.right):
                existing = list(display.get_edge_data(person, pair.connector, default={}).items())
                if existing:
                    key, edge = existing[0]
                else:
                    key = f"partners-{pair.connector}-{person}"
                    edge = dict(relations[0][3])
                    edge.update(source_keys=[], details="", label="")
                    display.add_edge(person, pair.connector, key=key, **edge)
                    edge = display[person][pair.connector][key]
                for _, _, _, relation in relations:
                    edge["source_keys"] = sorted(set(edge["source_keys"]) | set(relation["source_keys"]))
                    edge["details"] = edge["details"].rstrip() + "\n" + relation["details"].strip()
                if relations:
                    edge["kind"] = relations[0][3]["kind"]
                    edge["status"] = relations[0][3]["status"]
                edge["pair_arm"] = True
            for left, right, key, _ in relations:
                display.remove_edge(left, right, key)

            # A connector can own a child path only when both people already have
            # that same sourced parent role and confidence. One-sided parentage
            # remains attached to its actual parent.
            shared: dict[tuple[str, str, str], list[tuple[str, str, dict]]] = {}
            for person in (pair.left, pair.right):
                for _, child, key, edge in list(display.out_edges(person, keys=True, data=True)):
                    if edge["kind"] in {"parent-child", "biological-parent-child", "adoptive-parent-child"}:
                        shared.setdefault((child, edge["kind"], edge["status"]), []).append((person, key, dict(edge)))
            for (child, kind, status), entries in shared.items():
                if {person for person, _, _ in entries} != {pair.left, pair.right}:
                    continue
                edge = dict(entries[0][2])
                edge["source_keys"] = sorted({source for _, _, record in entries for source in record["source_keys"]})
                edge["details"] = "\n".join(record["details"] for _, _, record in entries)
                for person, key, _ in entries:
                    display.remove_edge(person, child, key)
                display.add_edge(pair.connector, child, key=f"parents-{pair.connector}-{child}-{kind}-{status}", **edge)

    drawn = {}
    for _, _, key, edge in display.edges(keys=True, data=True):
        for source in edge["source_keys"]:
            drawn.setdefault(source, []).append(key)
    for source, edges in drawn.items():
        accounting[source] = {"mode": "drawn bundle", "display_edges": edges}
