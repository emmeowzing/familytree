# Research workflow

## Packages and archive ownership

The code distribution is `pkg/kinship`, including every renderer under
`src/kinship/tools`. The independent `pkg/kinship-data` distribution contains
reviewed records, person pages, retained sources and study inputs beneath
`src/kinship_data`. Paths inside those records remain relative to that data root.
Generated diagrams and study reports live in the repository's `studies/` directory.

The sibling `pkg/kinship-questions` distribution owns the
[resumable common questionnaire](questions.md). Its catalog and progress journal
live with the data package. `kinship-questions --root . check` is the full-graph
research completion gate; `validate` checks stored integrity while work remains.

From this checkout, run `poetry sync` with Python 3.13. The lockfile installs all three
local packages. `poetry run kinship inventory` can read bundled records from any
working directory. Writes require an explicit `--root .` pointing at this checkout;
an installed data package is a reading snapshot. `kinship-study` locates the source
workspace and writes its generated outputs there. Use its top-level `--debug`
option for diagnostic logs, for example `poetry run kinship-study --debug travel`.

Build each distribution without publishing it:

```sh
(cd pkg/kinship && poetry build --output ../../.cache/packages)
(cd pkg/kinship-data && poetry build --output ../../.cache/packages)
(cd pkg/kinship-questions && poetry build --output ../../.cache/packages)
```

Activate the Python 3.13 project environment before building. Each command creates
a wheel and a source archive. Neither command uploads a package to a registry.

Install the pinned Python 3.13 environment with `poetry install --sync`. Run the
commands below through `poetry run`, or from `poetry env activate`'s activated
environment. The research
commands use only public sources and need no credentials. They never buy access,
send requests to librarians, or accept a search hit as a family relationship.

## Inventory and plan

Person, profile, life-record and relationship inputs have
[generated contracts](contracts.md). Run `kinship --root . contracts check` to
validate all identities, claims, sources and schema freshness. The inventory
and profile loaders enforce their contracts automatically.

```sh
kinship --root . inventory
kinship --root . inventory --start tree-proband
kinship --root . frontier --start tree-proband --max-depth 25
kinship --root . plan --person janet-barry
```

The full inventory includes every individual in a couple, graph-only ancestors,
and the separate Fackler research cluster. `--start` returns only the connected
component. Unlinked candidates remain visible in the full inventory. Namesakes
are not automatically merged.

`frontier` follows the currently recorded relationships for at most 25 hops and
returns one shortest route per person. Household, spouse, ancestry and research
association links are navigation aids; a route does not prove descent. Cycles do
not cause repeated searches. The output retains unlinked or out-of-range people,
the last evidence, next records and an explicit `exhausted: false` value. This
inventory neither searches new records nor certifies that 25 generations have
been researched. Each generated profile shows its current breadcrumb endpoint;
an unresolved birthplace or unavailable record keeps the trail open.

`research/people.json` stores each person's short life summary, supporting source
IDs, aliases, search restrictions, obituary status, and next records. Search
plans are read-only. Approved name-only living-person records and unnamed
placeholders have explicit restrictions.

## Search free newspapers

```sh
kinship --root . search --person clark-allis --query '"Clark Allis"' --max-pages 2
kinship --root . search --all --max-pages 1
kinship --root . search --person clark-allis --query '"Clark Allis"' --max-pages 2 --start-date 1900-01-01 --end-date 1925-12-31
```

The adapter uses the Library of Congress
[documented JSON API](https://www.loc.gov/apis/json-and-yaml/requests/parameters/).
The provider has no required official Python SDK for this interface; the standard
library supplies the bounded HTTP transport. Search runs save citation-only
receipts in `research/searches.jsonl`, use 25 results per page, and stop on an
access or transport failure. `--max-pages` accepts 1-20. A query override is for a
single selected person; `--all --query` is rejected before contacting an archive.
Searches can be incomplete because of pagination, OCR, digitized
holdings or access failures. A timeout or denial never means no record exists.

Requests explicitly select full-text pages and allow 55 seconds per request.
`--lccn` restricts the newspaper by its Library of Congress control number.
`--start-date` and `--end-date` filter returned publication dates locally; they
do not narrow the archive's pagination or reduce its query workload. Every
receipt states those bounds. The returned query must agree with the requested
name before results are accepted. A successful HTTP response alone is insufficient.

On December 5, 2026, a longer full-text request returned 16 page leads for
`"Clark Allis"`; identity review of those pages remains pending. An experiment
using documented `qs`/`ops` advanced parameters returned an empty effective query
and an unfiltered collection. The adapter therefore retains the general `q`
parameter and verifies the echoed query. The earlier timeout receipt remains.

Use the [archive catalog](../pkg/kinship-data/src/kinship_data/research/archives.md) to select local titles and
dates. Search name variants, initials, maiden and married names, then nearby
issues around a known event. Read the original page and match relatives, age,
place and occupation. Keep incompatible namesakes and incomplete identity
matches out of accepted timelines.

## Scan downloaded issues

The local scanner handles PDF files with a text layer and UTF-8 text exports.
Install Poppler with `brew bundle` on macOS; Linux requires `pdftotext` from
the system's Poppler package. It does not download or crawl blocked sites.
Use the archive's normal browser search and **PDF of this page** control, then
save selected issues in the ignored `.cache/research/issues/` directory. If a
human-verification prompt appears, leave the browser there for the operator.

Create `manifest.json` in that same directory. Each file path is relative to the
manifest and must remain beneath it. Use the stable public article/page URL,
never a download URL carrying a temporary access code or challenge token:

```json
[
  {
    "file": "issue.pdf",
    "url": "https://example.org/archive/1900-01-01/page-3",
    "title": "Example Gazette, January 1, 1900, page 3",
    "date": "1900-01-01"
  }
]
```

```sh
kinship --root . scan --all --manifest .cache/research/issues/manifest.json --max-pages 100
kinship --root . render
```

Each batch accepts 1-50 files of at most 50 MB each and extracts each file once.
`--max-pages` accepts 1-500 per file. Use `--person PERSON_ID` in place of
`--all` for one or several selected people. Name matching normalizes case and
whitespace and includes reviewed aliases. It never assigns an identity or adds
an event automatically. Image-only/blank pages, extraction failures and page
limits produce incomplete receipts, never a completed negative search.

PDF bytes and extracted prose stay local; receipts contain citations, names,
page numbers and coverage limits. Downloads are not automatically removed.
Retain them only as long as needed for review, then remove the task's copies.
The repository does not publish scans or article text through this command.

## Retain external search evidence

```sh
kinship --root . record --input reviewed-searches.json
```

The input is a JSON array matching the `Attempt` record in
[`research/models.py`](../pkg/kinship/src/kinship/research/models.py). Each receipt has `person_ids`,
`provider`, actual `queries`, `observed_at`, `outcome`, `scope`, `notes`, `hits`
and `pages`. Each hit has `url`, `title` and optional `date`. Allowed outcomes
are `results`, `no-match`, `partial`, `denied` and `error`.

Record actual work with its real date and bounds, not proposed searches. Receipts
are append-only and identical imports are ignored. Public web-index receipts
cover one returned result batch; they do not certify a newspaper collection was
searched exhaustively. Keep raw article text, private addresses and account
information out of receipts.

## Update reviewed timelines

Register the source in [`sources/README.md`](../pkg/kinship-data/src/kinship_data/sources/README.md) first. Prepare
an event JSON object with `date`, `event`, `status`, `sources`, and optional
`basis` and `related` fields. Preview it before writing:

```sh
kinship --root . event --person clark-allis --input reviewed-event.json
kinship --root . event --person clark-allis --input reviewed-event.json --apply
kinship-study timelines
kinship --root . render
```

The event command validates source/person references, evidence status and the
basis for qualified events. Apply uses a lock and atomic replacement; identical
events are not appended twice. Dates are source-qualified text, so approximate
periods remain approximate. Update lifespan endpoints only after separately
reviewing their evidence.

An obituary is `matched` only when it concerns this person and identity evidence
agrees. `candidate` retains a possible match or an index locator awaiting the
article. `not-located` means the bounded searches did not establish a personal
obituary; `not-searched` means no search has yet been made; `restricted` records
the identity/privacy limit. A mention in a relative's obituary is not the
subject's own obituary. Read the article body: several funeral-home template
headings incorrectly show December 31, 1969.

## Lifetime coverage

The lifetime register is independent of the family-link confidence. A documented
candidate's life can be shown without establishing that the candidate is an
ancestor. Every identity remains in the chart, including unknown dates and
name-only research restrictions.

```sh
poetry run kinship --root . lifetimes audit --gaps
poetry run kinship --root . lifetimes audit --person walter-lewis
```

The JSON result includes archive-wide counts, selected people, retained citations,
qualifications, next records and the current register's SHA-256 digest. The
read-only command never searches an archive or changes research state.

Prepare a JSON map keyed by person ID, with complete replacement lifespan entries.
Use `birth_year` and `death_year` for supported years. Use `birth_year_range` or
`death_year_range` for an inclusive pair of differing years, and explain its
evidence in `note`. A range cannot coexist with a single value for that endpoint.
Keep census estimates, source disagreements and provisional family links explicit.
`observed_years` are dated observations, not invented birth or death dates.

```sh
poetry run kinship --root . lifetimes record --input .cache/research/reviewed-lifetimes.json
poetry run kinship --root . lifetimes record --input .cache/research/reviewed-lifetimes.json --expected-digest REVIEWED_SHA256 --apply
poetry run kinship-study lifetimes
poetry run kinship-study history
```

Replace `REVIEWED_SHA256` with the digest from the audit used to prepare the batch.
The first command previews validation. The apply step rejects unknown identities,
unregistered citations, invalid chronology, new dates outside a person's permitted
scope, and a changed register. It uses a local advisory lock and atomic replacement.
Source registrations, person summaries and reviewed timeline observations are
maintained alongside the lifetime input. Changing them also reopens affected
questionnaire responses until reviewed against the new evidence.

The [lifetime study](../studies/lifetimes/README.md) lists every person's date
coverage. Its hatched end caps show conflicting or bounded years; unknown dates
are never extended to the present.

## Check and regenerate

```sh
kinship --root . render --check
kinship-study validate
poetry run pre-commit run --all-files
```

Rendering updates the full register and per-profile obituary sections. Check
mode reports stale output without writing. INFO audit logs go to stderr;
`kinship --root . --debug COMMAND` enables diagnostics. JSON stays on
stdout. Local checks do not establish successful hosted CI or archive coverage.

The local hooks cover all Python formatting and lint, strict typing and docstring
contracts for the new research module, synthetic archive-boundary tests, local
links, graph integrity, and generated research freshness. Legacy plotting and
timeline modules do not yet have complete strict typing or docstring contracts.
Hosted CI and complete nested README contents automation remain audit findings.

## Travel observations

`poetry run kinship --root . travel` validates and prints
`research/travel.json`; add `--person jonathan-sr` for one individual or `--check`
for validation without record output. This read-only command does not refresh
archives. Manifest observations require retained original images under `sources/`.
All records require a known person and registered source. Candidate identity,
reported migration, country wording and unknown ports remain explicit.

Run `poetry run kinship-study travel` after reviewing travel data to
regenerate the country/person graph, GraphML and evidence table. Add `--debug`
for diagnostic logs on stderr. Six current observations concern five people;
observations are not a count of distinct voyages. The
[immigration scope](../pkg/kinship-data/src/kinship_data/research/immigration.md) records the actual port searches
and unresolved outbound, return and land-border checks.
