"""
Validate common questions and retain immutable definition snapshots.
"""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import TYPE_CHECKING

from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import PersonalQuestions, Question
from kinship_questions.exceptions import QuestionError
from kinship_questions.storage.journal import atomic_write
from kinship_questions.workflow.context import digest

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["read_catalog", "read_personal", "source_catalog_path", "validate_catalog", "retain_definitions"]

CATALOG_DIRECTORY = Path("pkg/kinship-questions")
CATALOG_RESOURCE = Path("src/kinship_questions/catalog.json")
PERSONAL_RESOURCE = Path("research/questions/personal.json")


def read_personal(root: Path) -> tuple[PersonalQuestions, ...]:
    """
    Read archive-owned additions without changing the shared package catalog.

    Args:
        root (Path): Resolved archive data owner.

    Returns:
        tuple[PersonalQuestions, ...]: Validated groups, empty for a legacy archive.

    Raises:
        QuestionError: A person is repeated or question IDs/descriptions are invalid.
    """
    path = root / PERSONAL_RESOURCE
    if not path.exists():
        return ()
    groups = Codec(tuple[PersonalQuestions, ...]).read(path)
    if len({group.person_id for group in groups}) != len(groups):
        raise QuestionError("Person-specific catalog repeats a person")
    questions = tuple(question for group in groups for question in group.questions)
    if questions:
        validate_catalog(questions)
    return groups


def source_catalog_path(root: Path) -> Path:
    """
    Locate the selected workspace's question-package owner without using an archive copy.

    Args:
        root (Path): Explicit archive or containing workspace.

    Returns:
        Path: Existing catalog under the nearest declared question package.

    Raises:
        QuestionError: No editable source package exists or its catalog escapes ownership.
    """
    start = root.resolve()
    for parent in (start, *start.parents):
        package = parent / CATALOG_DIRECTORY
        if (package / "pyproject.toml").is_file():
            path = package / CATALOG_RESOURCE
            if not path.is_file() or not path.resolve().is_relative_to(package.resolve()):
                raise QuestionError("The question package needs its own existing catalog resource")
            return path
    raise QuestionError("Catalog edits require an existing kinship-questions source checkout")


def read_catalog(root: Path) -> tuple[Question, ...]:
    """
    Read the sole active catalog from its source package or installed package resource.

    Args:
        root (Path): Selected archive used to locate a sibling source package.

    Returns:
        tuple[Question, ...]: Validated common questions in declared order.

    Raises:
        QuestionError: An obsolete archive catalog remains or definitions are invalid.
    """
    if (root / "research/questions/catalog.json").exists():
        raise QuestionError("Obsolete archive catalog: reconcile it with kinship-questions/catalog.json and retain history before removal")
    try:
        path = source_catalog_path(root)
    except QuestionError:
        # A flat installed archive uses the installed package's definitions. A
        # declared but broken source owner must never silently fall back to them.
        if any((parent / CATALOG_DIRECTORY / "pyproject.toml").is_file() for parent in (root.resolve(), *root.resolve().parents)):
            raise
        payload = files("kinship_questions").joinpath("catalog.json").read_text(encoding="utf-8")
        questions = Codec(tuple[Question, ...]).decode(json.loads(payload))
    else:
        questions = Codec(tuple[Question, ...]).read(path)
    validate_catalog(questions)
    return questions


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
