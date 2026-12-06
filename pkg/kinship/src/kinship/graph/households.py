"""
Compile complete household panels without inferring joint parentage.
"""

from __future__ import annotations

from collections.abc import Sequence

from attrs import frozen

from kinship.domain.types import EvidenceStatus
from kinship.graph.topology import Topology

__all__ = ["HouseholdChild", "HouseholdPanel", "HouseholdContinuation", "household_panels", "household_continuations"]

PARENT_KINDS = frozenset(
    {"parent-child", "biological-parent-child", "adoptive-parent-child", "foster-parent-child", "step-parent-stepchild", "guardian-ward"}
)


@frozen
class HouseholdChild:
    """
    Preserve one source-bound child or ward link in a panel.

    Attributes:
        person_id (str): Independently registered child or ward.
        wording (str): Recorded relationship wording, including care qualifications.
        status (EvidenceStatus): Evidence status for this link.
        sources (tuple[str, ...]): Original citation identifiers.
        input (str): Original archive selector, not documentary proof.
    """

    person_id: str
    wording: str
    status: EvidenceStatus
    sources: tuple[str, ...]
    input: str


@frozen
class HouseholdPanel:
    """
    Group an original household or an independently named parent and its links.

    Attributes:
        id (str): Stable household or person identifier.
        members (tuple[str, ...]): People explicitly represented in the left-hand box.
        children (tuple[HouseholdChild, ...]): Source claims, retaining repeated endpoints.
        branch (str): Organizational color group, never a genealogical assertion.
    """

    id: str
    members: tuple[str, ...]
    children: tuple[HouseholdChild, ...]
    branch: str


@frozen
class HouseholdContinuation:
    """
    Connect a recorded child claim to another panel containing that same person.

    Attributes:
        ancestor_panel (str): Panel owning the original child or care claim.
        descendant_panel (str): Panel containing the child as a named member.
        child (HouseholdChild): Original evidence and wording, without a new parent claim.
    """

    ancestor_panel: str
    descendant_panel: str
    child: HouseholdChild


def household_continuations(panels: Sequence[HouseholdPanel]) -> tuple[HouseholdContinuation, ...]:
    """
    Link household generations through exact person IDs while preserving every claim.

    Args:
        panels (Sequence[HouseholdPanel]): Complete independently owned panels, unchanged.

    Returns:
        tuple[HouseholdContinuation, ...]: Stable links, including qualified or repeated claims.

    Self-panel links are omitted because the original claim remains inside its
    panel. Longer cycles are retained for explicit renderer diagnostics.
    """
    memberships: dict[str, list[str]] = {}
    for panel in panels:
        for member in panel.members:
            memberships.setdefault(member, []).append(panel.id)

    # Membership supplies a navigation destination, never a new genealogical
    # relationship between every member of the connected panels.
    return tuple(
        HouseholdContinuation(panel.id, destination, child)
        for panel in panels
        for child in panel.children
        for destination in sorted(memberships.get(child.person_id, []))
        if destination != panel.id
    )


def household_panels(topology: Topology) -> tuple[HouseholdPanel, ...]:
    """
    Retain every person while keeping individual claims out of joint-parent boxes.

    Args:
        topology (Topology): Validated complete archive, unchanged by this projection.

    Returns:
        tuple[HouseholdPanel, ...]: Deterministic panels including people with no child links.

    Raises:
        ValueError: The resulting representation loses or invents a person.
    """
    people = {person.id: person for person in topology.people}
    members = {group.id: group.members for group in topology.households}
    links: dict[str, list[HouseholdChild]] = {key: [] for key in members}

    # Layout ancestry retains its original household owner. Person-specific
    # claims get an individual panel even when that person also has a partner.
    for link in topology.lineage:
        members.setdefault(link.ancestor, (link.ancestor,))
        links.setdefault(link.ancestor, []).append(HouseholdChild(link.child, "parent-child", link.status, link.sources, link.input))
    for claim in topology.relationships:
        relation = claim.relationship
        if relation.kind in PARENT_KINDS:
            members.setdefault(relation.a, (relation.a,))
            links.setdefault(relation.a, []).append(
                HouseholdChild(relation.b, relation.wording, relation.status, relation.sources, claim.input)
            )

    represented = {person for group in members.values() for person in group}
    represented.update(child.person_id for children in links.values() for child in children)
    for person in sorted(set(people) - represented):
        members[person] = (person,)
        links[person] = []
    panels = tuple(
        HouseholdPanel(
            key,
            members[key],
            tuple(sorted(links[key], key=lambda child: (people[child.person_id].name.casefold(), child.input))),
            people[members[key][0]].branch,
        )
        for key in sorted(members, key=lambda key: (people[members[key][0]].branch, people[members[key][0]].name.casefold(), key))
    )
    covered = {person for panel in panels for person in panel.members}
    covered.update(child.person_id for panel in panels for child in panel.children)
    if covered != set(people):
        raise ValueError("Household panel coverage must equal the complete person inventory")
    return panels
