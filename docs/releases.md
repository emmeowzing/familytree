# Signed releases

Kinship releases contain three wheels and three source archives. They are attached
to a signed Git tag's immutable GitHub release, with signature bundles, public key,
key fingerprint, checksum manifest, source provenance and the contribution inventory.
No PyPI publication is configured. The existing `v0.0.1` tag remains untouched.

## Configure signing once

Prerequisites: repository administrator access through `gh auth login`, Cosign from
[the automation manifest](../.config/automation.json), and the locked project
environment. Run from this checkout on macOS or Linux:

```sh
poetry run python -m scripts.ci setup-signing \
  --repo emmeowzing/kinship \
  --key-dir "$HOME/.local/share/kinship-signing"
```

The helper prompts for a nonempty key password, or reads `COSIGN_PASSWORD` from
the existing process environment. Supply that environment through an encrypted
secret manager. Keep the password there, separately from the encrypted key pair.
The helper creates or reuses `cosign.key` and `cosign.pub` in a private directory,
refuses incomplete key pairs and Git checkout locations, and verifies the pair
before upload. It records the public `COSIGN_PUBLIC_KEY_SHA256` trust anchor before
using stdin to set repository secrets `COSIGN_PRIVATE_KEY` and `COSIGN_PASSWORD`.
It never prints or persists the password, and it refuses a conflicting existing
fingerprint. Existing signing secrets without a fingerprint require recovery of
their verified trust anchor before setup can proceed. An established remote key
requires its original local recovery pair. Reuse the same `--repo` and `--key-dir`
after a partial setup.

The encrypted key backup remains until the owner removes it; there is no automatic
rotation, deletion or retention service. The password decrypts the private key.
Repository Actions can read the two secrets only where the workflow exposes them;
review changes to those workflows and the trusted tag-verification key. No secret
or authenticated session is stored in Git, dependency caches or run artifacts.

Cosign's normal signing service receives the public signature, artifact digest
and public verification material for transparency proofs. It does not receive
the encrypted private key or its password. Public transparency records can persist
after a release is removed. The release's attached public key is useful only
after comparison with an independently retained fingerprint.

## Prepare a release

Run the full local hooks and review the resulting branch before merging through
the protected default branch. The next unused patch after the existing tag is
`v0.0.2`; recheck the tag list before executing this example:

```sh
git fetch origin --tags
git switch master
git merge --ff-only origin/master
poetry run pre-commit run --all-files
git tag -s v0.0.2 -m "Kinship v0.0.2"
git verify-tag v0.0.2
git push origin refs/tags/v0.0.2
```

The workflow imports only the committed public key at
[git-tag.asc](../.config/signing/git-tag.asc) into an isolated keyring. It rejects
lightweight tags, invalid signatures and tags pointing at another commit. Git
commit signing and Cosign artifact signing are distinct key lifecycles. Changing
either trusted identity requires a separate reviewed update.

Only a version-tag push can publish. A pull request, branch push or manual check
cannot access the release stage. Versions follow `vMAJOR.MINOR.PATCH`, optionally
with a Python `a`, `b` or `rc` suffix and number, such as `v0.0.2rc1`.
The build stages package the exact tagged tree, deriving all three distribution
versions and sibling dependencies from that tag in a temporary directory. They
do not mutate the checkout. `SOURCE_DATE_EPOCH` comes from the tagged commit.

After pushing a release tag, use its [Actions view](https://github.com/emmeowzing/kinship/actions/workflows/ci.yml)
for the run's last observed state. A triggered workflow is not a verified release.
This document does not ask an assistant to monitor that run automatically.

## Publication and retry behavior

The pipeline runs quality, parallel tests, dependency security, builds and isolated
installation before signing. It then resolves a contribution inventory, signs
final bytes, verifies every signature and checksum, uploads a draft, downloads
the draft into a fresh directory, and verifies it before publication. The final
acceptance job downloads the published attachments independently and requires
GitHub's immutable state. A skipped or failed publisher fails acceptance.

Interrupted drafts may replace uploads only for the same source revision. A public
release retry verifies its existing bytes; it never replaces or deletes them.
New signature envelopes may differ while the signed deliverables, source metadata,
contribution inventory and trusted key must remain equivalent. Different payload
bytes require a new release decision and a new version.

Contributor notes run only after published-output verification. One signed
`changes.json` supplies release notes and PR notices. The range uses the highest
reachable earlier published version in the same major/channel; prereleases use
the same base version. With no preceding release, reachable history is the explicit
baseline. Only merged PR revisions in that range are included. Notices mention
the opener, link the exact version and use a stable marker for retries; retrying
communication does not rebuild or republish artifacts.

## Independently verify a download

With Cosign and GitHub CLI installed, obtain the fingerprint independently from
the maintainer or your reviewed repository configuration. Run from this checkout:

```sh
gh release download v0.0.2 --repo emmeowzing/kinship --dir .cache/verify-v0.0.2
export COSIGN_PUBLIC_KEY_SHA256="$(gh variable get COSIGN_PUBLIC_KEY_SHA256 --repo emmeowzing/kinship)"
poetry run python -m scripts.ci verify --directory .cache/verify-v0.0.2
```

The public fingerprint is not a secret. Reading it from an authenticated,
independently trusted repository configuration is distinct from trusting the
copy shipped with the downloaded artifacts. Verification rejects extra or missing
attachments, traversal names, symlinks, changed hashes, wrong source identity,
untrusted keys and invalid signatures. The repository command also requires all
six distribution artifacts, rather than merely verifying whichever files happen
to be present.

For a review without creating keys or releasing anything:

```sh
poetry run python -m scripts.ci --help
poetry run python -m scripts.ci setup-signing --help
poetry run python -m scripts.ci events
poetry run pytest tests/test_automation.py
```

See [Cosign blob signing](https://docs.sigstore.dev/cosign/signing/signing_with_blobs/)
and [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
for the upstream contracts. Tests with a substituted signature backend validate
control flow and tamper handling; they do not establish a real cryptographic or
hosted release pass.
