"""
Reconcile the complete question matrix and enforce evidence-bound completion.
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from importlib.resources import files
from pathlib import Path
from typing import TYPE_CHECKING

from attrs import frozen
from kinship.paths import data_root
from kinship.schema import Codec
from kinship.serialization import CONVERTER

from kinship_questions.context import Context, digest, evidence_digest, load_context
from kinship_questions.exceptions import QuestionError
from kinship_questions.models import RESOLVED, Evidence, Progress, Question, Record, Response
from kinship_questions.storage import append_records, atomic_write, locked, read_journal

if TYPE_CHECKING:
    from collections.abc import Sequence

LOGGER = logging.getLogger(__name__)
Key = tuple[str, str]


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


@frozen
class State:
    """
    Bind a current graph and catalog to the retained recovery journal.

    Attributes:
        context (Context): Complete graph observations.
        questions (tuple[Question, ...]): Common questions in declared order.
        history (tuple[Record, ...]): All durable response revisions.
        latest (dict[Key, Record]): Most recent revision for every historical pair.
        current (frozenset[Key]): Pairs whose context, question and cited bytes still agree.
    """

    context: Context
    questions: tuple[Question, ...]
    history: tuple[Record, ...]
    latest: dict[Key, Record]
    current: frozenset[Key]

    def pairs(self) -> tuple[Key, ...]:
        """
        Return the complete matrix, including isolated and restricted people.

        Returns:
            tuple[Key, ...]: Every person and question in stable traversal order.
        """
        return tuple((person, question.id) for person in self.context.people for question in self.questions)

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
        total = len(self.context.people) * len(self.questions)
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


def validate_response(response: Response, context: Context, question: Question, *, current: bool = True) -> None:
    """
    Enforce outcome criteria and optional freshness without claiming evidence is true.

    Args:
        response (Response): Typed finding being checked.
        context (Context): Current owning graph and research scope.
        question (Question): The declared common obligation.
        current (bool): Whether to reject mismatched context, question and source digests.

    Returns:
        None: Completes only for structurally adequate evidence and scope.

    Raises:
        QuestionError: References, freshness, scope or required evidence fields are invalid.
    """
    person = context.people.get(response.person_id)
    if person is None or response.question_id != question.id:
        raise QuestionError("Response person or question is not in the active matrix")
    if not response.findings.strip():
        raise QuestionError("Every response requires question-specific findings")
    if current and (response.context_digest != person.digest or response.question_digest != digest(CONVERTER.unstructure(question))):
        raise QuestionError("Stale response: read the current question and person context again")

    # Privacy restrictions are input policy, never overridden by a completion goal.
    restricted = not person.profile.search_allowed and question.scope == "historical"
    if restricted and response.status not in {"pending", "blocked", "scope-limited"}:
        raise QuestionError("Historical research is outside this person's recorded scope")
    if response.status == "scope-limited":
        if not restricted or response.rationale != person.profile.reason:
            raise QuestionError("Scope-limited requires the exact existing restriction reason")
    if response.status in RESOLVED and (not response.evidence or not response.coverage.strip()):
        raise QuestionError("Resolved responses require reviewed evidence and actual coverage")
    if response.status in {"dead-end", "not-applicable", "scope-limited"} and not response.rationale.strip():
        raise QuestionError("This disposition requires an explicit rationale")
    if response.status in {"pending", "partial", "blocked", "dead-end"} and not response.next_step.strip():
        raise QuestionError("Unfinished work and documented dead ends require a concrete next step")
    references = [item.reference for item in response.evidence]
    if len(references) != len(set(references)):
        raise QuestionError("Duplicate evidence references in one response")
    for evidence in response.evidence:
        if not evidence.detail.strip():
            raise QuestionError("Evidence needs specific support or an observed limitation")
        if current and evidence.sha256 != evidence_digest(context.root, evidence.reference):
            raise QuestionError("Cited evidence changed; review the current source before recording")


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
    path = context.root / "research/questions/catalog.json"
    if not path.exists():
        raise QuestionError("Questionnaire is not initialized; run sync with an explicit --root")
    questions = Codec(tuple[Question, ...]).read(path)
    validate_catalog(questions)
    by_id = {question.id: question for question in questions}
    history = read_journal(context.root)
    if any(record.response.question_id not in by_id for record in history):
        raise QuestionError("Previously asked questions cannot be silently removed from the catalog")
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
    return State(context, questions, history, latest, frozenset(current))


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


def seed_retained(root: Path) -> int:
    """
    Import recorded names, scope and next steps without inventing historical answers.

    Only untouched initialization rows and unchanged bundled questions qualify.
    Historical questions outside an existing search restriction get an explicit
    scope-limited disposition; unsupported historical questions remain pending.

    Args:
        root (Path): Explicit editable archive with existing reviewed profiles.

    Returns:
        int: Imported revisions, with manual and stale work preserved.
    """
    from kinship.models import Profile

    synchronize(root)
    archive = data_root(root)
    with locked(archive):
        state = load_state(archive)
        defaults = {
            question.id: question
            for question in Codec(tuple[Question, ...]).decode(json.loads(files("kinship_questions").joinpath("catalog.json").read_text()))
        }
        indexes = {
            profile.person_id: index for index, profile in enumerate(Codec(tuple[Profile, ...]).read(archive / "research/people.json"))
        }
        changes: list[Response] = []
        for person_id, person in state.context.people.items():
            reference = f"research/people.json#/{indexes[person_id]}"
            evidence = Evidence(
                reference, "Existing reviewed profile, its recorded identity scope and next steps.", evidence_digest(archive, reference)
            )
            for question in state.questions:
                key = (person_id, question.id)
                previous = state.latest[key]
                if previous.actor != "kinship-questions:sync" or key not in state.current or question != defaults.get(question.id):
                    continue
                status: str = "answered"
                rationale = ""
                findings = ""
                citations: tuple[Evidence, ...] = (evidence,)
                if not person.profile.search_allowed and question.scope == "historical":
                    status = "scope-limited"
                    rationale = person.profile.reason
                    findings = "Historical investigation is outside the person's existing approved research scope. " + rationale
                elif question.id == "identity.scope":
                    findings = (
                        "Public historical research is permitted within the archive's existing restrictions."
                        if person.profile.search_allowed
                        else person.profile.reason
                    )
                elif question.id == "identity.names":
                    findings = (
                        f"Recorded name: {person.person.name}. Identity status: {person.person.status}. "
                        + "Recorded aliases: "
                        + (", ".join(person.profile.aliases) or "none recorded")
                        + ". This imports the current recorded identity; it does not establish additional aliases or resolve namesakes."
                    )
                    citations += tuple(
                        Evidence(
                            filename,
                            "Retained graph identity labels, without inferred genealogical facts.",
                            evidence_digest(archive, filename),
                        )
                        for filename in ("family.json", "studies/network-overrides.json", "studies/fackler-leads/relationships.json")
                    )
                elif question.id == "evidence.next-record" and person.profile.next_steps:
                    findings = "Current recorded follow-up: " + " ".join(person.profile.next_steps)
                if findings:
                    # Decode through the same contract used for external research input.
                    response = Codec(Response).decode(
                        {
                            "person_id": person_id,
                            "question_id": question.id,
                            "context_digest": person.digest,
                            "question_digest": digest(CONVERTER.unstructure(question)),
                            "status": status,
                            "findings": findings,
                            "evidence": CONVERTER.unstructure(citations),
                            "coverage": "Imported only the retained local profile and graph; no external search was performed.",
                            "rationale": rationale,
                            "expected_revision": previous.sequence,
                        }
                    )
                    validate_response(response, state.context, question)
                    changes.append(response)
        return append_records(archive, state.history, changes, "kinship-questions:retained-import")
