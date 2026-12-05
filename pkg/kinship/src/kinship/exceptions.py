"""
Define dependency-free diagnostics for malformed or inconsistent archive contracts.
"""

from __future__ import annotations

__all__ = ["ContractError"]


class ContractError(ValueError):
    """
    Report an unsupported shape or broken archive invariant without echoing payloads.
    """
