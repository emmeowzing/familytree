"""
Expose resumable questions, evidence insertion and a foreground completion gate.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from kinship_questions.engine import Key, State

LOGGER = logging.getLogger("kinship_questions")


class Options(argparse.Namespace):
    """
    Declare parsed command fields without loading graph or storage runtimes for help.
    """

    root: Path | None
    debug: bool
    handler: Callable[[Options], int]
    person: str | None
    question: str | None
    status: str | None
    limit: int
    offset: int
    input: Path
    actor: str
    reference: str
    detail: str
    kind: str
    output: Path | None
    check: bool


def emit(value: object) -> None:
    """
    Emit one complete JSON value and flush it before waiting for input.

    Args:
        value (object): JSON-compatible output.

    Returns:
        None: Writes machine-readable stdout, without diagnostic messages.
    """
    print(json.dumps(value, ensure_ascii=True, sort_keys=True), flush=True)


def root_for(options: Options, *, write: bool = False) -> Path:
    """
    Resolve bundled reads or require explicit ownership before any mutation.

    Args:
        options (Options): Parsed root selection.
        write (bool): Whether an explicit editable root is required.

    Returns:
        Path: Existing resolved archive.

    Raises:
        ValueError: A mutation lacks --root.
    """
    from kinship.paths import bundled_root, data_root

    if write and options.root is None:
        raise ValueError("Writes require --root pointing at the existing editable archive")
    return data_root(options.root) if options.root is not None else bundled_root()


def question_view(state: State, key: Key) -> dict[str, object]:
    """
    Present one obligation, its retained context and a fingerprinted response template.

    Args:
        state (State): Complete current state.
        key (Key): Existing person and question pair.

    Returns:
        dict[str, object]: Question packet including full-graph progress and previous result.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.context import digest
    from kinship_questions.models import Response

    person_id, question_id = key
    person = state.context.people[person_id]
    question = next(question for question in state.questions if question.id == question_id)
    template = Response(
        person_id,
        question_id,
        person.digest,
        digest(CONVERTER.unstructure(question)),
        "partial",
        "",
        next_step="",
        expected_revision=state.latest[key].sequence if key in state.latest else 0,
    )
    return {
        "type": "question",
        "question": CONVERTER.unstructure(question),
        "context": person.payload,
        "previous": CONVERTER.unstructure(state.latest[key]) if key in state.latest else None,
        "stale": key in state.latest and key not in state.current,
        "response_template": CONVERTER.unstructure(template),
        "progress": CONVERTER.unstructure(state.progress()),
    }


def sync_command(options: Options) -> int:
    """
    Insert all missing obligations without claiming they were researched.

    Args:
        options (Options): Explicit root selection.

    Returns:
        int: Zero after durable synchronization, independent of research completeness.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.engine import synchronize

    emit(CONVERTER.unstructure(synchronize(root_for(options, write=True))))
    return 0


def status_command(options: Options) -> int:
    """
    Report full progress, optionally refusing completion while anything remains open.

    Args:
        options (Options): Root and completion-check mode.

    Returns:
        int: One for an incomplete check, otherwise zero after valid state inspection.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.engine import load_state

    progress = load_state(root_for(options)).progress()
    emit(CONVERTER.unstructure(progress))
    return int(options.check and not progress.complete)


def seed_command(options: Options) -> int:
    """
    Import supported local names, privacy scope and next steps into untouched rows.

    Args:
        options (Options): Explicit editable archive.

    Returns:
        int: Zero after reporting the number of imported findings.
    """
    from kinship_questions.engine import seed_retained

    emit({"inserted": seed_retained(root_for(options, write=True))})
    return 0


def list_command(options: Options) -> int:
    """
    Page through obligations without allowing filters to narrow the completion gate.

    Args:
        options (Options): Person, question, status and pagination filters.

    Returns:
        int: Zero after emitting the selected page and full progress.

    Raises:
        ValueError: A selector is unknown or pagination is out of bounds.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.engine import load_state

    state = load_state(root_for(options))
    if options.person is not None and options.person not in state.context.people:
        raise ValueError("Unknown person selector")
    if options.question is not None and options.question not in {question.id for question in state.questions}:
        raise ValueError("Unknown question selector")
    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    rows = []
    for key in state.pairs():
        record = state.latest.get(key)
        status = "missing" if record is None else "stale" if key not in state.current else record.response.status
        if (
            (options.person is None or key[0] == options.person)
            and (options.question is None or key[1] == options.question)
            and (options.status is None or status == options.status)
        ):
            rows.append({"person_id": key[0], "question_id": key[1], "status": status})
    emit(
        {
            "progress": CONVERTER.unstructure(state.progress()),
            "matches": len(rows),
            "items": rows[options.offset : options.offset + options.limit],
        }
    )
    return 0


def show_command(options: Options) -> int:
    """
    Show one exact obligation or the oldest unresolved pair with its local context.

    Args:
        options (Options): Optional exact pair; absent selectors request next work.

    Returns:
        int: Zero after emitting a question packet or a complete progress report.

    Raises:
        ValueError: Only one selector is supplied or the requested pair is unknown.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.engine import load_state

    state = load_state(root_for(options))
    if options.person is not None or options.question is not None:
        key = (options.person, options.question)
        if options.person is None or options.question is None or key not in state.pairs():
            raise ValueError("show requires one known --person and --question pair")
        emit(question_view(state, (options.person, options.question)))
    elif state.unresolved():
        emit(question_view(state, state.unresolved()[0]))
    else:
        emit({"type": "complete", "progress": CONVERTER.unstructure(state.progress())})
    return 0


def record_command(options: Options) -> int:
    """
    Commit a schema-validated batch of reviewed question responses.

    Args:
        options (Options): Explicit root, input JSON array and acting researcher.

    Returns:
        int: Zero after an atomic insertion or identical retry.
    """
    from kinship.schema import Codec

    from kinship_questions.engine import record_responses
    from kinship_questions.models import Response

    rows = Codec(tuple[Response, ...]).read(options.input)
    emit({"inserted": record_responses(root_for(options, write=True), rows, options.actor)})
    return 0


def evidence_command(options: Options) -> int:
    """
    Bind an actually reviewed local reference to its current digest.

    Args:
        options (Options): Source ID or local reference and specific review detail.

    Returns:
        int: Zero after emitting a fingerprinted evidence object.

    Raises:
        ValueError: The review detail is empty.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.context import evidence_digest
    from kinship_questions.models import Evidence

    if not options.detail.strip():
        raise ValueError("Evidence requires a specific --detail")
    emit(CONVERTER.unstructure(Evidence(options.reference, options.detail, evidence_digest(root_for(options), options.reference))))
    return 0


def history_command(options: Options) -> int:
    """
    Display bounded historical revisions without changing current answers.

    Args:
        options (Options): Optional person/question filters and pagination.

    Returns:
        int: Zero after emitting the selected revisions and match count.

    Raises:
        ValueError: Pagination is out of bounds.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.storage import read_journal

    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    rows = [
        row
        for row in reversed(read_journal(root_for(options)))
        if (options.person is None or row.response.person_id == options.person)
        and (options.question is None or row.response.question_id == options.question)
    ]
    emit({"matches": len(rows), "items": CONVERTER.unstructure(rows[options.offset : options.offset + options.limit])})
    return 0


def catalog_command(options: Options) -> int:
    """
    Read the complete current question catalog.

    Args:
        options (Options): Existing archive selection.

    Returns:
        int: Zero after emitting all definitions.
    """
    from kinship.serialization import CONVERTER

    from kinship_questions.engine import load_state

    emit(CONVERTER.unstructure(load_state(root_for(options)).questions))
    return 0


def catalog_put_command(options: Options) -> int:
    """
    Add or revise shared questions and discover newly required pairs.

    Args:
        options (Options): Explicit archive and JSON array of definitions.

    Returns:
        int: Zero after persisting valid catalog changes and pending obligations.
    """
    from kinship.schema import Codec

    from kinship_questions.engine import put_questions
    from kinship_questions.models import Question

    emit({"changed": put_questions(root_for(options, write=True), Codec(tuple[Question, ...]).read(options.input))})
    return 0


def catalog_history_command(options: Options) -> int:
    """
    Show retained question definitions, including criteria superseded by revisions.

    Args:
        options (Options): Archive, optional question filter and bounded pagination.

    Returns:
        int: Zero after emitting retained definitions with their digests.

    Raises:
        ValueError: Pagination is outside the supported range.
    """
    from kinship.schema import Codec
    from kinship.serialization import CONVERTER

    from kinship_questions.models import Question

    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    rows = []
    for path in sorted((root_for(options) / "research/questions/definitions").glob("*.json")):
        definition = Codec(Question).read(path)
        if options.question is None or definition.id == options.question:
            rows.append({"digest": path.stem, "question": CONVERTER.unstructure(definition)})
    emit({"matches": len(rows), "items": rows[options.offset : options.offset + options.limit]})
    return 0


def schema_command(options: Options) -> int:
    """
    Generate, save or check schemas compiled from the authoritative attrs models.

    Args:
        options (Options): Schema kind, optional file destination and check mode.

    Returns:
        int: One for stale committed schema output, otherwise zero.

    Raises:
        ValueError: Check mode is requested without an explicit file.
    """
    from kinship.schema import schema_for

    from kinship_questions.models import Question, Record, Response
    from kinship_questions.storage import atomic_write

    targets = {"catalog": tuple[Question, ...], "responses": tuple[Response, ...], "record": Record}
    schema = schema_for(targets[options.kind])
    payload = json.dumps(schema, indent=2, sort_keys=True) + "\n"
    if options.output is None:
        if options.check:
            raise ValueError("schema --check requires --output")
        emit(schema)
    elif options.check:
        return int(not options.output.exists() or options.output.read_text() != payload)
    else:
        atomic_write(options.output, payload)
        LOGGER.info("Wrote %s schema", options.kind)
    return 0


def run_command(options: Options) -> int:
    """
    Block in the foreground for JSON responses until the full matrix is resolved.

    Each input line is one response object for the emitted question. Failed input
    never advances completion. EOF and interruption preserve progress and return
    a failing exit code; no shell command chained with && can run after that exit.

    Args:
        options (Options): Explicit archive and actual acting researcher.

    Returns:
        int: Zero only for full current completion, or one for interrupted input.
    """
    from kinship.schema import Codec
    from kinship.serialization import CONVERTER

    from kinship_questions.engine import load_state, record_responses, synchronize
    from kinship_questions.models import Response

    root = root_for(options, write=True)
    synchronize(root)
    while True:
        state = load_state(root)
        if state.progress().by_status.get("missing", 0):
            synchronize(root)
            state = load_state(root)
        unresolved = state.unresolved()
        if not unresolved:
            emit({"type": "complete", "progress": CONVERTER.unstructure(state.progress())})
            LOGGER.info("Every current person/question pair satisfies the completion policy")
            return 0
        key = unresolved[0]
        emit(question_view(state, key))
        LOGGER.info("Waiting for one JSON response; %d of %d obligations remain", len(unresolved), len(state.pairs()))
        line = sys.stdin.readline()
        if not line:
            LOGGER.warning("Input ended before completion; all committed progress is retained")
            emit({"type": "incomplete", "progress": CONVERTER.unstructure(state.progress())})
            return 1
        try:
            response = Codec(Response).decode(json.loads(line))
            if (response.person_id, response.question_id) != key:
                LOGGER.error("Response must address the emitted person and question")
                continue
            record_responses(root, (response,), options.actor)
        except ValueError as error:
            LOGGER.error("Response rejected: %s", error)


def add_filters(parser: argparse.ArgumentParser) -> None:
    """
    Register shared read-only selectors and bounded pagination once per command.

    Args:
        parser (argparse.ArgumentParser): Owned leaf parser.

    Returns:
        None: Adds arguments without loading research or storage.
    """
    parser.add_argument("--person")
    parser.add_argument("--question")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--offset", type=int, default=0)


def build_parser() -> argparse.ArgumentParser:
    """
    Compose required command groups with typed leaf handlers and lazy runtime imports.

    Returns:
        argparse.ArgumentParser: Fresh standalone parser with no filesystem effects.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Existing editable Kinship checkout or archive; required for writes")
    parser.add_argument("--debug", action="store_true", help="Enable diagnostic audit logging on stderr")
    commands = parser.add_subparsers(required=True)
    commands.add_parser("sync", help="Insert missing person/question pairs and preserve earlier progress").set_defaults(
        handler=sync_command
    )
    commands.add_parser("seed", help="Import retained names, scope and next steps; leave historical gaps open").set_defaults(
        handler=seed_command
    )
    commands.add_parser("status", help="Report full current coverage").set_defaults(handler=status_command, check=False)
    commands.add_parser("check", help="Exit 1 unless all current obligations are resolved").set_defaults(handler=status_command, check=True)
    commands.add_parser("validate", help="Validate stored contracts; unfinished research is allowed").set_defaults(
        handler=status_command, check=False
    )
    listing = commands.add_parser("list", help="Page or filter obligations without changing the full completion gate")
    listing.set_defaults(handler=list_command)
    add_filters(listing)
    listing.add_argument(
        "--status", choices=["missing", "stale", "pending", "partial", "blocked", "answered", "dead-end", "not-applicable", "scope-limited"]
    )
    show = commands.add_parser("show", help="Show one question, local evidence and a response template")
    show.add_argument("--person", required=True)
    show.add_argument("--question", required=True)
    show.set_defaults(handler=show_command)
    commands.add_parser("next", help="Show the oldest unresolved question").set_defaults(handler=show_command, person=None, question=None)
    record = commands.add_parser("record", help="Insert an atomic batch of reviewed findings")
    record.add_argument("--input", type=Path, required=True)
    record.add_argument("--actor", required=True)
    record.set_defaults(handler=record_command)
    evidence = commands.add_parser("evidence", help="Fingerprint a registered source or archive-local file")
    evidence.add_argument("--reference", required=True)
    evidence.add_argument("--detail", required=True)
    evidence.set_defaults(handler=evidence_command)
    history = commands.add_parser("history", help="Read prior progress and answer revisions")
    add_filters(history)
    history.set_defaults(handler=history_command)
    catalog = commands.add_parser("catalog", help="Read or extend the common question catalog")
    catalog_commands = catalog.add_subparsers(required=True)
    catalog_commands.add_parser("list").set_defaults(handler=catalog_command)
    catalog_history = catalog_commands.add_parser("history", help="Read retained prompts and acceptance criteria")
    catalog_history.add_argument("--question")
    catalog_history.add_argument("--limit", type=int, default=25)
    catalog_history.add_argument("--offset", type=int, default=0)
    catalog_history.set_defaults(handler=catalog_history_command)
    catalog_put = catalog_commands.add_parser("put", help="Add or revise questions without removing earlier obligations")
    catalog_put.add_argument("--input", type=Path, required=True)
    catalog_put.set_defaults(handler=catalog_put_command)
    schema = commands.add_parser("schema", help="Generate or check a model-derived schema")
    schema.add_argument("--kind", choices=["catalog", "responses", "record"], required=True)
    schema.add_argument("--output", type=Path)
    schema.add_argument("--check", action="store_true")
    schema.set_defaults(handler=schema_command)
    run = commands.add_parser("run", help="Block for responses until every person and question is resolved")
    run.add_argument("--actor", required=True)
    run.set_defaults(handler=run_command)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse once and dispatch one leaf, preserving incomplete and interrupted exit codes.

    Args:
        argv (Sequence[str] | None): Explicit arguments or process arguments when absent.

    Returns:
        int: Zero for success, one for incomplete, two for invalid state or 130 for interruption.
    """
    options = build_parser().parse_args(argv, namespace=Options())
    logging.basicConfig(level=logging.DEBUG if options.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting questionnaire command")
    try:
        result = options.handler(options)
    except KeyboardInterrupt:
        LOGGER.warning("Interrupted; committed progress is retained")
        return 130
    except (OSError, ValueError) as error:
        LOGGER.error("Questionnaire stopped: %s", error)
        return 2
    LOGGER.info("Questionnaire command finished with exit code %d", result)
    return result


if __name__ == "__main__":
    sys.exit(main())
