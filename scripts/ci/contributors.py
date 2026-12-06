"""
Resolve one release contribution inventory and deduplicate verified-release notices.
"""

from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from pathlib import Path

from attrs import frozen
from cattrs import Converter, unstructure
from packaging.version import InvalidVersion, Version

from scripts import env
from scripts.ci.common import Provenance, read_provenance, run
from scripts.ci.exceptions import AutomationError
from scripts.ci.hosting import acceptance, download, github
from scripts.ci.signing import verify

LOGGER = logging.getLogger(__name__)
CONVERTER = Converter(forbid_extra_keys=True)


@frozen
class Contribution:
    """
    Retain a merged contribution proven to belong to the released history.

    Attributes:
        number (int): Repository-local pull request number.
        title (str): Recorded contribution title.
        author (str): GitHub login returned by the host.
        url (str): Pull request URL.
        revision (str): Merged commit proven to be an ancestor of the release.
    """

    number: int
    title: str
    author: str
    url: str
    revision: str


@frozen
class Changes:
    """
    Share the exact reviewed range between notes and contributor communication.

    Attributes:
        previous_tag (str): Prior release in this channel, or empty for the baseline.
        revision (str): Current immutable source revision.
        tag (str): Current release tag.
        contributions (list[Contribution]): Unique merged pull requests in the range.
    """

    previous_tag: str
    revision: str
    tag: str
    contributions: list[Contribution]


def pages(endpoint: str) -> list[dict[str, object]]:
    """
    Retrieve every page of a bounded repository endpoint using GitHub CLI pagination.

    Args:
        endpoint (str): Explicit repository API path.

    Returns:
        list[dict[str, object]]: Flattened host records.

    Raises:
        AutomationError: The provider returns a non-list page or non-object entry.
    """
    batches: object = json.loads(run(["gh", "api", "--paginate", "--slurp", endpoint]))
    if not isinstance(batches, list) or any(not isinstance(batch, list) for batch in batches):
        raise AutomationError("Unexpected paginated GitHub response")
    result: list[dict[str, object]] = []
    for batch in batches:
        for item in batch:
            if not isinstance(item, dict) or any(not isinstance(key, str) for key in item):
                raise AutomationError("Unexpected GitHub record")
            result.append(item)
    return result


def ancestor(left: str, right: str) -> bool:
    """
    Check exact commit ancestry while preserving unexpected Git failures.

    Args:
        left (str): Proposed ancestor ref or commit.
        right (str): Immutable descendant commit.

    Returns:
        bool: Whether the left commit is reachable from the right.

    Raises:
        AutomationError: Git cannot resolve the supplied source range.
    """
    result = subprocess.run(["git", "merge-base", "--is-ancestor", left, right], env=env, check=False, timeout=30)
    if result.returncode not in (0, 1):
        raise AutomationError("Cannot establish release contribution ancestry")
    return result.returncode == 0


def inventory(directory: Path) -> Changes:
    """
    Resolve previous release and merged PRs before artifact signing or public notices.

    Args:
        directory (Path): Build output with source.json from the current tagged source.

    Returns:
        Changes: Inventory also written as changes.json for signing with the payload.

    Raises:
        AutomationError: A host response lacks required contribution identity.
    """
    source = read_provenance(directory)
    LOGGER.info("Resolving release contribution inventory")
    current = Version(source.version)
    candidates: list[tuple[Version, str]] = []
    for item in pages(f"repos/{source.repository}/releases?per_page=100"):
        if item.get("draft") is not False or not isinstance(item.get("tag_name"), str):
            continue
        tag = str(item["tag_name"])
        try:
            version = Version(tag.removeprefix("v"))
        except InvalidVersion:
            continue
        same_channel = version.is_prerelease == current.is_prerelease and version.major == current.major
        if current.is_prerelease:
            same_channel = same_channel and version.base_version == current.base_version
        if same_channel and version < current and ancestor(tag, source.revision):
            candidates.append((version, tag))
    previous = max(candidates)[1] if candidates else ""
    selected = f"{previous}..{source.revision}" if previous else source.revision
    commits = run(["git", "rev-list", selected]).splitlines()
    contributions: dict[int, Contribution] = {}
    for commit in commits:
        for item in pages(f"repos/{source.repository}/commits/{commit}/pulls?per_page=100"):
            revision = item.get("merge_commit_sha")
            if not item.get("merged_at") or not isinstance(revision, str) or revision not in commits:
                continue
            user = item.get("user")
            if not isinstance(user, dict) or not isinstance(user.get("login"), str) or not isinstance(item.get("number"), int):
                raise AutomationError("Merged pull request lacks an author or number")
            contribution = Contribution(int(str(item["number"])), str(item["title"]), str(user["login"]), str(item["html_url"]), revision)
            contributions[contribution.number] = contribution
    changes = Changes(previous, source.revision, source.tag, sorted(contributions.values(), key=lambda item: item.number))
    (directory / "changes.json").write_text(json.dumps(unstructure(changes), indent=2, sort_keys=True) + "\n")
    LOGGER.info("Resolved %d merged contributions from %d commits", len(contributions), len(commits))
    return changes


def load(directory: Path, source: Provenance) -> Changes:
    """
    Validate the contribution inventory's identity after payload authentication.

    Args:
        directory (Path): Authenticated release directory.
        source (Provenance): Expected release identity.

    Returns:
        Changes: Typed contribution inventory for the same release.

    Raises:
        AutomationError: The inventory refers to another release.
    """
    changes = CONVERTER.structure(json.loads((directory / "changes.json").read_text()), Changes)
    if changes.revision != source.revision or changes.tag != source.tag:
        raise AutomationError("Contribution inventory does not match the released source")
    return changes


def notify(repository: str, tag: str, revision: str, fingerprint: str) -> None:
    """
    Notify each included PR opener once, only after verifying the published release.

    Args:
        repository (str): Expected owner/name.
        tag (str): Expected release tag.
        revision (str): Expected source revision.
        fingerprint (str): Independently trusted signing-key fingerprint.

    Returns:
        None: Posts missing notices and prints per-PR receipts without rebuilding artifacts.

    Raises:
        AutomationError: Release verification or a host comment operation fails.
    """
    url = acceptance(repository, tag, revision, fingerprint)
    with tempfile.TemporaryDirectory(prefix="kinship-notice-") as temporary:
        directory = Path(temporary)
        download(repository, tag, directory)
        source = verify(directory, fingerprint, repository=repository, tag=tag, revision=revision)
        changes = load(directory, source)
    marker = f"<!-- kinship-release:{tag}:{revision} -->"
    for contribution in changes.contributions:
        endpoint = f"repos/{repository}/issues/{contribution.number}/comments"
        existing = next((item for item in pages(endpoint + "?per_page=100") if marker in str(item.get("body", ""))), None)
        if existing is None:
            body = f"@{contribution.author}, your change in #{contribution.number} was released in [{tag}]({url}).\n\nThank you for contributing.\n\n{marker}"
            # Mutations have no automatic retry: reruns reread the marker after an uncertain response.
            response = github(endpoint, method="POST", payload={"body": body})
            if not isinstance(response, dict):
                raise AutomationError("GitHub did not return the created comment")
            existing = response
        LOGGER.info("Verified release notice for PR %d", contribution.number)
        print(
            json.dumps({"pull_request": contribution.number, "comment": existing.get("html_url") if isinstance(existing, dict) else None})
        )
    LOGGER.info("Contributor notification complete: %d contributions", len(changes.contributions))
