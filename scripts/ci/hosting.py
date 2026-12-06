"""
Apply reviewed repository settings and publish complete immutable GitHub releases.
"""

from __future__ import annotations

import json
import logging
import subprocess
import tempfile
import time
from pathlib import Path

import yaml
from attrs import frozen
from cattrs import Converter

from scripts import env
from scripts.ci.common import ROOT, Provenance, digest, repository_name, run
from scripts.ci.exceptions import AutomationError
from scripts.ci.signing import payload_names, verify

LOGGER = logging.getLogger(__name__)
CONVERTER = Converter()


@frozen
class Release:
    """
    Normalize only the host fields needed for release state transitions.

    Attributes:
        id (int): GitHub release identifier.
        tag_name (str): Associated Git tag.
        draft (bool): Whether the release can still receive reviewed uploads.
        immutable (bool): Provider-enforced tag and asset protection.
        html_url (str): Browser destination for the release.
        target_commitish (str): Source selected when the release was created.
    """

    id: int
    tag_name: str
    draft: bool
    immutable: bool
    html_url: str
    target_commitish: str


def github(path: str, *, method: str = "GET", payload: object | None = None, missing_ok: bool = False) -> object:
    """
    Use GitHub's supported CLI with JSON on stdin and bounded transient retries.

    Args:
        path (str): API path scoped to an explicit repository.
        method (str): HTTP operation.
        payload (object | None): Optional JSON request body; never logged.
        missing_ok (bool): Whether an authoritative HTTP 404 represents absence.

    Returns:
        object: Decoded JSON, or None for empty responses and allowed HTTP 404.

    Raises:
        AutomationError: Authentication, validation, permission, or persistent transient failure.
    """
    arguments = ["gh", "api", path, "--method", method]
    if payload is not None:
        arguments.extend(["--input", "-"])
    for attempt in range(3):
        result = subprocess.run(
            arguments,
            input=None if payload is None else json.dumps(payload),
            env=env,
            text=True,
            capture_output=True,
            timeout=120,
            check=False,
        )
        if result.returncode == 0:
            return json.loads(result.stdout) if result.stdout.strip() else None
        if missing_ok and "(HTTP 404)" in result.stderr:
            return None
        # Retry only failures for which the provider explicitly reports a transient status.
        if method == "GET" and attempt < 2 and any(f"(HTTP {status})" in result.stderr for status in (502, 503, 504)):
            time.sleep(2**attempt)
            continue
        raise AutomationError(f"GitHub {method} failed: {result.stderr.strip()[:500]}")
    raise AutomationError("GitHub retry budget exhausted")


def release(repository: str, tag: str) -> Release | None:
    """
    Read release state without treating authentication or server errors as absence.

    Args:
        repository (str): Explicit validated owner/name.
        tag (str): Validated release tag.

    Returns:
        Release | None: Existing release, or an authoritative missing result.
    """
    value = github(f"repos/{repository}/releases/tags/{tag}", missing_ok=True)
    return None if value is None else CONVERTER.structure(value, Release)


def download(repository: str, tag: str, directory: Path) -> None:
    """
    Download every attachment into a new directory for independent verification.

    Args:
        repository (str): Validated owner/name.
        tag (str): Selected release.
        directory (Path): Empty destination.

    Returns:
        None: Downloads attachments without overwriting existing files.
    """
    run(["gh", "release", "download", tag, "--repo", repository, "--dir", str(directory)])


def acceptance(repository: str, tag: str, revision: str, fingerprint: str) -> str:
    """
    Verify the actual public immutable release and all its downloaded attachments.

    Args:
        repository (str): Expected owner/name.
        tag (str): Expected release tag.
        revision (str): Expected full source commit.
        fingerprint (str): Independently trusted signing-key fingerprint.

    Returns:
        str: Verified public release URL.

    Raises:
        AutomationError: Release is absent, draft, mutable, or fails artifact verification.
    """
    LOGGER.info("Checking published immutable release")
    repository_name(repository)
    observed = release(repository, tag)
    if observed is None or observed.draft or not observed.immutable:
        raise AutomationError("A complete public immutable release is required")
    with tempfile.TemporaryDirectory(prefix="kinship-accept-") as temporary:
        directory = Path(temporary)
        download(repository, tag, directory)
        verify(directory, fingerprint, repository=repository, tag=tag, revision=revision)
    LOGGER.info("Published release verified")
    return observed.html_url


def release_notes(source: Provenance, fingerprint: str, directory: Path) -> str:
    """
    Explain the immutable artifact and trust contract without duplicating metadata.

    Args:
        source (Provenance): Authenticated build identity.
        fingerprint (str): Independently configured signing-key hash.
        directory (Path): Authenticated payload containing the shared contribution inventory.

    Returns:
        str: Release notes with installation and standalone verification commands.
    """
    from scripts.ci.contributors import load

    changes = load(directory, source)
    contributions = "\n".join(f"- [#{item.number}]({item.url}): {item.title.replace(chr(10), ' ')}" for item in changes.contributions)
    if not contributions:
        contributions = "No merged pull requests were identified in this release's resolved source range."
    return f"""## What changed

{contributions}

The source for this release is [{source.revision[:12]}](https://github.com/{source.repository}/commit/{source.revision}).
See the [source comparison](https://github.com/{source.repository}/commits/{source.tag}) for its retained history.

## Install

With Python 3.13 and GitHub CLI installed:

```sh
gh release download {source.tag} --repo {source.repository} --dir kinship-{source.version}
python3.13 -m venv .venv
.venv/bin/python -m pip install kinship-{source.version}/*.whl
.venv/bin/kinship contracts check
```

## Verify before installing

Compare the public-key SHA-256 below with the maintainer's independently retained fingerprint.
The attached key alone does not establish trust. Cosign and a SHA-256 tool are required.

Trusted fingerprint: `{fingerprint}`

```sh
cd kinship-{source.version}
shasum -a 256 cosign.pub
cosign verify-blob --key cosign.pub --bundle SHA256SUMS.sigstore.json SHA256SUMS
shasum -a 256 -c SHA256SUMS
cosign verify-blob --key cosign.pub --bundle source.json.sigstore.json source.json
```

All three wheels and source archives have individual `.sigstore.json` bundles.
The signed manifest binds the complete attachment set; `source.json` binds the repository, tag and commit.
Tagged releases, including prereleases, are retained permanently. No registry upload is performed.
"""


def publish(directory: Path, fingerprint: str) -> str:
    """
    Assemble, re-download, and verify a draft before immutable public publication.

    Args:
        directory (Path): Complete locally verified signed release payload.
        fingerprint (str): Independently trusted public-key fingerprint.

    Returns:
        str: Public release URL after download verification.

    Raises:
        AutomationError: Protection is disabled, identities differ, or public bytes would change.
    """
    source = verify(directory, fingerprint)
    LOGGER.info("Preparing draft release for %s", source.tag)
    protection = github(f"repos/{source.repository}/immutable-releases")
    if not isinstance(protection, dict) or protection.get("enabled") is not True:
        raise AutomationError("Enable immutable releases in repository settings before publication")
    existing = release(source.repository, source.tag)
    if existing is not None and not existing.draft:
        # A published retry verifies equivalence; it never replaces or deletes assets.
        with tempfile.TemporaryDirectory(prefix="kinship-retry-") as temporary:
            downloaded = Path(temporary)
            download(source.repository, source.tag, downloaded)
            verify(downloaded, fingerprint, repository=source.repository, tag=source.tag, revision=source.revision)
            for name in [*source.artifacts, "source.json", "changes.json", "cosign.pub", "key-fingerprint.txt"]:
                if digest(downloaded / name) != digest(directory / name):
                    raise AutomationError("Published bytes differ; use a new release instead of overwriting")
        return acceptance(source.repository, source.tag, source.revision, fingerprint)
    if existing is not None and existing.target_commitish != source.revision:
        raise AutomationError("Existing draft belongs to a different source revision")
    with tempfile.TemporaryDirectory(prefix="kinship-notes-") as temporary:
        notes = Path(temporary) / "release.md"
        notes.write_text(release_notes(source, fingerprint, directory))
        if existing is None:
            command = [
                "gh",
                "release",
                "create",
                source.tag,
                "--repo",
                source.repository,
                "--draft",
                "--verify-tag",
                "--target",
                source.revision,
                "--title",
                source.tag,
                "--notes-file",
                str(notes),
            ]
            if any(marker in source.version for marker in ("a", "b", "rc")):
                command.append("--prerelease")
            run(command)
        run(
            [
                "gh",
                "release",
                "upload",
                source.tag,
                "--repo",
                source.repository,
                "--clobber",
                *(str(directory / name) for name in sorted(payload_names(source))),
            ]
        )
    with tempfile.TemporaryDirectory(prefix="kinship-draft-") as temporary:
        downloaded = Path(temporary)
        download(source.repository, source.tag, downloaded)
        verify(downloaded, fingerprint, repository=source.repository, tag=source.tag, revision=source.revision)
        if any(digest(downloaded / name) != digest(directory / name) for name in payload_names(source)):
            raise AutomationError("Draft attachment bytes differ from the verified local payload")
    run(["gh", "release", "edit", source.tag, "--repo", source.repository, "--draft=false"])
    return acceptance(source.repository, source.tag, source.revision, fingerprint)


def settings(repository: str, *, apply: bool, root: Path = ROOT) -> None:
    """
    Show or apply the checked-in settings without requiring a new GitHub App.

    Args:
        repository (str): Explicit owner/name destination.
        apply (bool): Whether to mutate repository settings after printing the plan.
        root (Path): Checkout owning .github/settings.yml.

    Returns:
        None: Logs each operation and confirms authoritative host state.

    Raises:
        AutomationError: Settings would rename the destination or host state rejects an update.
    """
    repository_name(repository)
    desired = yaml.safe_load((root / ".github/settings.yml").read_text())
    config = dict(desired["repository"])
    if config.pop("name") != repository.split("/", 1)[1]:
        raise AutomationError("Settings name differs from the explicitly selected repository")
    topics = [item.strip() for item in config.pop("topics").split(",")]
    alerts = config.pop("enable_vulnerability_alerts")
    fixes = config.pop("enable_automated_security_fixes")
    LOGGER.info("Repository settings plan: metadata, topics, security alerts, branch checks, signatures, immutable releases")
    if not apply:
        print(json.dumps(desired, indent=2))
        return
    observed = github(f"repos/{repository}")
    if not isinstance(observed, dict) or observed.get("default_branch") != config["default_branch"]:
        raise AutomationError("Default branch differs; review the settings before applying")
    github(f"repos/{repository}", method="PATCH", payload=config)
    github(f"repos/{repository}/topics", method="PUT", payload={"names": topics})
    if alerts:
        github(f"repos/{repository}/vulnerability-alerts", method="PUT")
    if fixes:
        github(f"repos/{repository}/automated-security-fixes", method="PUT")
    for branch in desired["branches"]:
        endpoint = f"repos/{repository}/branches/{branch['name']}/protection"
        github(endpoint, method="PUT", payload=branch["protection"])
        github(endpoint + "/required_signatures", method="POST")
    github(f"repos/{repository}/immutable-releases", method="PUT")
    observed = github(f"repos/{repository}/immutable-releases")
    if not isinstance(observed, dict) or observed.get("enabled") is not True:
        raise AutomationError("Immutable release configuration was not confirmed")
    metadata = github(f"repos/{repository}")
    if not isinstance(metadata, dict) or any(metadata.get(name) != value for name, value in config.items()):
        raise AutomationError("Repository metadata does not match the declared settings")
    observed_topics = github(f"repos/{repository}/topics")
    if not isinstance(observed_topics, dict) or set(observed_topics.get("names", [])) != set(topics):
        raise AutomationError("Repository topics do not match the declared settings")
    for branch in desired["branches"]:
        endpoint = f"repos/{repository}/branches/{branch['name']}/protection"
        protection = github(endpoint)
        signatures = github(endpoint + "/required_signatures")
        if not isinstance(protection, dict) or not isinstance(signatures, dict) or signatures.get("enabled") is not True:
            raise AutomationError("Branch protection or required signatures were not confirmed")
        checks = protection.get("required_status_checks")
        if not isinstance(checks, dict) or checks.get("contexts") != branch["protection"]["required_status_checks"]["contexts"]:
            raise AutomationError("Required CI status checks were not confirmed")
    LOGGER.info("Applied and verified repository metadata, topics, branch checks, signatures and immutable releases")
