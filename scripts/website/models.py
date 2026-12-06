"""
Own the website's generated JSON and TypeScript contract.
"""

from __future__ import annotations

from attrs import frozen
from kinship.domain.events import LifeEvent, Lifespan
from kinship.domain.people import Person, Profile


@frozen
class Point:
    """
    Locate a display node without implying a historical date or relationship.

    Attributes:
        x (float): Horizontal Graphviz coordinate in points.
        y (float): Vertical Graphviz coordinate in points.
    """

    x: float
    y: float


@frozen
class WebPerson:
    """
    Compose an independent identity and its permitted reviewed evidence.

    Attributes:
        person (Person): Original identity classification and source directory.
        profile (Profile): Reviewed profile, narrowed for name-only subjects.
        events (tuple[LifeEvent, ...]): Historical observations, empty for name-only subjects.
        lifespan (Lifespan | None): Qualified dates, absent for name-only subjects.
        position (Point): Display coordinate, never a genealogical claim.
    """

    person: Person
    profile: Profile
    events: tuple[LifeEvent, ...]
    lifespan: Lifespan | None
    position: Point


@frozen
class WebHousehold:
    """
    Preserve a non-person navigation connector and its recorded members.

    Attributes:
        id (str): Original connector ID.
        members (tuple[str, ...]): Independent member identities.
        position (Point): Display coordinate.
    """

    id: str
    members: tuple[str, ...]
    position: Point


@frozen
class WebEdge:
    """
    Preserve one source statement without merging parallel claims.

    Attributes:
        id (str): Stable source selector, with member suffix for memberships.
        a (str): Source person or household ID.
        b (str): Target person or household ID.
        kind (str): Relationship type or explicit layout/membership classification.
        status (str): Original evidence qualification.
        label (str): Original relationship wording.
        basis (str): Limits or explanation from the source record.
        date (str): Original date expression.
        sources (tuple[str, ...]): Registered citation IDs, including empty legacy gaps.
    """

    id: str
    a: str
    b: str
    kind: str
    status: str
    label: str
    basis: str
    date: str
    sources: tuple[str, ...]


@frozen
class Source:
    """
    Retain a source-register row with all original links and qualifications.

    Attributes:
        id (str): Registered citation identifier.
        record (str): Original Markdown describing the citation.
        note (str): Original Markdown describing retained records and limitations.
    """

    id: str
    record: str
    note: str


@frozen
class Document:
    """
    Describe an allowlisted, separately fetched Markdown document.

    Attributes:
        path (str): Repository-relative source path.
        title (str): First Markdown heading or a filename fallback.
        url (str): Build-relative content URL.
        sha256 (str): Digest of the original UTF-8 bytes.
    """

    path: str
    title: str
    url: str
    sha256: str


@frozen
class WebArchive:
    """
    Describe the complete static tree, its documents and source-bound provenance.

    Attributes:
        version (int): Website payload contract version.
        repository (str): Explicit public GitHub owner/name for source links.
        revision (str): Full source commit, with dirty working builds separately identified.
        dirty (bool): Whether the local build included uncommitted changes.
        people (tuple[WebPerson, ...]): Every independent identity exactly once.
        households (tuple[WebHousehold, ...]): Non-person membership connectors.
        edges (tuple[WebEdge, ...]): Every original source edge, without deduplication.
        sources (tuple[Source, ...]): Citation register rows.
        documents (tuple[Document, ...]): Allowlisted document index; content is loaded on demand.
        files (tuple[str, ...]): Tracked, public archive paths available through source links.
        input_sha256 (dict[str, str]): Reviewed input hashes for rebuild/freshness checks.
    """

    version: int
    repository: str
    revision: str
    dirty: bool
    people: tuple[WebPerson, ...]
    households: tuple[WebHousehold, ...]
    edges: tuple[WebEdge, ...]
    sources: tuple[Source, ...]
    documents: tuple[Document, ...]
    files: tuple[str, ...]
    input_sha256: dict[str, str]
