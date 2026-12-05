"""
Resolve bundled evidence, editable archive roots and generated study destinations.

Source-relative paths inside archive records remain relative to the data package.
Generated figures and contributor tooling remain relative to the repository root.
"""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

DATA_DIRECTORY = Path("pkg/kinship-data/src/kinship_data")
CODE_DIRECTORY = Path("pkg/kinship/src/kinship")
DATA_ENTRIES = frozenset({"sources", "research", "trees", "family.json", "timelines.json"})
STUDY_INPUTS = frozenset(
    {
        "studies/network-overrides.json",
        "studies/country-density/birthplaces.csv",
        "studies/fackler-leads/relationships.json",
        "studies/lifetimes/lifespans.json",
    }
)


def data_root(root: Path) -> Path:
    """
    Resolve a repository or an explicitly supplied flat archive directory.

    Args:
        root (Path): Repository root or directory containing family.json.

    Returns:
        Path: Existing data root with unchanged record-relative path semantics.

    Raises:
        ValueError: Neither supported layout contains the archive's root record.
    """
    root = root.resolve()
    for candidate in (root / DATA_DIRECTORY, root):
        if (candidate / "family.json").is_file():
            return candidate
    raise ValueError(f"No Kinship archive at {root}; supply --root with an existing checkout or archive")


def bundled_root() -> Path:
    """
    Locate installed or editable resources through Python's package resource API.

    Returns:
        Path: Resource directory for an unpacked wheel or editable installation.

    Raises:
        ValueError: The loader supplies a non-filesystem resource tree.
    """
    resource = files("kinship_data")
    if not isinstance(resource, Path):
        raise ValueError("This command needs an unpacked kinship-data installation or an explicit --root archive")
    return data_root(resource)


def repository_root(start: Path | None = None) -> Path:
    """
    Find the source workspace for commands that maintain documentation or figures.

    Args:
        start (Path | None): Explicit starting directory, defaulting to the current directory.

    Returns:
        Path: Ancestor with both package manifests and the archive source tree.

    Raises:
        ValueError: No complete source workspace exists above the starting point.
    """
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (
            (candidate / "pkg/kinship/pyproject.toml").is_file()
            and (candidate / "pkg/kinship-data/pyproject.toml").is_file()
            and (candidate / DATA_DIRECTORY / "family.json").is_file()
        ):
            return candidate
    raise ValueError("Run study maintenance from an existing Kinship checkout; installed research commands can read bundled data")


def source_path(root: Path, relative: str) -> Path:
    """
    Resolve an archive-relative resource or a repository-owned document/output.

    Args:
        root (Path): Source repository root.
        relative (str): Existing logical resource or repository path.

    Returns:
        Path: Path under its declared owner, including a not-yet-generated file.
    """
    path = Path(relative)
    if path.parts and (path.parts[0] in DATA_ENTRIES or path.as_posix() in STUDY_INPUTS):
        return data_root(root) / path
    return root / path
