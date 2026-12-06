"""
Normalize the archive's two historical relationship encodings without losing wording.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from kinship.domain.relationships import Relationship
from kinship.exceptions import ContractError
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

__all__ = ["migrate_relationships"]

# These are reviewed translations of existing formats, not surname or identity
# inference. Unsupported wording produces a diagnostic and remains unwritten.
KIND_ALIASES = {
    "listed companion": "listed-companion",
    "listed grandchild": "listed-grandchild",
    "niece-aunt": "niece-nephew-aunt-uncle",
    "possible parent-child": "parent-child",
    "possible sibling": "sibling",
    "recorded brother-in-law": "sibling-in-law",
    "reported father": "parent-child",
    "reported mother": "parent-child",
    "reported parent": "parent-child",
    "possible same person": "possible-same-person",
    "nephew in household": "household-association",
}
STATUS_ALIASES = {"recorded": "documented", "transcription": "transcription-supported"}
KIND_PATTERNS = (
    (re.compile(r"possible parent of .+"), "parent-child"),
    (re.compile(r"marriage [0-9]{4}"), "spouse"),
    (re.compile(r"shared address [0-9]{4}"), "co-resident"),
)


def _relationship(value: object) -> dict[str, object]:
    """
    Convert one reviewed legacy row or validate an already normalized relationship.

    Args:
        value (object): Relationship object or historical five-string cluster row.

    Returns:
        dict[str, object]: New canonical JSON object preserving all supplied metadata.

    Raises:
        ContractError: The encoding, wording or fields are unsupported.
    """
    if isinstance(value, list) and len(value) == 5 and all(isinstance(item, str) for item in value):
        subject, target, kind, status, citations = value
        record: dict[str, object] = {"a": subject, "b": target, "kind": kind, "status": status, "sources": citations.split()}
    elif isinstance(value, dict) and all(isinstance(key, str) for key in value):
        record = dict(value)
    else:
        raise ContractError("Unsupported relationship encoding")
    wording = record.get("kind")
    status = record.get("status")
    if not isinstance(wording, str) or not isinstance(status, str):
        raise ContractError("Relationship kind and status must be strings")
    canonical = KIND_ALIASES.get(wording, wording)
    for pattern, kind in KIND_PATTERNS:
        if pattern.fullmatch(wording):
            canonical = kind
            break
    record["kind"] = canonical
    record["status"] = STATUS_ALIASES.get(status, status)
    if record["kind"] != wording:
        if record.get("label", wording) != wording:
            raise ContractError("Legacy kind and existing label need review before normalization")
        record.setdefault("label", wording)
    relation = Codec(Relationship).decode(record)
    if wording.startswith("possible ") and relation.status != "unresolved":
        raise ContractError("A possible relationship cannot be promoted by format migration")
    if relation.kind == "possible-same-person" and relation.status != "unresolved":
        raise ContractError("A possible identity match must remain unresolved")
    # Serialization normalizes owned tuples to JSON arrays. Empty optional fields
    # are omitted only when absent from the source, so the operation is idempotent.
    normalized: dict[str, object] = CONVERTER.unstructure(relation)
    return {key: item for key, item in normalized.items() if key in record or item}


def migrate_relationships(document: Mapping[str, object], field: str) -> dict[str, object]:
    """
    Replace one relationship collection in a new document without editing its source.

    Args:
        document (Mapping[str, object]): Decoded network or cluster document.
        field (str): Existing edge collection, either extra_edges or edges.

    Returns:
        dict[str, object]: Independent top-level copy with normalized relationship records.

    Raises:
        ContractError: The selected collection or any relationship is unsupported.
    """
    if field not in {"extra_edges", "edges"}:
        raise ContractError("Unsupported relationship collection")
    values = document.get(field, [])
    if not isinstance(values, list):
        raise ContractError("Relationship collection must be a JSON array")
    return {**document, field: [_relationship(value) for value in values]}
