# Study generation

The [study index](../studies/README.md) links every maintained figure and its
stated evidence scope. Run all generators from the existing checkout with Python
3.13, the locked Poetry environment and Graphviz installed:

```sh
poetry sync
poetry run kinship-study all
```

The command updates person research views and timelines, renders the studies,
regenerates navigation and the merged event history, then validates references,
coverage and retained source checksums. It reads local evidence and pinned map
assets. It does not search archives or geocode new places. INFO audit messages go
to stderr; put `--debug` before the subcommand for diagnostic logging.

## Family views

The historical ancestry plot follows explicit ancestry links from the subject,
including provisional links and approved name-only current anchors. It does not
follow spouses or siblings into unrelated ancestry. The complete plot includes
every active identity, former relationships and disconnected research leads.
Both use top-down generation ordering, the established pastel evidence colors,
rounded person cards and 240-dpi PNG exports. SVG remains scalable. Canvas width
grows to keep names at the same font size.

Graphviz computes orthogonal geometry; Matplotlib applies the established chart
style. Generation constraints describe layout, not birth dates or newly inferred
parents. A separate GraphML retains every source edge and its direction. Shared
lines can represent duplicate claims or an existing ancestry path; coverage
receipts account for every statement, and the statement register retains its
wording. Non-person connectors marked Parents not assigned never create ancestors.

Households, relationships and lifetimes each produce one complete figure.
Household panels keep person-specific parentage separate from a partner's
children. Unknown dates and unlinked people remain visible. Each generator
removes only its superseded numbered outputs after saving the replacement.

## Geographic and documentary evidence

The attrs-based location schema separates physical presence, property association
and document origin. Filing or publication places never prove a visit. Each
coordinate represents an explicitly named locality, county, region or country,
with its own source and precision. Only independently sourced movement statements
become connecting lines; ordering birth and death places never invents a journey.

The world map uses checksum-pinned Natural Earth datasets, public-domain Census
coordinates and the cited municipal or gazetteer references. Broad-area markers
and candidate passengers remain distinct. The data package contains the retained
assets for offline rendering. Use these queries to inspect evidence:

```sh
poetry run kinship --root . locations
poetry run kinship --root . locations --person thomas-allis
poetry run kinship --root . locations --role document-origin
poetry run kinship-study geography
poetry run kinship-study records
```

The country plot counts each active identity once and distinguishes sourced,
candidate, conflicting, unknown and restricted birthplace records. The historical
record plot includes only entries with a supported plotting year. Its table
preserves index-only, identity and transaction limitations. Neither figure claims
exhaustive research.

## Verification

The tests cover typed generation constraints, unlinked identities, parent ownership,
source multiplicity, geographic roles, restricted subjects, duplicate births and
candidate or conflicting countries. Rendering checks node bounds and generation
order, text fit, plot-specific label collisions and full inventory coverage.
These mechanical checks do not establish that every line is visually easy to
follow or that every historical claim is true. No new image inspection is claimed.
