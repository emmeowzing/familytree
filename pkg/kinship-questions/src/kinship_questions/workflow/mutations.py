"""
Synchronize obligations and atomically record reviewed question or response changes.
"""

from __future__ import annotations

import json
import logging
from importlib.resources import files
from pathlib import Path
from typing import TYPE_CHECKING

from kinship.storage.paths import data_root
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import Progress, Question, Response
from kinship_questions.exceptions import QuestionError
from kinship_questions.storage.journal import append_records, atomic_write, locked
from kinship_questions.workflow.context import digest

if TYPE_CHECKING:
    from collections.abc import Sequence

from kinship_questions.storage.catalog import retain_definitions, validate_catalog
from kinship_questions.workflow.state import Key, load_state
from kinship_questions.workflow.validation import validate_response

LOGGER = logging.getLogger(__name__)

__all__ = ["synchronize", "record_responses", "put_questions"]


def synchronize(root: Path) -> Progress:
    """
    Insert pending records for every new person/question pair and preserve all prior work.

    Args:
        root (Path): Explicit editable repository or archive.

    Returns:
        Progress: Full current state after durable initialization or discovery.
    """
    archive = data_root(root)
    with locked(archive):
        path = archive / "research/questions/catalog.json"
        if not path.exists():
            payload = files("kinship_questions").joinpath("catalog.json").read_text(encoding="utf-8")
            questions = Codec(tuple[Question, ...]).decode(json.loads(payload))
            validate_catalog(questions)
            atomic_write(path, payload)
        retain_definitions(archive, Codec(tuple[Question, ...]).read(path))
        state = load_state(archive)
        additions = []
        for person_id, person in state.context.people.items():
            for question in state.questions:
                if (person_id, question.id) not in state.latest:
                    additions.append(
                        Response(
                            person_id,
                            question.id,
                            person.digest,
                            digest(CONVERTER.unstructure(question)),
                            "pending",
                            "No question-specific review has been recorded. Retained local context is available with show.",
                            next_step=question.criteria,
                        )
                    )
        append_records(archive, state.history, additions, "kinship-questions:sync")
    LOGGER.info("Reconciled %d people against %d common questions", len(state.context.people), len(state.questions))
    return load_state(archive).progress()


def record_responses(root: Path, responses: Sequence[Response], actor: str) -> int:
    """
    Validate and commit a batch all-or-nothing, ignoring identical latest revisions.

    Args:
        root (Path): Explicit editable archive.
        responses (Sequence[Response]): Reviewed findings with current input fingerprints.
        actor (str): Explicit actual acting researcher.

    Returns:
        int: Newly committed revisions, zero for an identical retry.

    Raises:
        QuestionError: A batch repeats a pair or contains an invalid or stale response.
    """
    archive = data_root(root)
    with locked(archive):
        state = load_state(archive)
        questions = {question.id: question for question in state.questions}
        seen: set[Key] = set()
        changes: list[Response] = []
        for response in responses:
            key = (response.person_id, response.question_id)
            if key in seen or response.question_id not in questions:
                raise QuestionError("Batch contains a duplicate pair or unknown question")
            seen.add(key)
            validate_response(response, state.context, questions[response.question_id])
            if key not in state.latest or response != state.latest[key].response:
                expected = state.latest[key].sequence if key in state.latest else 0
                if response.expected_revision != expected:
                    raise QuestionError("Another response was committed; read its revision before revising this answer")
                changes.append(response)
        return append_records(archive, state.history, changes, actor)


def put_questions(root: Path, additions: Sequence[Question]) -> int:
    """
    Add or revise obligations without removing previously asked questions.

    Args:
        root (Path): Explicit editable archive.
        additions (Sequence[Question]): New or revised questions; duplicate IDs are rejected.

    Returns:
        int: Number of inserted or changed definitions; affected answers become stale.

    Raises:
        QuestionError: The candidate catalog is invalid or repeats an input ID.
    """
    archive = data_root(root)
    with locked(archive):
        state = load_state(archive)
        if len({question.id for question in additions}) != len(additions):
            raise QuestionError("Question batch repeats an ID")
        merged = {question.id: question for question in state.questions}
        changed = sum(merged.get(question.id) != question for question in additions)
        merged.update((question.id, question) for question in additions)
        validate_catalog(tuple(merged.values()))
        if changed:
            retain_definitions(archive, tuple(merged.values()))
            atomic_write(
                archive / "research/questions/catalog.json", json.dumps(CONVERTER.unstructure(tuple(merged.values())), indent=2) + "\n"
            )
    LOGGER.info("Changed %d common question definitions", changed)
    synchronize(archive)
    return changed
