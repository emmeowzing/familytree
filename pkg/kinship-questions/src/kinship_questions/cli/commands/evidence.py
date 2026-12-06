"""
Fingerprint cited evidence and submit reviewed response batches.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

from kinship_questions.cli.options import Options, emit, root_for

__all__ = ["record_command", "evidence_command"]


def record_command(options: Options) -> int:
    """
    Commit a schema-validated batch of reviewed question responses.

    Args:
        options (Options): Explicit root, input JSON array and acting researcher.

    Returns:
        int: Zero after an atomic insertion or identical retry.
    """
    from kinship.storage.schema import Codec

    from kinship_questions.domain.models import Response
    from kinship_questions.workflow.mutations import record_responses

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
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.domain.models import Evidence
    from kinship_questions.workflow.context import evidence_digest

    if not options.detail.strip():
        raise ValueError("Evidence requires a specific --detail")
    emit(CONVERTER.unstructure(Evidence(options.reference, options.detail, evidence_digest(root_for(options), options.reference))))
    return 0
