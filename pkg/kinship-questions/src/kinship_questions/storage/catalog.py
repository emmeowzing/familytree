"""
Validate common questions and retain immutable definition snapshots.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import Question
from kinship_questions.exceptions import QuestionError
from kinship_questions.storage.journal import atomic_write
from kinship_questions.workflow.context import digest

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["validate_catalog", "retain_definitions"]


def validate_catalog(questions: tuple[Question, ...]) -> None:
    """
    Require a nonempty common catalog with stable unique IDs and real criteria.

    Args:
        questions (tuple[Question, ...]): Typed candidate questions.

    Returns:
        None: Completes without changing the catalog.

    Raises:
        QuestionError: Questions are empty, duplicated or have blank descriptions.
    """
    if not questions or len({question.id for question in questions}) != len(questions):
        raise QuestionError("The common catalog must be nonempty with unique question IDs")
    for question in questions:
        if not all(value.strip() for value in (question.id, question.topic, question.prompt, question.criteria)):
            raise QuestionError("Questions require a topic, prompt and acceptance criteria")


def retain_definitions(root: Path, questions: Sequence[Question]) -> None:
    """
    Preserve exact prompts and criteria before their digests enter the progress journal.

    Args:
        root (Path): Editable archive, with the questionnaire writer lock held.
        questions (Sequence[Question]): Reviewed current or proposed definitions.

    Returns:
        None: Writes only new content-addressed snapshots; existing snapshots stay immutable.

    Raises:
        QuestionError: A retained snapshot disagrees with its content identity.
    """
    for question in questions:
        payload = CONVERTER.unstructure(question)
        identity = digest(payload)
        path = root / "research/questions/definitions" / f"{identity}.json"
        if path.exists():
            if Codec(Question).read(path) != question:
                raise QuestionError("A retained question definition changed unexpectedly")
        else:
            atomic_write(path, json.dumps(payload, indent=2) + "\n")
