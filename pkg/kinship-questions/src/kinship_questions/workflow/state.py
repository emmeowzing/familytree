"""
Reconcile source context and response history into complete questionnaire coverage.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from attrs import field, frozen
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import RESOLVED, Progress, Question, Record
from kinship_questions.exceptions import QuestionError
from kinship_questions.storage.journal import read_journal
from kinship_questions.workflow.context import Context, digest, evidence_digest, load_context

if TYPE_CHECKING:
    pass

from kinship_questions.storage.catalog import read_catalog, read_personal, validate_catalog
from kinship_questions.workflow.validation import validate_response

__all__ = ["Key", "State", "load_state"]

Key = tuple[str, str]


@frozen
class State:
    """
    Bind a current graph and catalog to the retained recovery journal.

    Attributes:
        context (Context): Complete graph observations.
        questions (tuple[Question, ...]): Shared definitions followed by person-specific definitions.
        history (tuple[Record, ...]): All durable response revisions.
        latest (dict[Key, Record]): Most recent revision for every historical pair.
        current (frozenset[Key]): Pairs whose context, question and cited bytes still agree.
        owners (dict[str, str]): Person-specific question IDs mapped to their sole subject.
    """

    context: Context
    questions: tuple[Question, ...]
    history: tuple[Record, ...]
    latest: dict[Key, Record]
    current: frozenset[Key]
    owners: dict[str, str] = field(factory=dict)

    def pairs(self) -> tuple[Key, ...]:
        """
        Return the complete matrix, including isolated and restricted people.

        Returns:
            tuple[Key, ...]: Full shared matrix and personal additions in stable traversal order.
        """
        return tuple(
            (person, question.id)
            for person in self.context.people
            for question in self.questions
            if self.owners.get(question.id, person) == person
        )

    def unresolved(self) -> tuple[Key, ...]:
        """
        Rotate unfinished work by last committed revision to avoid starving nodes.

        Returns:
            tuple[Key, ...]: All missing, stale or unfinished pairs, oldest updates first.
        """
        pairs = [key for key in self.pairs() if key not in self.current or self.latest[key].response.status not in RESOLVED]
        return tuple(sorted(pairs, key=lambda key: self.latest[key].sequence if key in self.latest else 0))

    def progress(self) -> Progress:
        """
        Count full-graph completion independently of any display filters.

        Returns:
            Progress: Current counts with dead ends and scope limits separated.
        """
        counts: Counter[str] = Counter()
        for key in self.pairs():
            if key not in self.latest:
                counts["missing"] += 1
            elif key not in self.current:
                counts["stale"] += 1
            else:
                counts[self.latest[key].response.status] += 1
        resolved = sum(counts[status] for status in RESOLVED)
        total = len(self.pairs())
        return Progress(
            len(self.context.people),
            len(self.questions),
            total,
            resolved,
            total - resolved,
            counts["stale"],
            dict(sorted(counts.items())),
            len(self.history),
            total == resolved,
        )


def load_state(root: Path) -> State:
    """
    Recompute coverage from authoritative current inputs without performing writes.

    Args:
        root (Path): Existing archive or repository.

    Returns:
        State: Complete coverage and stale classifications.

    Raises:
        QuestionError: Initialization is missing, catalog obligations were removed or current records are invalid.
    """
    context = load_context(root)
    common = read_catalog(context.root)
    personal = read_personal(context.root)
    if any(group.person_id not in context.people for group in personal):
        raise QuestionError("Person-specific questions require an existing independent person")
    questions = common + tuple(question for group in personal for question in group.questions)
    validate_catalog(questions)
    owners = {question.id: group.person_id for group in personal for question in group.questions}
    by_id = {question.id: question for question in questions}
    history = read_journal(context.root)
    if any(record.response.question_id not in by_id for record in history):
        raise QuestionError("Previously asked questions cannot be silently removed from the catalog")
    if any(owners.get(record.response.question_id, record.response.person_id) != record.response.person_id for record in history):
        raise QuestionError("Previously asked questions cannot be reassigned to another person")
    for identity, question_id in {(row.response.question_digest, row.response.question_id) for row in history}:
        snapshot = context.root / "research/questions/definitions" / f"{identity}.json"
        if len(identity) != 64 or any(character not in "0123456789abcdef" for character in identity) or not snapshot.is_file():
            raise QuestionError("A progress record has no retained question definition")
        definition = Codec(Question).read(snapshot)
        if definition.id != question_id or digest(CONVERTER.unstructure(definition)) != identity:
            raise QuestionError("A retained question definition does not match its recorded digest")
    latest = {(record.response.person_id, record.response.question_id): record for record in history}
    current: set[Key] = set()
    source_cache: dict[str, str | None] = {}
    for key, record in latest.items():
        person_id, question_id = key
        if person_id not in context.people:
            continue
        response = record.response
        question = by_id[question_id]
        if response.context_digest != context.people[person_id].digest or response.question_digest != digest(
            CONVERTER.unstructure(question)
        ):
            continue
        validate_response(response, context, question, current=False)
        for evidence in response.evidence:
            if evidence.reference not in source_cache:
                try:
                    source_cache[evidence.reference] = evidence_digest(context.root, evidence.reference)
                except (OSError, QuestionError):
                    source_cache[evidence.reference] = None
        if all(source_cache[item.reference] == item.sha256 for item in response.evidence):
            current.add(key)
    return State(context, questions, history, latest, frozenset(current), owners)
