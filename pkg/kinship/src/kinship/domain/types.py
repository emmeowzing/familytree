"""
Define the controlled evidence and relationship vocabularies.
"""

from __future__ import annotations

from typing import Literal

__all__ = ["EvidenceStatus", "PersonStatus", "RelationshipKind"]

EvidenceStatus = Literal["documented", "transcription-supported", "family-reported", "unresolved"]

PersonStatus = Literal["documented", "transcription-supported", "family-reported", "unresolved", "record-named", "tree-anchor"]

RelationshipKind = Literal[
    "parent-child",
    "biological-parent-child",
    "adoptive-parent-child",
    "foster-parent-child",
    "step-parent-stepchild",
    "guardian-ward",
    "grandparent-grandchild",
    "great-grandparent-great-grandchild",
    "listed-grandchild",
    "sibling",
    "half-sibling",
    "step-sibling",
    "sibling-in-law",
    "cousin",
    "aunt-uncle-niece-nephew",
    "niece-nephew-aunt-uncle",
    "spouse",
    "former-spouse",
    "partner",
    "former-partner",
    "listed-companion",
    "co-resident",
    "household-association",
    "business-associate",
    "possible-same-person",
]
