"""
Commit resumable research revisions atomically under an operating-system lock.
"""

from __future__ import annotations

import fcntl
import json
import logging
import os
import tempfile
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import Record, Response
from kinship_questions.exceptions import QuestionError

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

LOGGER = logging.getLogger(__name__)


@contextmanager
def locked(root: Path) -> Iterator[None]:
    """
    Serialize archive writers with a crash-released local POSIX advisory lock.

    Args:
        root (Path): Archive containing questionnaire state and ignored runtime files.

    Yields:
        None: While this process exclusively owns questionnaire mutations.
    """
    directory = root / ".cache/questions"
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "writer.lock").open("a") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def atomic_write(path: Path, payload: str) -> None:
    """
    Replace one owned UTF-8 file only after all replacement bytes are durable.

    Args:
        path (Path): Destination file; its parent is created when absent.
        payload (str): Complete already validated replacement text.

    Returns:
        None: Syncs the new file and parent directory, preserving existing permissions.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=".questions-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
            if path.exists():
                temporary.chmod(path.stat().st_mode & 0o777)
            temporary.replace(path)
            descriptor = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        finally:
            temporary.unlink(missing_ok=True)


def read_journal(root: Path) -> tuple[Record, ...]:
    """
    Read complete revisions, refusing silent truncation or malformed recovery data.

    Args:
        root (Path): Archive owning research/questions/progress.jsonl.

    Returns:
        tuple[Record, ...]: Ordered immutable revision history, or empty before initialization.

    Raises:
        QuestionError: A journal is malformed, discontinuous or lacks actor/time metadata.
    """
    path = root / "research/questions/progress.jsonl"
    if not path.exists():
        return ()
    records: list[Record] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            record = Codec(Record).decode(json.loads(line))
            observed = datetime.fromisoformat(record.recorded_at)
            if record.sequence != number or observed.tzinfo is None or not record.actor.strip():
                raise QuestionError("Invalid journal metadata")
        except (ValueError, TypeError) as error:
            raise QuestionError(f"Invalid progress journal at line {number}; preserve it for recovery") from error
        records.append(record)
    return tuple(records)


def append_records(root: Path, history: tuple[Record, ...], responses: Sequence[Response], actor: str) -> int:
    """
    Append reviewed revisions as one atomic transaction while the caller holds the lock.

    Args:
        root (Path): Owning archive.
        history (tuple[Record, ...]): Current validated journal read under the same lock.
        responses (Sequence[Response]): Validated changes, with identical latest answers omitted.
        actor (str): Explicit acting researcher, without inferred historical attribution.

    Returns:
        int: Number of newly committed revisions.

    Raises:
        QuestionError: The actor is empty.
    """
    if not actor.strip():
        raise QuestionError("An explicit actor is required")
    if not responses:
        return 0
    observed = datetime.now(UTC).isoformat()
    additions = tuple(Record(len(history) + offset, observed, actor, response) for offset, response in enumerate(responses, 1))
    payload = "".join(
        json.dumps(CONVERTER.unstructure(row), ensure_ascii=True, separators=(",", ":")) + "\n" for row in (*history, *additions)
    )
    atomic_write(root / "research/questions/progress.jsonl", payload)
    LOGGER.info("Committed %d question revisions; journal now has %d records", len(additions), len(history) + len(additions))
    return len(additions)
