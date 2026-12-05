# Repository review

Observed December 5, 2026. This records the checks actually performed and remaining
work. It does not certify complete research, full standards compliance or hosted CI.

## Verified locally

- The research inventory contains 79 independent identities, with 74 searchable
  historical profiles and five restricted or unidentified profiles.
- Eight subjects have matched personal obituary/death-notice citations. Candidate
  locators, absent matches and unsearched scopes remain distinct.
- Thirty-one focused tests cover household traversal, strict input permissions,
  incomplete archive responses, ignored search parameters, local scanning,
  restricted profiles, atomic writes, idempotent rendering, travel image custody,
  bounded 25-hop routes, correct in-law traversal, public-file validation,
  download receipts and preservation of earlier downloaded versions.
- New research modules pass strict mypy and documentation-contract checks.
  All Python files pass the configured Ruff checks.
- The graph retains 76 individuals and 13 household junctions. Ten household
  pages cover all 59 tree entries and explicit parentage links; six lifetime pages retain all graph people.
  The compact pedigree and complete aligned graph serve different reading scales.
- Diagram generators check label collisions. Rendered pages were inspected;
  a lifetime-axis/footer collision found by the guard was corrected.
- Local validation checks source references, profile links, graph integrity,
  retained image checksums and generated research freshness.
- Six travel observations concerning five people retain two candidate manifest
  matches and four census-reported migration years. Five manifest images and four
  newspaper/directory page images were added, including one rejected namesake.
  No unique voyage count is inferred.
- All person/country node labels use the shared 11-point size. Full-graph viewing
  requires zoom; household pages provide readable local views. Person coverage
  alone had missed some explicit parental links in household panels; the renderer
  now joins those links and checks edge coverage.
- The public acquisition command retrieved three NARA finding aids and two FHFA
  housing datasets into its ignored cache. The county deed index and assessment
  report supplied concrete instrument references; conflicting parcel acreage
  and deed pages remain explicitly unresolved.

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
The archive uses public citations and short paraphrases. Selected original page images are retained with citations and checksums;
working downloads remain outside the repository. Living-person profiles retain
the existing name/relationship limits. The Italian birth-image download remains
blocked by its archive; its original viewer and partial translation are linked.
