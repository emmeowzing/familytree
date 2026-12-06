"""
Model legacy archive layout separately from independent person identities.

These records own folders and display groups. A directory parent cannot become
a genealogical relationship merely because two profile paths are nested.
"""

from __future__ import annotations

from typing import Literal

from attrs import field, frozen

from kinship.domain.relationships import Relationship
from kinship.domain.types import EvidenceStatus, PersonStatus

__all__ = ["Branch", "Family", "GraphPerson", "NetworkOverrides", "RecordReference", "ResearchCluster", "ResearchNode", "TreeEntry"]


@frozen
class RecordReference:
    """
    Locate an archived record supporting a tree entry.

    Attributes:
        path (str): Archive-relative resource path.
        description (str): Human-readable identification of the resource.
    """

    path: str
    description: str


@frozen
class TreeEntry:
    """
    Describe a person or household folder without conflating their identities.

    Attributes:
        id (str): Stable person or household identifier.
        label (str): Display label; a household may name more than one person.
        folder (str): Archive-relative profile directory.
        status (EvidenceStatus): Evidence status of the retained tree entry.
        parent (str | None): Recorded ancestral entry, never a filesystem inference.
        detail (str): Brief display annotation.
        directory_parent (str | None): Folder owner for an unlinked research entry.
        records (tuple[RecordReference, ...]): Retained evidence resource links.
        sources (tuple[str, ...]): Registered citations, where explicitly recorded.
    """

    id: str = field(metadata={"minLength": 1})
    label: str = field(metadata={"minLength": 1})
    folder: str
    status: EvidenceStatus
    parent: str | None = None
    detail: str = ""
    directory_parent: str | None = None
    records: tuple[RecordReference, ...] = ()
    sources: tuple[str, ...] = ()


@frozen
class Branch:
    """
    Group archive entries for navigation without asserting another relationship.

    Attributes:
        id (str): Stable branch identifier.
        people (tuple[TreeEntry, ...]): Ordered entries, including household connectors.
        title (str): Human-readable branch heading.
    """

    id: str = field(metadata={"minLength": 1})
    people: tuple[TreeEntry, ...]
    title: str = ""


@frozen
class Family:
    """
    Bind the established directory layout to its supported format version.

    Attributes:
        branches (tuple[Branch, ...]): Ordered archive branches.
        schema (Literal[1]): Existing directory-layout version.
    """

    branches: tuple[Branch, ...]
    schema: Literal[1] = 1


@frozen
class GraphPerson:
    """
    Retain a person introduced outside the ancestral directory layout.

    Attributes:
        id (str): Independent person identifier.
        label (str): Reviewed display name.
        branch (str): Organizational family or research branch.
        status (PersonStatus): Identity evidence status; missing legacy status is unresolved.
        folder (str): Existing archive-relative profile folder, if any.
    """

    id: str = field(metadata={"minLength": 1})
    label: str = field(metadata={"minLength": 1})
    branch: str = field(metadata={"minLength": 1})
    status: PersonStatus = "unresolved"
    folder: str = ""


@frozen
class NetworkOverrides:
    """
    Keep household decomposition and explicit person relationships in one input.

    Attributes:
        couples (dict[str, tuple[tuple[str, str], ...]]): Household to member ID/name pairs.
        candidate_nodes (tuple[GraphPerson, ...]): Unresolved identities outside folders.
        extra_edges (tuple[Relationship, ...]): Directed person-to-person source claims.
        relationship_nodes (tuple[GraphPerson, ...]): Additional independently named people.
        lineage_person (dict[str, str]): Household to the specific child on its ancestral link.
    """

    couples: dict[str, tuple[tuple[str, str], ...]]
    candidate_nodes: tuple[GraphPerson, ...] = ()
    extra_edges: tuple[Relationship, ...] = ()
    relationship_nodes: tuple[GraphPerson, ...] = ()
    lineage_person: dict[str, str] = field(factory=dict)


@frozen
class ResearchNode:
    """
    Keep the separate research cluster's identity and next-record assessment.

    Attributes:
        label (str): Reviewed display name or qualified candidate name.
        status (Literal["record-named", "unresolved", "tree-anchor"]): Cluster identity assessment.
        next (str): Concrete next evidence required for this identity.
    """

    label: str = field(metadata={"minLength": 1})
    status: Literal["record-named", "unresolved", "tree-anchor"]
    next: str


@frozen
class ResearchCluster:
    """
    Retain research identities and typed claims, including possible identity matches.

    Attributes:
        nodes (dict[str, ResearchNode]): Stable person IDs and cluster assessments.
        edges (tuple[Relationship, ...]): Claims preserving original wording and citations.
    """

    nodes: dict[str, ResearchNode]
    edges: tuple[Relationship, ...]
