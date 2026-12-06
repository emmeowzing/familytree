"""
Own question, answer, progress and evidence contracts independently of rendering.
"""

from __future__ import annotations

from typing import Literal

from attrs import field, frozen

Status = Literal["pending", "partial", "blocked", "answered", "dead-end", "not-applicable", "scope-limited"]
RESOLVED: frozenset[str] = frozenset({"answered", "dead-end", "not-applicable", "scope-limited"})


@frozen
class Question:
    """
    Define an obligation whose assignment is owned by its containing catalog.

    Attributes:
        id (str): Stable question identifier.
        topic (str): Research domain used for filtering and navigation.
        prompt (str): Question asked independently for each person.
        criteria (str): Evidence and coverage needed to resolve this question.
        scope (Literal["identity", "historical"]): Whether the name-only privacy restriction applies.
    """

    id: str = field(metadata={"minLength": 1, "pattern": "^[a-z][a-z0-9.-]*$"})
    topic: str = field(metadata={"minLength": 1})
    prompt: str = field(metadata={"minLength": 1})
    criteria: str = field(metadata={"minLength": 1})
    scope: Literal["identity", "historical"] = "historical"


@frozen
class PersonalQuestions:
    """
    Add evidence-led questions for one person without replacing shared obligations.

    Attributes:
        person_id (str): Existing independent identity receiving these questions.
        questions (tuple[Question, ...]): Additional definitions with globally unique IDs.
    """

    person_id: str = field(metadata={"minLength": 1})
    questions: tuple[Question, ...] = field(metadata={"minItems": 1})


@frozen
class Evidence:
    """
    Bind a finding to a registered source or retained local research material.

    Attributes:
        reference (str): Registered source ID or archive-relative file, optionally with a selector.
        detail (str): Specific support or observed limitation, in reviewed paraphrase.
        sha256 (str): Current referenced bytes, supplied by show and verified when recording.
    """

    reference: str = field(metadata={"minLength": 1})
    detail: str = field(metadata={"minLength": 1})
    sha256: str = field(metadata={"pattern": "^[a-f0-9]{64}$"})


@frozen
class Response:
    """
    Capture reviewed findings without inferring truth from a completion status.

    Attributes:
        person_id (str): Independent graph identity.
        question_id (str): Catalog obligation being answered.
        context_digest (str): Exact person context read before preparing this response.
        question_digest (str): Exact question and acceptance criteria read by the researcher.
        status (Status): Outcome, with dead ends and scope limits distinct from facts.
        findings (str): Question-specific answer or explicit research result.
        evidence (tuple[Evidence, ...]): Source bindings actually reviewed.
        coverage (str): What was checked, including dates, queries, pages or local record scope.
        next_step (str): Concrete follow-up for a partial result, blocker or documented dead end.
        rationale (str): Why a dead end, nonapplicability or scope limit is justified.
        expected_revision (int): Latest response revision read before editing; zero means no earlier response.
    """

    person_id: str
    question_id: str
    context_digest: str
    question_digest: str
    status: Status
    findings: str
    evidence: tuple[Evidence, ...] = ()
    coverage: str = ""
    next_step: str = ""
    rationale: str = ""
    expected_revision: int = field(default=0, metadata={"minimum": 0})


@frozen
class Record:
    """
    Preserve one immutable revision in the ordered recovery journal.

    Attributes:
        sequence (int): Contiguous journal revision beginning at one.
        recorded_at (str): UTC time when the local operation actually committed.
        actor (str): Explicit researcher or deterministic initialization actor.
        response (Response): Answer revision, retaining previous revisions in earlier rows.
    """

    sequence: int = field(metadata={"minimum": 1})
    recorded_at: str
    actor: str
    response: Response


@frozen
class Progress:
    """
    Report full current coverage, never just the selected display page.

    Attributes:
        people (int): All independent identities, including disconnected candidates.
        questions (int): Unique shared and person-specific definitions.
        total (int): Full shared matrix plus every person-specific obligation.
        resolved (int): Current accepted dispositions under the declared policy.
        remaining (int): Missing, stale or unfinished obligations.
        stale (int): Previously recorded answers invalidated by changed inputs.
        by_status (dict[str, int]): Counts distinguishing answers, dead ends and restrictions.
        journal_records (int): All retained revisions, including inactive identities/questions.
        complete (bool): True only when every active pair has a current accepted disposition.
    """

    people: int
    questions: int
    total: int
    resolved: int
    remaining: int
    stale: int
    by_status: dict[str, int]
    journal_records: int
    complete: bool
