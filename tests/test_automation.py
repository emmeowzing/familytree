"""
Exercise publication boundaries, exact artifact coverage, and isolated event routes.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest
from cattrs import unstructure

from scripts import env
from scripts.ci import contributors, hosting, signing
from scripts.ci.__main__ import main
from scripts.ci.build import versioned_manifest
from scripts.ci.common import PACKAGES, Provenance, digest, read_provenance, run
from scripts.ci.events import event_environment, route
from scripts.ci.exceptions import AutomationError


def sample_source() -> Provenance:
    """
    Create synthetic release metadata independent of personal project records.

    Returns:
        Provenance: Exactly three wheel and source archive pairs.
    """
    version = "0.0.2rc1"
    files = sorted(
        name
        for package in PACKAGES
        for name in (f"{package.replace('-', '_')}-{version}-py3-none-any.whl", f"{package.replace('-', '_')}-{version}.tar.gz")
    )
    return Provenance("example/kinship", "a" * 40, f"v{version}", version, 1234567890, files)


def write_payload(directory: Path) -> str:
    """
    Prepare a synthetic complete payload for control-flow and tamper tests.

    Args:
        directory (Path): Test-owned temporary directory.

    Returns:
        str: Synthetic public-key fingerprint; these fixtures are not real signatures.
    """
    source = sample_source()
    for name in signing.payload_names(source):
        (directory / name).write_text("synthetic fixture\n")
    fingerprint = hashlib.sha256((directory / "cosign.pub").read_bytes()).hexdigest()
    (directory / "key-fingerprint.txt").write_text(fingerprint + "\n")
    (directory / "source.json").write_text(json.dumps(unstructure(source)))
    changes = contributors.Changes("", source.revision, source.tag, [])
    (directory / "changes.json").write_text(json.dumps(unstructure(changes)))
    names = sorted(signing.payload_names(source) - {"SHA256SUMS", "SHA256SUMS.sigstore.json"})
    (directory / "SHA256SUMS").write_text(
        "".join(f"{hashlib.sha256((directory / name).read_bytes()).hexdigest()}  {name}\n" for name in names)
    )
    return fingerprint


@pytest.mark.parametrize(
    "event,ref,action",
    [
        ("pull_request", "refs/pull/1/merge", "opened"),
        ("workflow_dispatch", "refs/heads/master", ""),
        ("workflow_dispatch", "refs/tags/v0.0.2", ""),
        ("push", "refs/heads/release-candidate", ""),
    ],
)
def test_non_tag_events_cannot_release(event: str, ref: str, action: str) -> None:
    """
    Preserve the publication boundary for untrusted and manual source validation.

    Args:
        event (str): Synthetic event name.
        ref (str): Synthetic event reference.
        action (str): Pull-request activity or empty.

    Returns:
        None: Only source checks are eligible.
    """
    assert route(event, ref, action) == {
        "checks": True,
        "release": False,
        "pages": event == "workflow_dispatch" and ref == "refs/heads/master",
    }


@pytest.mark.parametrize("ref", ["refs/tags/v0.0.2", "refs/tags/v0.1.0rc1"])
def test_supported_tags_have_a_release_route(ref: str) -> None:
    """
    Keep stable releases and prereleases within the declared version grammar.

    Args:
        ref (str): Supported version reference.

    Returns:
        None: Both source checks and gated release work are eligible.
    """
    assert route("push", ref)["release"]


@pytest.mark.parametrize(
    "event,ref",
    [
        ("pull_request_target", "refs/heads/master"),
        ("workflow_dispatch", "refs/tags/latest"),
        ("push", "refs/tags/latest"),
        ("push", "refs/tags/v0.0.2;command"),
    ],
)
def test_uncovered_routes_fail(event: str, ref: str) -> None:
    """
    Reject unsupported routes instead of assuming their authority matches a known event.

    Args:
        event (str): Unsupported or mismatched event.
        ref (str): Unsupported reference.

    Returns:
        None: A diagnosed route failure occurs.
    """
    with pytest.raises(AutomationError):
        route(event, ref)


@pytest.mark.parametrize("result", ["failure", "skipped", "cancelled"])
def test_terminal_acceptance_rejects_missing_publication(result: str) -> None:
    """
    Fail terminal tag acceptance before host access when publication did not succeed.

    Args:
        result (str): Unsuccessful publication outcome.

    Returns:
        None: The shared local/CI command returns a failure.
    """
    assert main(["accept", "--repo", "example/kinship", "--tag", "v0.0.2", "--revision", "a" * 40, "--publication-result", result]) == 2


def test_staged_versions_preserve_other_dependencies() -> None:
    """
    Derive release metadata without changing unrelated pins or the input string.

    Returns:
        None: Sibling versions align and external constraints remain byte-preserved.
    """
    original = '[project]\nname = "kinship-questions"\nversion = "0.0.1"\ndependencies = ["kinship==0.0.1", "attrs==26.1.0"]\n'
    updated = versioned_manifest(original, "0.1.0rc1")
    assert 'version = "0.1.0rc1"' in updated
    assert '"kinship==0.1.0rc1"' in updated
    assert '"attrs==26.1.0"' in updated
    assert 'version = "0.0.1"' in original


def test_provenance_rejects_extra_and_missing_artifacts(tmp_path: Path) -> None:
    """
    Require all six expected deliverables before signing or release verification.

    Args:
        tmp_path (Path): Test-owned artifact directory.

    Returns:
        None: Missing or injected artifact names fail provenance validation.
    """
    source = unstructure(sample_source())
    source["artifacts"].append("extra.whl")
    (tmp_path / "source.json").write_text(json.dumps(source))
    with pytest.raises(AutomationError, match="exactly"):
        read_provenance(tmp_path)


@pytest.mark.parametrize("mutation", ["tamper", "extra", "missing", "symlink", "duplicate", "traversal"])
def test_verification_rejects_tampered_payloads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    """
    Keep byte, inventory, and path checks independent of the signature backend.

    Args:
        tmp_path (Path): Test-owned artifact directory.
        monkeypatch (pytest.MonkeyPatch): Isolates the external signature verifier.
        mutation (str): Corruption to introduce after creating a complete fixture.

    Returns:
        None: Every corruption is rejected; no real cryptographic verification is claimed.
    """
    fingerprint = write_payload(tmp_path)
    monkeypatch.setattr(signing, "run", lambda *args, **kwargs: "")
    source = sample_source()
    target = tmp_path / source.artifacts[0]
    if mutation == "tamper":
        target.write_text("changed")
    elif mutation == "extra":
        (tmp_path / "unexpected.txt").write_text("extra")
    elif mutation == "missing":
        target.unlink()
    elif mutation == "symlink":
        target.unlink()
        target.symlink_to(tmp_path / "source.json")
    else:
        manifest = tmp_path / "SHA256SUMS"
        lines = manifest.read_text().splitlines()
        lines[1] = lines[0] if mutation == "duplicate" else "0" * 64 + "  ../outside"
        manifest.write_text("\n".join(lines) + "\n")
    with pytest.raises(AutomationError):
        signing.verify(tmp_path, fingerprint)


def test_verification_requires_external_key_trust(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Reject an untrusted bundled key before executing Cosign.

    Args:
        tmp_path (Path): Test-owned artifact directory.
        monkeypatch (pytest.MonkeyPatch): Makes any verifier invocation fail the test.

    Returns:
        None: The trust mismatch prevents all external commands.
    """
    write_payload(tmp_path)
    monkeypatch.setattr(signing, "run", lambda *args, **kwargs: pytest.fail("untrusted key reached verifier"))
    with pytest.raises(AutomationError, match="independently trusted"):
        signing.verify(tmp_path, "0" * 64)


def test_verified_payload_is_bound_to_expected_revision(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Reject valid-looking files from a different source revision after signature checks.

    Args:
        tmp_path (Path): Test-owned artifact directory.
        monkeypatch (pytest.MonkeyPatch): Replaces only the external signature program.

    Returns:
        None: Source mismatch fails; the matching identity retains every artifact.
    """
    fingerprint = write_payload(tmp_path)
    monkeypatch.setattr(signing, "run", lambda *args, **kwargs: "")
    with pytest.raises(AutomationError, match="revision differs"):
        signing.verify(tmp_path, fingerprint, revision="b" * 40)
    assert signing.verify(tmp_path, fingerprint, revision="a" * 40) == sample_source()


@pytest.mark.parametrize("draft,immutable", [(True, False), (False, False)])
def test_acceptance_requires_public_immutable_release(monkeypatch: pytest.MonkeyPatch, draft: bool, immutable: bool) -> None:
    """
    Refuse a draft or mutable release before treating hosted output as delivered.

    Args:
        monkeypatch (pytest.MonkeyPatch): Supplies a bounded synthetic host response.
        draft (bool): Whether the fixture is still a draft.
        immutable (bool): Whether the provider locks the attachment set.

    Returns:
        None: A release-state error occurs without downloading assets.
    """
    monkeypatch.setattr(
        hosting, "release", lambda *args: hosting.Release(1, "v0.0.2", draft, immutable, "https://example.invalid", "a" * 40)
    )
    monkeypatch.setattr(hosting, "download", lambda *args: pytest.fail("ineligible release was downloaded"))
    with pytest.raises(AutomationError, match="immutable"):
        hosting.acceptance("example/kinship", "v0.0.2", "a" * 40, "0" * 64)


@pytest.mark.parametrize("anchored", [False, True])
def test_setup_preserves_existing_remote_identity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, anchored: bool) -> None:
    """
    Require recovery when remote signing state cannot be matched to a local pair.

    Args:
        tmp_path (Path): Empty recovery directory.
        monkeypatch (pytest.MonkeyPatch): Isolates remote metadata from mutations.
        anchored (bool): Whether the existing secret already has a public trust anchor.

    Returns:
        None: No key generation or remote mutation occurs.
    """

    def fake_run(arguments: list[str], **kwargs: object) -> str:
        if arguments[:3] == ["gh", "variable", "list"]:
            return json.dumps([{"name": "COSIGN_PUBLIC_KEY_SHA256", "value": "0" * 64}] if anchored else [])
        if arguments[:3] == ["gh", "secret", "list"]:
            return json.dumps([{"name": "COSIGN_PRIVATE_KEY"}])
        pytest.fail("Existing custody state reached a mutation or key generator")

    monkeypatch.setattr(signing, "run", fake_run)
    with pytest.raises(AutomationError, match="restore"):
        signing.setup("example/kinship", tmp_path)


def test_setup_anchors_partial_secret_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Persist key identity before a secret upload can leave partially configured custody.

    Args:
        tmp_path (Path): Synthetic complete recovery pair.
        monkeypatch (pytest.MonkeyPatch): Substitutes commands without writing real secrets.

    Returns:
        None: The first secret failure leaves an earlier public-anchor write in the command trace.
    """
    (tmp_path / "cosign.key").write_text("synthetic encrypted fixture")
    (tmp_path / "cosign.pub").write_text("synthetic public fixture")
    calls: list[list[str]] = []

    def fake_run(arguments: list[str], **kwargs: object) -> str:
        calls.append(arguments)
        if arguments[:3] in (["gh", "variable", "list"], ["gh", "secret", "list"]):
            return "[]"
        if arguments[:2] == ["cosign", "public-key"]:
            return "synthetic public fixture"
        if arguments[:3] == ["gh", "secret", "set"]:
            raise AutomationError("simulated interrupted secret write")
        return ""

    monkeypatch.setattr(signing, "run", fake_run)
    monkeypatch.setitem(env, "COSIGN_PASSWORD", "synthetic fixture password")
    with pytest.raises(AutomationError, match="interrupted"):
        signing.setup("example/kinship", tmp_path)
    assert [call[:4] for call in calls[-2:]] == [
        ["gh", "variable", "set", "COSIGN_PUBLIC_KEY_SHA256"],
        ["gh", "secret", "set", "COSIGN_PRIVATE_KEY"],
    ]


def test_authenticated_contributions_match_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Reject a signed contribution inventory whose semantic release identity differs.

    Args:
        tmp_path (Path): Synthetic complete payload directory.
        monkeypatch (pytest.MonkeyPatch): Substitutes only cryptographic verification.

    Returns:
        None: Recomputing valid checksums cannot conceal a mismatched contribution revision.
    """
    fingerprint = write_payload(tmp_path)
    changes = contributors.Changes("", "b" * 40, sample_source().tag, [])
    (tmp_path / "changes.json").write_text(json.dumps(unstructure(changes)))
    names = sorted(signing.payload_names(sample_source()) - {"SHA256SUMS", "SHA256SUMS.sigstore.json"})
    (tmp_path / "SHA256SUMS").write_text("".join(f"{digest(tmp_path / name)}  {name}\n" for name in names))
    monkeypatch.setattr(signing, "run", lambda *args, **kwargs: "")
    with pytest.raises(AutomationError, match="Contribution inventory"):
        signing.verify(tmp_path, fingerprint)


def test_event_environment_excludes_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Keep synthetic replay and full test execution independent of hosted authority.

    Args:
        tmp_path (Path): Test-owned event file destination.
        monkeypatch (pytest.MonkeyPatch): Supplies a synthetic credential in the parent snapshot.

    Returns:
        None: The PR payload is retained but authentication is excluded from its environment.
    """
    monkeypatch.setitem(env, "GH_TOKEN", "synthetic token")
    monkeypatch.setitem(env, "GITHUB_EVENT_NAME", "push")
    event = tmp_path / "event.json"
    child = event_environment("pull_request", "refs/pull/7/merge", "synchronize", event)
    assert "GH_TOKEN" not in child
    assert child["GITHUB_EVENT_NAME"] == "pull_request"
    assert child["GITHUB_EVENT_PATH"] == str(event)
    assert json.loads(event.read_text())["action"] == "synchronize"


def test_failed_test_process_keeps_its_diagnostic(capfd: pytest.CaptureFixture[str]) -> None:
    """
    Preserve a failing test runner's standard-output evidence instead of discarding it.

    Args:
        capfd (pytest.CaptureFixture[str]): Captures the child process's actual output descriptor.

    Returns:
        None: Failure remains nonzero and its diagnostic is visible to the caller.
    """
    with pytest.raises(AutomationError):
        run([sys.executable, "-c", "print('synthetic failure evidence'); raise SystemExit(1)"], stream_output=True)
    assert "synthetic failure evidence" in capfd.readouterr().out
