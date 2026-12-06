"""
Validate archive topology without turning layout connectors into person claims.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from attrs import frozen

from kinship.domain.layout import Family, NetworkOverrides, ResearchCluster
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.domain.types import EvidenceStatus
from kinship.exceptions import ContractError
from kinship.storage.paths import data_root
from kinship.storage.schema import Codec, validate_value
from kinship.storage.serialization import CONVERTER

__all__ = ["Household", "LineageLink", "RelationshipClaim", "Topology", "build_topology", "load_topology", "validate_topology"]


def _validate_path(value: str) -> None:
    """
    Reject archive-relative paths that could escape their declared owner.

    Args:
        value (str): Relative folder, record or source-binding path; empty means absent.

    Returns:
        None: Completes without resolving or accessing a filesystem.

    Raises:
        ContractError: The path is absolute, traverses upward or uses another path dialect.
    """
    path = PurePosixPath(value.split("#", 1)[0])
    if path.is_absolute() or ".." in path.parts or "\\" in value or ":" in value:
        raise ContractError("Archive paths must remain relative to their data owner")


@frozen
class Household:
    """
    Preserve a layout connector independently of the people grouped beneath it.

    Attributes:
        id (str): Stable connector ID, never also a person ID.
        members (tuple[str, ...]): Existing independent people in the household.
        input (str): Archive-relative source and selector for the membership statement.
    """

    id: str
    members: tuple[str, ...]
    input: str


@frozen
class LineageLink:
    """
    Retain an ancestral layout edge without inventing separate parent assertions.

    Attributes:
        ancestor (str): Recorded ancestral person or household connector.
        child (str): Specific descendant person, never that person's spouse by association.
        status (EvidenceStatus): Evidence qualification from the original entry.
        sources (tuple[str, ...]): Citations explicitly present on the tree entry.
        input (str): Archive-relative source selector.
    """

    ancestor: str
    child: str
    status: EvidenceStatus
    sources: tuple[str, ...]
    input: str


@frozen
class RelationshipClaim:
    """
    Bind a person-to-person relationship to its original source record.

    Attributes:
        relationship (Relationship): Exact directed claim and its evidence.
        input (str): Archive-relative selector, not a substitute for a documentary citation.
    """

    relationship: Relationship
    input: str


@frozen
class Topology:
    """
    Keep the complete person inventory, layout and relationship claims separate.

    Attributes:
        people (tuple[Person, ...]): Independent people, including unresolved identities.
        households (tuple[Household, ...]): Non-person navigation connectors.
        lineage (tuple[LineageLink, ...]): Original ancestry-layout links.
        relationships (tuple[RelationshipClaim, ...]): Claims preserving multiplicity and direction.
    """

    people: tuple[Person, ...]
    households: tuple[Household, ...]
    lineage: tuple[LineageLink, ...]
    relationships: tuple[RelationshipClaim, ...]

    def neighbors(self) -> dict[str, set[str]]:
        """
        Project undirected research routes without merging people or claims.

        Returns:
            dict[str, set[str]]: Newly owned adjacency; each household connects its members.
        """
        adjacent: dict[str, set[str]] = {person.id: set() for person in self.people}
        households = {household.id: household.members for household in self.households}
        links = [(claim.relationship.a, claim.relationship.b) for claim in self.relationships]
        links.extend((link.ancestor, link.child) for link in self.lineage)

        # Membership supplies a navigation route, not an inferred marriage.
        for household in self.households:
            for person in household.members:
                adjacent[person].update(set(household.members) - {person})
        for left, right in links:
            for source in households.get(left, (left,)):
                adjacent[source].add(right)
                adjacent[right].add(source)
        return adjacent


def validate_topology(topology: Topology, sources: frozenset[str] | None = None) -> None:
    """
    Enforce identity, endpoint and evidence invariants beyond JSON Schema.

    Args:
        topology (Topology): Candidate graph, unchanged by validation.
        sources (frozenset[str] | None): Registered citations, or None to defer source lookup.

    Returns:
        None: Completes after checking all people, connectors and claims.

    Raises:
        ContractError: IDs, endpoint domains, citations or explicit biological ancestry are invalid.
    """
    validate_value(CONVERTER.unstructure(topology), Topology)
    people = {person.id for person in topology.people}
    groups = {group.id for group in topology.households}
    if len(people) != len(topology.people) or any(not person.id.strip() or not person.name.strip() for person in topology.people):
        raise ContractError("Person IDs must be unique and names and IDs must be nonempty")
    for identity in topology.people:
        _validate_path(identity.folder)
    if len(groups) != len(topology.households) or groups & people or any(not group.strip() for group in groups):
        raise ContractError("Household IDs must be unique and distinct from person IDs")
    for group in topology.households:
        _validate_path(group.input)
        if len(group.members) < 2 or len(set(group.members)) != len(group.members) or not set(group.members) <= people:
            raise ContractError(f"Invalid household members: {group.id}")
    for link in topology.lineage:
        _validate_path(link.input)
        if link.ancestor not in people | groups or link.child not in people or link.ancestor == link.child:
            raise ContractError(f"Dangling or self-referential lineage link: {link.input}")
        if sources is not None and not set(link.sources) <= sources:
            raise ContractError(f"Unregistered lineage source: {link.input}")

    biological: dict[str, set[str]] = {person: set() for person in people}
    for claim in topology.relationships:
        _validate_path(claim.input)
        relation = claim.relationship
        if relation.a not in people or relation.b not in people:
            raise ContractError(f"Dangling relationship: {claim.input}")
        if relation.a == relation.b:
            raise ContractError(f"A relationship requires two distinct people: {claim.input}")
        if sources is not None and not set(relation.sources) <= sources:
            raise ContractError(f"Unregistered relationship source: {claim.input}")
        if relation.kind == "possible-same-person" and relation.status != "unresolved":
            raise ContractError("An identity hypothesis must remain unresolved until separately reconciled")
        if relation.kind == "biological-parent-child" and relation.status != "unresolved":
            biological[relation.a].add(relation.b)

    # Only explicitly classified biological ancestry has this acyclic contract.
    # Spouses, stepfamilies and research associations may form ordinary cycles.
    indegree = {person: 0 for person in people}
    for children in biological.values():
        for child in children:
            indegree[child] += 1
    pending = [person for person, degree in indegree.items() if degree == 0]
    visited = 0
    while pending:
        person = pending.pop()
        visited += 1
        for child in biological[person]:
            indegree[child] -= 1
            if indegree[child] == 0:
                pending.append(child)
    if visited != len(people):
        raise ContractError("Explicit biological ancestry contains a cycle")


def build_topology(family: Family, extra: NetworkOverrides, cluster: ResearchCluster) -> Topology:
    """
    Compile validated source shapes into people, layout and sourced relationship claims.

    Args:
        family (Family): Ordered directory entries.
        extra (NetworkOverrides): Household decomposition and direct relationships.
        cluster (ResearchCluster): Separate candidate identities and source claims.

    Returns:
        Topology: Deterministic immutable collections without mutating any input.

    Raises:
        ContractError: IDs, household ownership, lineage selection or references are invalid.
    """
    people: dict[str, Person] = {}
    households: list[Household] = []
    lineage: list[LineageLink] = []
    entries: set[str] = set()
    branch_ids = [branch.id for branch in family.branches]
    if len(set(branch_ids)) != len(branch_ids):
        raise ContractError("Duplicate branch ID")
    for branch in family.branches:
        branch_entries = {node.id for node in branch.people}
        for node in branch.people:
            if node.id in entries:
                raise ContractError(f"Duplicate tree ID: {node.id}")
            entries.add(node.id)
            selector = f"family.json#branches/{branch.id}/people/{node.id}"
            _validate_path(node.folder)
            for record in node.records:
                _validate_path(record.path)
            members = extra.couples.get(node.id, ((node.id, node.label),))
            for person_id, name in members:
                if person_id in people:
                    raise ContractError(f"Duplicate person ID: {person_id}")
                people[person_id] = Person(person_id, name, branch.id, node.folder, node.status)
            if node.id in extra.couples:
                households.append(
                    Household(node.id, tuple(member[0] for member in members), f"studies/network-overrides.json#couples/{node.id}")
                )
            if node.directory_parent and (node.parent or node.status != "unresolved" or node.directory_parent not in branch_entries):
                raise ContractError(f"Invalid directory-only grouping: {node.id}")
            if node.parent:
                if node.parent not in branch_entries:
                    raise ContractError(f"Unknown ancestral entry: {node.parent}")
                child = extra.lineage_person.get(node.id, node.id)
                if child not in {member[0] for member in members}:
                    raise ContractError(f"Lineage person is not a household member: {node.id}")
                lineage.append(LineageLink(node.parent, child, node.status, node.sources, selector))
    if not extra.couples.keys() <= entries or not extra.lineage_person.keys() <= extra.couples.keys():
        raise ContractError("Household decomposition or lineage selector has an unknown owner")
    for household, person in extra.lineage_person.items():
        if person not in {member[0] for member in extra.couples[household]}:
            raise ContractError(f"Lineage person is not a household member: {household}")

    for graph_person in (*extra.candidate_nodes, *extra.relationship_nodes):
        if graph_person.id in people or graph_person.id in entries:
            raise ContractError(f"Duplicate graph ID: {graph_person.id}")
        people[graph_person.id] = Person(graph_person.id, graph_person.label, graph_person.branch, graph_person.folder, graph_person.status)
    for person_id, candidate in cluster.nodes.items():
        if person_id in {group.id for group in households}:
            raise ContractError("A research identity cannot reuse a household ID")
        if person_id not in people:
            people[person_id] = Person(person_id, candidate.label, "fackler-leads", "", candidate.status)
    claims = [
        RelationshipClaim(relation, f"studies/network-overrides.json#extra_edges/{index}")
        for index, relation in enumerate(extra.extra_edges)
    ]
    claims.extend(
        RelationshipClaim(relation, f"studies/fackler-leads/relationships.json#edges/{index}")
        for index, relation in enumerate(cluster.edges)
    )
    result = Topology(tuple(people[key] for key in sorted(people)), tuple(households), tuple(lineage), tuple(claims))
    validate_topology(result)
    return result


def load_topology(root: Path) -> Topology:
    """
    Read all identity and relationship sources through their schemas and invariants.

    Source OSError and contract diagnostics propagate without changing any files.

    Args:
        root (Path): Existing repository or flat archive directory.

    Returns:
        Topology: Validated topology with registered source references.

    """
    archive = data_root(root)
    family = Codec(Family).read(archive / "family.json")
    extra = Codec(NetworkOverrides).read(archive / "studies/network-overrides.json")
    cluster = Codec(ResearchCluster).read(archive / "studies/fackler-leads/relationships.json")
    topology = build_topology(family, extra, cluster)
    sources = frozenset(re.findall(r"^\| (S\d+) \|", (archive / "sources/README.md").read_text(), re.M))
    validate_topology(topology, sources)
    return topology
