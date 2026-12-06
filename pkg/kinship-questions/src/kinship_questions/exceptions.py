"""
Define actionable questionnaire diagnostics without including research payloads.
"""

from __future__ import annotations


class QuestionError(ValueError):
    """
    Report invalid questionnaire state, evidence or a stale response.
    """
