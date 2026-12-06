"""
Inspect and revise common questions or export their model-derived schemas.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

from kinship_questions.cli.options import Options, emit, root_for

LOGGER = logging.getLogger("kinship_questions")

__all__ = ["catalog_command", "catalog_put_command", "catalog_history_command", "schema_command"]


def catalog_command(options: Options) -> int:
    """
    Read the complete current question catalog.

    Args:
        options (Options): Existing archive selection.

    Returns:
        int: Zero after emitting all definitions.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.state import load_state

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
    from kinship.storage.schema import Codec

    from kinship_questions.domain.models import Question
    from kinship_questions.workflow.mutations import put_questions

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
    from kinship.storage.schema import Codec
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.domain.models import Question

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
    from kinship.storage.schema import schema_for

    from kinship_questions.domain.models import Question, Record, Response
    from kinship_questions.storage.journal import atomic_write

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
