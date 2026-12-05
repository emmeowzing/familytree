# Repository review

Observed December 5, 2026. This records the checks actually performed and remaining
work. It does not certify complete research, full standards compliance or hosted CI.

## Verified locally

- The research inventory contains 270 independently registered identities, including
  147 newly retained relatives and people connected through cited notices.
  First-name-only identities may eventually resolve to already named people.
- Seventeen subjects have matched personal obituary/death-notice citations. Candidate
  locators, absent matches and unsearched scopes remain distinct.
- Seventy-five focused tests cover household traversal, strict input permissions,
  incomplete archive responses, ignored search parameters, local scanning,
  restricted profiles, atomic writes, idempotent rendering, travel image custody,
  bounded 25-hop routes, correct in-law traversal, public-file validation,
  download receipts, preservation of earlier downloaded versions, and exact
  relationship types, direction, evidence and unlinked-person coverage.
- Attrs person, profile, event and relationship contracts generate eleven shipped
  JSON schemas. Strict cattrs conversion and semantic checks validate all 270
  identities, 239 relationship claims, 23 household connectors and 69 lineage
  links. Seven existing claims have no citation IDs; the report retains that gap.
  Property tests cover deterministic construction, round trips and input ownership;
  regressions distinguish biological ancestry cycles from ordinary family cycles.
- All eleven repository pre-commit checks pass, including schema freshness,
  generated outputs and archive integrity.
- New research modules pass strict mypy and documentation-contract checks.
  All Python files pass the configured Ruff checks.
- The graph retains 267 individuals and 23 household junctions. Nineteen household
  pages cover all 93 tree entries and explicit parentage links. Thirty relationship
  pages retain 177 statements involving the 147 additional identities. Twenty
  lifetime pages retain all 270 identities, including three unlinked research records.
  The seven-person pedigree and 120-person ancestral layout retain their stated
  scopes; the relationship pages preserve missing generations and step links.
- The merged event history retains 625 observations: 407 dated and 218 unplaced.
  These are source observations, not a count of unique events. All study generators
  ran with the expanded archive; collision, bounds, coverage and freshness checks passed.
- Diagram generators check label collisions and bounds. The refreshed figures passed
  those mechanical guards; no new visual inspection is claimed. Infant lifespans
  with birth and death in one calendar year are retained, with a regression test.
- Local validation checks source references, profile links, graph integrity,
  retained image checksums and generated research freshness.
- Six travel observations concerning five people retain two candidate manifest
  matches and four census-reported migration years. Five manifest images and four
  newspaper/directory page images were added, including one rejected namesake.
  No unique voyage count is inferred.
- The ancestral diagrams use the shared 11-point person-label size; relationship
  pages use their own bounded row layout. Full-graph viewing requires zoom;
  household pages provide local views. Person coverage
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

Both local distributions were rebuilt as wheels and source archives. The installed
wheels validate all 270 identities, 239 relationship claims and eleven schemas
outside the checkout, using the locked development environment's dependencies.
Contents checks exclude tests and caches. Builds ran from each package directory;
the local Poetry `-C` invocation failed with a duplicated `src/src` path, so no
successful `-C` build is claimed.
No registry upload, container, hosted service or release was created.
The archive uses public citations and short paraphrases. Selected original page images are retained with citations and checksums;
working downloads remain outside the repository. Living-person profiles retain
the existing name/relationship limits. The Italian birth-image download remains
blocked by its archive; its original viewer and partial translation are linked.
