"""
Own bounded subprocess execution and validated release provenance.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import subprocess
from pathlib import Path

from attrs import frozen
from cattrs import Converter

from scripts import env
from scripts.ci.exceptions import AutomationError

LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ("kinship-data", "kinship", "kinship-questions")
CONVERTER = Converter(forbid_extra_keys=True)


@frozen
class Provenance:
    """
    Bind the build to its immutable source and declared deliverables.

    Attributes:
        repository (str): Public repository in owner/name form.
        revision (str): Full Git commit hash.
        tag (str): Signed release tag, or empty for a development build.
        version (str): Normalized package version.
        epoch (int): Source commit timestamp used for reproducible packaging.
        artifacts (list[str]): Expected wheel and source archive basenames.
    """

    repository: str
    revision: str
    tag: str
    version: str
    epoch: int
    artifacts: list[str]


def run(
    arguments: list[str],
    *,
    cwd: Path = ROOT,
    input_text: str | None = None,
    environment: dict[str, str] | None = None,
    stream_output: bool = False,
    timeout: int = 600,
) -> str:
    """
    Execute one command without echoing arguments, input, or environment secrets.

    Args:
        arguments (list[str]): Exact program and arguments without a shell.
        cwd (Path): Existing working directory.
        input_text (str | None): Optional text passed through standard input.
        environment (dict[str, str] | None): Explicit child environment or the central snapshot.
        stream_output (bool): Whether to preserve live non-sensitive command output, including failures.
        timeout (int): Maximum execution duration in seconds.

    Returns:
        str: Captured standard output, or an empty string when streamed; stderr is unchanged.

    Raises:
        AutomationError: The program fails, is unavailable, or exceeds its deadline.
    """
    LOGGER.debug("Running %s in %s", Path(arguments[0]).name, cwd.name)
    try:
        completed = subprocess.run(
            arguments,
            cwd=cwd,
            input=input_text,
            env=env if environment is None else environment,
            stdout=None if stream_output else subprocess.PIPE,
            text=True,
            check=True,
            timeout=timeout,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise AutomationError(f"{Path(arguments[0]).name} failed") from error
    return "" if stream_output else completed.stdout


def digest(path: Path) -> str:
    """
    Hash file bytes with bounded memory use.

    Args:
        path (Path): Existing regular file.

    Returns:
        str: Lowercase SHA-256 digest.
    """
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def repository_name(value: str) -> str:
    """
    Validate an explicit GitHub destination without inventing an account.

    Args:
        value (str): Owner/name input.

    Returns:
        str: Validated input.

    Raises:
        AutomationError: The input is not one repository identifier.
    """
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", value) is None:
        raise AutomationError("Use an explicit --repo OWNER/REPO")
    return value


def read_provenance(directory: Path) -> Provenance:
    """
    Validate downloaded provenance before using filenames or host coordinates.

    Args:
        directory (Path): Artifact directory containing source.json.

    Returns:
        Provenance: Validated, structured build identity.

    Raises:
        AutomationError: Provenance is malformed or declares an unexpected artifact set.
    """
    value = CONVERTER.structure(json.loads((directory / "source.json").read_text()), Provenance)
    repository_name(value.repository)
    if re.fullmatch(r"[0-9a-f]{40}", value.revision) is None:
        raise AutomationError("Provenance needs a full commit hash")
    if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?", value.version) is None:
        raise AutomationError("Only stable and Python a/b/rc release versions are supported")
    if value.tag and value.tag != f"v{value.version}":
        raise AutomationError("Tag and package version differ")
    expected = sorted(
        name
        for package in PACKAGES
        for name in (f"{package.replace('-', '_')}-{value.version}-py3-none-any.whl", f"{package.replace('-', '_')}-{value.version}.tar.gz")
    )
    if value.artifacts != expected or value.epoch < 0:
        raise AutomationError("Provenance must declare exactly the three wheels and three source archives")
    return value
