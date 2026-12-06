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

Generation lenience controls how tightly peers share a row. The default is `1`,
allowing one extra display row within each nominal generation. Use `0` to align
all peers, or `2` through `4` for more rows. The complete graph currently has ten
nominal generation levels; extra drawing rows do not add genealogical generations.

```sh
poetry run kinship-study network --generation-lenience 1
poetry run kinship-study all --generation-lenience 2
```

Each invocation records the selected value in the coverage receipt; omitting it
uses the default again. The renderer groups spouses into indivisible adjacent
chains and balances estimated card widths across the permitted rows. Earlier
generations remain below every later generation. Skipped generations and repeated
ancestry paths keep their existing evidence and identities. This is a deterministic
width-balancing heuristic, not a guarantee of the fewest line crossings.

The implementation distinguishes nominal `layout_levels` from `layout_rows`.
Invisible row-order constraints affect geometry only and are excluded from source
edge accounting. [Graphviz rank constraints](https://graphviz.org/docs/attrs/rank/)
align a selected row; [minimum edge length](https://graphviz.org/docs/attrs/minlen/)
supplies lower bounds on rank separation. Mechanical checks verify parent order,
partner adjacency, full coverage and non-overlapping card bounds after routing.

Couples have one relationship caption, with measured space between their cards.
Lower ancestry connections share a vertical stem before branching. A short partner
name identifies a branch belonging to one spouse; the receipt retains its original
person endpoints. Household membership remains labeled `household` unless a
partnership is sourced. A person with two partners keeps an individual ancestry
path when no single couple owns that connection.

The final fixed-position routing pass uses Graphviz's
[head clipping](https://graphviz.org/docs/attrs/headclip/) and
[tail clipping](https://graphviz.org/docs/attrs/tailclip/) controls to connect lines
to junction centers while retaining clipping at person cards. Shared stems are
drawing geometry, not additional people or relationship claims. Caption counts,
containment and clearance are checked after the Matplotlib draw.

Graphviz computes orthogonal geometry; Matplotlib applies the established chart
style. Partner chains occupy adjacent positions on the same row. A small junction
sits between each pair, with shared child paths attached only when both parent
roles are already recorded. A later spouse stays separate from an earlier
spouse's parentage. Mechanical checks verify adjacency, junction placement and
the absence of unrelated people between a pair.

Generation constraints describe layout, not birth dates or newly inferred
parents. A separate GraphML retains every source edge and its direction. Shared
lines can represent duplicate claims or an existing ancestry path; coverage
receipts account for every statement, and the statement register retains its
wording. Non-person connectors marked Parents not assigned never create ancestors.

Households, relationships and lifetimes each produce one complete figure.
Household panels keep person-specific parentage separate from a partner's
children. Unknown dates and unlinked people remain visible. Each generator
removes only its superseded numbered outputs after saving the replacement.

## Complete Mermaid navigation

The [complete family tree](../studies/family-tree/README.md) includes every active
identity, including disconnected candidates, and every source relationship. Its
[person register](../studies/family-tree/people.md) links citations and preserves
the direction, wording and status of each claim. The
[ancestor directory](../studies/family-tree/directory.md) follows recorded ancestry
recursively from the subject; repeated routes link to the same identity.

```sh
npm ci --prefix .config/diagrams
poetry run kinship-study family
poetry run kinship-study family --check
poetry run kinship-study diagrams
```

The pinned Mermaid renderer validates the complete source and retains a local
SVG in `.cache/diagrams/`. It uses an isolated browser profile. GitHub supports
[Mermaid code fences](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams).
Diagram link behavior depends on the viewer's
[Mermaid security configuration](https://mermaid.js.org/syntax/flowchart.html#interaction),
so the directory and register also provide ordinary Markdown links.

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
