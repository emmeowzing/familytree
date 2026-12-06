"""
Sign complete release payloads and verify their independently trusted identity.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import logging
import re
import sys
from pathlib import Path

from scripts import env
from scripts.ci.common import Provenance, digest, read_provenance, repository_name, run
from scripts.ci.exceptions import AutomationError

LOGGER = logging.getLogger(__name__)
METADATA = ("source.json", "changes.json", "cosign.pub", "key-fingerprint.txt")
SIGNED_METADATA = ("source.json", "changes.json")


def checked_fingerprint(value: str) -> str:
    """
    Require an external SHA-256 trust anchor instead of trusting the downloaded key.

    Args:
        value (str): Independently obtained public-key file hash.

    Returns:
        str: Valid lowercase fingerprint.

    Raises:
        AutomationError: The value is missing or malformed.
    """
    if re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise AutomationError("Supply COSIGN_PUBLIC_KEY_SHA256 from the trusted repository configuration")
    return value


def payload_names(source: Provenance) -> set[str]:
    """
    Enumerate the complete signed attachment set without accepting extra files.

    Args:
        source (Provenance): Validated build metadata.

    Returns:
        set[str]: Every expected basename, including verification attachments.
    """
    signed = [*source.artifacts, *SIGNED_METADATA]
    return {*source.artifacts, *METADATA, *(f"{name}.sigstore.json" for name in signed), "SHA256SUMS", "SHA256SUMS.sigstore.json"}


def check_manifest(directory: Path, expected: set[str]) -> None:
    """
    Validate bounded safe filenames, exact attachment coverage, and every hash.

    Args:
        directory (Path): Downloaded artifact directory.
        expected (set[str]): Complete expected file names excluding the manifest and its signature.

    Returns:
        None: Rejects traversal, duplicates, missing attachments, symlinks, and changed bytes.

    Raises:
        AutomationError: Manifest content or directory entries violate the contract.
    """
    observed: set[str] = set()
    lines = (directory / "SHA256SUMS").read_text().splitlines()
    if len(lines) != len(expected):
        raise AutomationError("Checksum manifest does not cover the complete payload")
    for line in lines:
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9][A-Za-z0-9_.-]*)", line)
        if match is None:
            raise AutomationError("Unsafe or malformed checksum entry")
        checksum, name = match.groups()
        if name in observed or name not in expected:
            raise AutomationError("Duplicate or unexpected checksum entry")
        observed.add(name)
        path = directory / name
        if path.is_symlink() or not path.is_file() or digest(path) != checksum:
            raise AutomationError(f"Artifact digest mismatch: {name}")
    if observed != expected:
        raise AutomationError("Checksum manifest omits a required attachment")


def verify(directory: Path, fingerprint: str, *, repository: str = "", tag: str = "", revision: str = "") -> Provenance:
    """
    Authenticate the complete downloaded release against an external key fingerprint.

    Args:
        directory (Path): Local build or newly downloaded release directory.
        fingerprint (str): Trusted SHA-256 of the public key bytes.
        repository (str): Expected repository when checking a hosted release.
        tag (str): Expected tag when checking a hosted release.
        revision (str): Expected source commit when checking a pipeline output.

    Returns:
        Provenance: Authenticated release identity.

    Raises:
        AutomationError: Any trust, attachment, signature, checksum, or identity check fails.
    """
    LOGGER.info("Verifying release signatures and attachment inventory")
    fingerprint = checked_fingerprint(fingerprint)
    if any(path.is_symlink() or not path.is_file() for path in directory.iterdir()):
        raise AutomationError("Release payloads may contain only regular files")
    if digest(directory / "cosign.pub") != fingerprint:
        raise AutomationError("Release key differs from the independently trusted fingerprint")
    if (directory / "key-fingerprint.txt").read_text().strip() != fingerprint:
        raise AutomationError("Attached fingerprint differs from the trusted fingerprint")
    run(
        [
            "cosign",
            "verify-blob",
            "--key",
            str(directory / "cosign.pub"),
            "--bundle",
            str(directory / "SHA256SUMS.sigstore.json"),
            str(directory / "SHA256SUMS"),
        ]
    )
    source = read_provenance(directory)
    expected = payload_names(source)
    if {path.name for path in directory.iterdir()} != expected:
        raise AutomationError("Release attachment set is incomplete or contains unexpected files")
    check_manifest(directory, expected - {"SHA256SUMS", "SHA256SUMS.sigstore.json"})
    if not source.tag:
        raise AutomationError("A development build is not a release")
    if (repository and source.repository != repository) or (tag and source.tag != tag) or (revision and source.revision != revision):
        raise AutomationError("Released repository, tag, or revision differs from the expected build")
    for name in [*source.artifacts, *SIGNED_METADATA]:
        run(
            [
                "cosign",
                "verify-blob",
                "--key",
                str(directory / "cosign.pub"),
                "--bundle",
                str(directory / f"{name}.sigstore.json"),
                str(directory / name),
            ]
        )
    from scripts.ci.contributors import load

    load(directory, source)
    LOGGER.info("Verified %d release attachments for %s", len(expected), source.tag)
    return source


def sign(directory: Path, fingerprint: str) -> None:
    """
    Sign finalized artifact bytes using an encrypted key delivered in memory.

    Args:
        directory (Path): Build output containing exactly six artifacts and source.json.
        fingerprint (str): Independently configured public-key SHA-256.

    Returns:
        None: Adds public verification attachments and validates the entire result.

    Raises:
        AutomationError: Credentials, key identity, build inventory, or signing fails.
    """
    LOGGER.info("Signing finalized release artifacts")
    checked_fingerprint(fingerprint)
    if not env.get("COSIGN_PRIVATE_KEY") or not env.get("COSIGN_PASSWORD"):
        raise AutomationError("COSIGN_PRIVATE_KEY and COSIGN_PASSWORD must be supplied by the secret store")
    source = read_provenance(directory)
    if not source.tag or {path.name for path in directory.iterdir()} != {*source.artifacts, *SIGNED_METADATA}:
        raise AutomationError("Sign only a fresh complete tagged build")
    if source.revision != run(["git", "rev-parse", "HEAD"]).strip():
        raise AutomationError("Downloaded build does not belong to the current source revision")
    if env.get("GITHUB_REPOSITORY") and source.repository != env["GITHUB_REPOSITORY"]:
        raise AutomationError("Downloaded build belongs to a different repository")
    if env.get("GITHUB_REF") and f"refs/tags/{source.tag}" != env["GITHUB_REF"]:
        raise AutomationError("Downloaded build belongs to a different release tag")
    public_key = run(["cosign", "public-key", "--key", "env://COSIGN_PRIVATE_KEY"])
    if hashlib.sha256(public_key.encode()).hexdigest() != fingerprint:
        raise AutomationError("Signing key does not match the configured fingerprint")
    (directory / "cosign.pub").write_text(public_key)
    (directory / "key-fingerprint.txt").write_text(fingerprint + "\n")
    for name in [*source.artifacts, *SIGNED_METADATA]:
        run(
            [
                "cosign",
                "sign-blob",
                "--yes",
                "--key",
                "env://COSIGN_PRIVATE_KEY",
                "--bundle",
                str(directory / f"{name}.sigstore.json"),
                str(directory / name),
            ]
        )
    names = sorted(payload_names(source) - {"SHA256SUMS", "SHA256SUMS.sigstore.json"})
    (directory / "SHA256SUMS").write_text("".join(f"{digest(directory / name)}  {name}\n" for name in names))
    run(
        [
            "cosign",
            "sign-blob",
            "--yes",
            "--key",
            "env://COSIGN_PRIVATE_KEY",
            "--bundle",
            str(directory / "SHA256SUMS.sigstore.json"),
            str(directory / "SHA256SUMS"),
        ]
    )
    verify(directory, fingerprint, repository=source.repository, tag=source.tag, revision=source.revision)


def setup(repository: str, key_dir: Path) -> None:
    """
    Create or reuse an encrypted key and upload only to the explicitly selected repo.

    Args:
        repository (str): Explicit owner/name destination for repository secrets.
        key_dir (Path): Private recovery directory outside every Git checkout.

    Returns:
        None: Stores encrypted local recovery keys, repository secrets, and a public fingerprint.

    Raises:
        AutomationError: Recovery is partial, credentials are unavailable, or a different key is already configured.
    """
    repository_name(repository)
    LOGGER.info("Preparing repository-scoped signing configuration")
    # Establish remote custody before generating keys or overwriting any secret.
    variables = json.loads(run(["gh", "variable", "list", "--repo", repository, "--json", "name,value"]))
    secrets = json.loads(run(["gh", "secret", "list", "--repo", repository, "--json", "name"]))
    existing_fingerprint = next((item["value"] for item in variables if item["name"] == "COSIGN_PUBLIC_KEY_SHA256"), "")
    existing_secrets = {item["name"] for item in secrets} & {"COSIGN_PRIVATE_KEY", "COSIGN_PASSWORD"}
    if existing_secrets and not existing_fingerprint:
        raise AutomationError("Existing signing secrets have no trust anchor; restore their verified fingerprint before setup")
    if existing_fingerprint:
        checked_fingerprint(existing_fingerprint)
    key_dir = key_dir.expanduser().resolve()
    if any((parent / ".git").exists() for parent in (key_dir, *key_dir.parents)):
        raise AutomationError("Keep the encrypted key backup outside Git checkouts")
    key_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    key_dir.chmod(0o700)
    private = key_dir / "cosign.key"
    public = key_dir / "cosign.pub"
    if private.exists() != public.exists():
        raise AutomationError("Partial key backup found; restore its matching pair instead of rotating")
    if private.is_symlink() or public.is_symlink():
        raise AutomationError("Recovery keys must be regular files")
    if existing_fingerprint and not private.exists():
        raise AutomationError("Repository already has a signing identity; restore its original recovery pair instead of generating keys")
    password = env.get("COSIGN_PASSWORD")
    if not password and sys.stdin.isatty():
        password = getpass.getpass("Cosign key password (keep it in your secret manager): ")
    if not password:
        raise AutomationError("Supply a nonempty COSIGN_PASSWORD or use an interactive terminal")
    child = dict(env, COSIGN_PASSWORD=password)
    if not private.exists():
        run(["cosign", "generate-key-pair", "--output-key-prefix", str(key_dir / "cosign")], environment=child)
    private.chmod(0o600)
    public.chmod(0o600)
    actual_public = run(["cosign", "public-key", "--key", str(private)], environment=child)
    if actual_public.encode() != public.read_bytes():
        raise AutomationError("Recovery key pair does not match")
    fingerprint = digest(public)
    if existing_fingerprint and existing_fingerprint != fingerprint:
        raise AutomationError("Repository uses a different signing key; rotation requires a separate decision")
    # Bind retries to this key before the first secret write can partially succeed.
    run(["gh", "variable", "set", "COSIGN_PUBLIC_KEY_SHA256", "--repo", repository], input_text=fingerprint)
    run(["gh", "secret", "set", "COSIGN_PRIVATE_KEY", "--repo", repository], input_text=private.read_text())
    run(["gh", "secret", "set", "COSIGN_PASSWORD", "--repo", repository], input_text=password)
    LOGGER.info("Repository signing setup complete; retain the encrypted key pair and its password separately")
    print(fingerprint)
