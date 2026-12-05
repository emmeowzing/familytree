# Repository review

Observed December 5, 2026. This records the checks actually performed and remaining
work. It does not certify complete research, full standards compliance or hosted CI.

## Verified locally

- The research inventory contains 69 independent identities, with 64 searchable
  historical profiles and five restricted or unidentified profiles.
- Eight subjects have matched personal obituary/death-notice citations. Candidate
  locators, absent matches and unsearched scopes remain distinct.
- Seventeen focused tests cover household traversal, strict input permissions,
  incomplete archive responses, ignored search parameters, local scanning,
  restricted profiles, atomic writes and idempotent rendering.
- New research modules pass strict mypy and documentation-contract checks.
  All Python files pass the configured Ruff checks.
- The graph retains 58 individuals and eight household junctions. Six household
  pages cover all 46 tree entries; five lifetime pages retain all graph people.
  The compact pedigree and complete aligned graph serve different reading scales.
- Diagram generators check label collisions. Rendered pages were inspected;
  a lifetime-axis/footer collision found by the guard was corrected.
- Local validation checks source references, profile links, graph integrity,
  retained census files and generated research freshness.

## Remaining work

| Priority | Gap | Next action |
| --- | --- | --- |
| High | Most subjects still lack a verified personal obituary. | Continue the archive title/date searches and inspect original pages; use the retained receipts to avoid repeating completed scopes. |
| High | General web results and OCR do not establish identities. | Match names, dates, relatives and localities before adding accepted events or relationships. |
| Medium | No hosted CI workflow validates this repository. | Add an authorized source-check workflow with the same local checks and explicit PR-event coverage. No hosted pass is claimed. |
| Medium | Complete source-intent graph custody and the full standards review remain unfinished. | Establish the approved project graph client, retain inspected source bindings, and finish the outstanding review coverage. |
| Medium | Strict typing and complete function contracts cover new research modules, not every legacy renderer. | Extend checks as each legacy module is maintained, preserving rendering behavior. |
| Medium | Nested README contents are not maintained by a common updater/checker. | Integrate an updater with the existing generators and verify all README entrypoints. |
| Medium | Test coverage is not measured or published. | Add a source-scoped coverage producer before displaying a coverage badge. |
| Low | Existing visualization dependencies have pending upgrade proposals. | Review compatible upstream versions and regenerate figures with the pinned updated environment. |

No package, container, hosted service or release was created by this work.
The archive uses public citations and short paraphrases. Downloaded newspaper
files remain in ignored local storage; living-person profiles retain the existing
name/relationship limits.
