"""
Project every source edge and account for bundled display relationships.
"""

from __future__ import annotations

import networkx as nx

from kinship.graph.topology import Topology

__all__ = ["evidence_graph", "presentation_graph", "PARENT_KINDS", "SYMMETRIC_KINDS"]


def evidence_graph(topology: Topology) -> nx.MultiDiGraph:
    """
    Project all people, household memberships and source-bound edges without merging claims.

    Args:
        topology (Topology): Complete validated archive topology, unchanged by projection.

    Returns:
        nx.MultiDiGraph: Newly owned graph; source selectors are stable multiedge keys.
    """
    graph = nx.MultiDiGraph()
    for person in topology.people:
        graph.add_node(person.id, label=person.name, status=person.status, branch=person.branch, folder=person.folder, node_type="person")
    for household in topology.households:
        graph.add_node(household.id, label="Household", status="junction", branch="", folder="", node_type="household")
        for member in household.members:
            graph.add_edge(
                member,
                household.id,
                key=f"{household.input}/{member}",
                kind="household",
                status="documented",
                sources="",
                label="Membership only",
                input=household.input,
                layer="membership",
                basis="Layout membership, not an inferred marriage",
                date="",
            )
    for link in topology.lineage:
        graph.add_edge(
            link.ancestor,
            link.child,
            key=link.input,
            kind="ancestry-layout",
            status=link.status,
            sources=",".join(link.sources),
            label="Ancestry layout",
            input=link.input,
            layer="lineage",
            basis="Original directory lineage; no extra biological-parent claim",
            date="",
        )
    for claim in topology.relationships:
        relation = claim.relationship
        graph.add_edge(
            relation.a,
            relation.b,
            key=claim.input,
            kind=relation.kind,
            status=relation.status,
            sources=",".join(relation.sources),
            label=relation.label,
            input=claim.input,
            layer="claim",
            basis=relation.basis,
            date=relation.date,
        )
    return graph


def presentation_graph(graph: nx.MultiDiGraph) -> tuple[nx.MultiDiGraph, dict[str, dict]]:
    """
    Bundle repeat lines and supported paths while retaining a receipt for every source edge.

    The input remains unchanged. Non-person fanout connectors explicitly represent
    unassigned intervening generations; they never stand in for a named parent.
    """
    display = nx.MultiDiGraph()
    display.add_nodes_from(graph.nodes(data=True))
    accounting = {}
    grouped = {}
    ancestry = nx.DiGraph()
    household_paths = {}
    for left, right, key, edge in graph.edges(keys=True, data=True):
        if edge["layer"] == "lineage":
            if graph.nodes[left]["node_type"] == "household":
                for member, _, member_key, membership in graph.in_edges(left, keys=True, data=True):
                    if membership["layer"] == "membership":
                        ancestry.add_edge(member, right, keys=[member_key, key])
                        household_paths[member, right] = [member_key, key]
            else:
                ancestry.add_edge(left, right, keys=[key])
        elif edge["kind"] in {"parent-child", "biological-parent-child", "adoptive-parent-child"}:
            ancestry.add_edge(left, right, keys=[key])

    # Keep evidence status separate even when two sources describe the same pair.
    for left, right, key, edge in graph.edges(keys=True, data=True):
        kind = edge["kind"]
        if kind in {"parent-child", "biological-parent-child", "adoptive-parent-child"} and (left, right) in household_paths:
            accounting[key] = {"mode": "shared household ancestry path", "source_path": household_paths[left, right]}
            continue
        path = []
        if kind in {"grandparent-grandchild", "great-grandparent-great-grandchild"} and left in ancestry and right in ancestry:
            try:
                candidate = nx.shortest_path(ancestry, left, right)
            except nx.NetworkXNoPath:
                candidate = []
            expected = 3 if kind == "grandparent-grandchild" else 4
            if len(candidate) == expected:
                path = [source for a, b in zip(candidate, candidate[1:]) for source in ancestry[a][b]["keys"]]
        if kind in {"sibling", "half-sibling"} and left in ancestry and right in ancestry:
            common = sorted(set(ancestry.predecessors(left)) & set(ancestry.predecessors(right)))
            if common:
                parent = common[0]
                path = ancestry[parent][left]["keys"] + ancestry[parent][right]["keys"]
        if path:
            accounting[key] = {"mode": "relationship retained in statement register; existing ancestry path shown", "source_path": path}
            continue
        a, b = sorted((left, right)) if kind in SYMMETRIC_KINDS else (left, right)
        signature = (a, b, kind, edge["status"])
        grouped.setdefault(signature, []).append((key, edge))

    pending = []
    fanouts = {}
    for (left, right, kind, status), entries in grouped.items():
        if kind in {"grandparent-grandchild", "great-grandparent-great-grandchild", "listed-grandchild"}:
            fanouts.setdefault((left, kind, status), []).append((right, entries))
        else:
            pending.append((left, right, entries))
    for index, ((left, kind, status), children) in enumerate(sorted(fanouts.items())):
        if len(children) == 1:
            right, entries = children[0]
            pending.append((left, right, entries))
            continue
        group = f"layout-descendants-{index}"
        generations = 3 if kind == "great-grandparent-great-grandchild" else 2
        label = "Great-grandchildren" if generations == 3 else "Grandchildren"
        if kind == "listed-grandchild":
            label = "Listed grandchildren"
        display.add_node(
            group,
            label=label + "\nParents not assigned",
            node_type="generation-group",
            branch=graph.nodes[left]["branch"],
            status=status,
            folder="",
            ancestor=left,
            delta=1,
        )
        all_entries = [entry for _, entries in children for entry in entries]
        pending.append((left, group, all_entries))
        pending.extend((group, right, entries) for right, entries in children)

    for index, (left, right, entries) in enumerate(pending):
        identifier = f"line-{index}"
        detail = dict(entries[0][1])
        keys = [key for key, _ in entries]
        detail["source_keys"] = keys
        detail["details"] = "\n".join(
            f"{key}: {edge['label'] or edge['kind']}; {edge['status']}; {edge['sources']}" for key, edge in entries
        )
        display.add_edge(left, right, key=identifier, **detail)
        for key in keys:
            accounting.setdefault(key, {"mode": "drawn bundle", "display_edges": []})["display_edges"].append(identifier)
    assert set(accounting) == {key for _, _, key in graph.edges(keys=True)}
    return display, accounting


PARENT_KINDS = {"parent-child", "biological-parent-child", "adoptive-parent-child", "foster-parent-child", "step-parent-stepchild"}

SYMMETRIC_KINDS = {
    "spouse",
    "former-spouse",
    "partner",
    "former-partner",
    "sibling",
    "half-sibling",
    "step-sibling",
    "cousin",
    "co-resident",
    "business-associate",
    "possible-same-person",
    "household-association",
}
