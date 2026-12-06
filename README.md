# Kinship

A sourced family-history archive with individual timelines, obituary evidence and readable household diagrams. The maternal Misso-Paolini and Fackler-Allis branches and paternal Doyle and Barry branches connect through Emma Doyle. Unconfirmed identities remain explicit research leads.

## Contents

- [Quick start](#quick-start)
- [Family tree](#family-tree)
- [Life and work](#life-and-work)
- [Current relatives](#current-relatives)
- [Data contracts](#data-contracts)
- [Branches and sources](#branches-and-sources)
- [Maintain the archive](#maintain-the-archive)

## Quick start

Use Python 3.13 and Poetry. On macOS, `brew bundle` installs the native prerequisites.

```sh
poetry sync
poetry run kinship --root . inventory
poetry run kinship --root . render --check
```

## Family tree

[![Historical ancestry](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/kinship-network/kinship-ancestors.png)](studies/kinship-network/kinship-ancestors.svg)

The ancestry view follows the recorded ancestral line with approved name-only current anchors. [The complete network, including current relatives](studies/kinship-network/kinship-network.svg), uses the same top-down hierarchy. Spouses sit side by side with adjoining junctions. [The complete Mermaid family tree](studies/family-tree/README.md) links every person to sources, and the [ancestor directory](studies/family-tree/directory.md) provides clickable hierarchical navigation. [One household chart](studies/households/README.md) and [one relationship chart](studies/current-relatives/README.md) retain the complete active inventory. The [complete GraphML](studies/kinship-network/kinship-network.graphml) retains individual identities, household junctions, spouse links and provisional relationships.

## Life and work

[![Recorded occupations](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/work-and-service/occupations.png)](studies/work-and-service/README.md)

The [work and service study](studies/work-and-service/README.md) records civilian work for 29 people and affirmative military-service evidence for 10. Its pie counts each supported person-category pair once, allowing several careers per person. It lists every retained service observation, including candidates, and keeps missing work histories visible.

| Relative | Work and contributions supported by retained evidence |
| --- | --- |
| Roger L. Misso | Eastman Kodak employee, Marine Corps service in 1959-1963, parish usher and former Knights of Columbus Grand Knight. |
| Janet Doyle Wooldridge and Bonnie Fackler Stremich | Janet was a nurse's aide at Orleans County Nursing Home; Bonnie worked as a certified nursing assistant for 46 years. |
| James L. Fackler | Orleans County dispatcher and farmer. |
| John Philip Fackler Sr., John Philip Fackler Jr. and Leonard Fackler | Cigar-making and agricultural occupations; company ownership and the identities behind some business listings remain unresolved. |
| Clark Allis and Thomas Wells Allis | Clark's fruit-growing and association work; Thomas's pioneer-farming memoir and reported service as a justice of the peace. |
| George N., Daniel Ganson and Wesley Alpheus Aber | Civil War service in official publications; their proposed relationship to Jeanette Aber remains unproved. |
| Wesley Fillmore Barry | Farmer and later mechanic; official Civil War records identify the 8th New York Artillery and later 10th Infantry. Conflicting record details are preserved. |
| Walter M. Lewis | Farmer; private in the 1st New York Artillery, Battery K then H, September 1864 to May 1865. |
| Earl James Doyle | U.S. Army PFC in World War II, recorded in a VA-derived burial listing. Guarding German POWs near New York City remains family-reported. |
| John Francis Panek | Two years in the Army, thirty years at Kodak, and development of Panek Farms, reported in his obituary. |
| Otto Misso and Joseph Piazza Sr. | Otto's obituary reports World War II service and Harrison Radiator employment. Joseph's spouse's obituary identifies him as a veteran; branch and unit remain unknown. |
| Abijah Lewis, Arthur and Ivan Barry, John M. Doyle, David G. Pratt | Carpentry in retained census and obituary evidence. |

The [work, contributions and service review](pkg/kinship-data/src/kinship_data/research/work-and-service.md) provides sources, additional people and open employment, company, property and military questions. An occupation does not establish business ownership, and a draft record alone would not establish service.

The [military review of all 54 ancestor identities](pkg/kinship-data/src/kinship_data/research/military-review.md) distinguishes affirmative evidence, provisional matches, bounded searches and name-only restrictions.

[Service assignments](pkg/kinship-data/src/kinship_data/research/service-assignments.md) separate individual records from unit history. [International research](pkg/kinship-data/src/kinship_data/research/international-records.md) records the actual searches and remaining origin questions. The [official repository catalog](pkg/kinship-data/src/kinship_data/research/repositories.md) routes every mapped place and lists business registries for all 50 states, Canada and the referenced European countries.

[One merged event history](studies/event-history/README.md) traces every recorded life along a single tall, annotated timeline, from the latest dated observation back to the earliest. [Open the full SVG](studies/event-history/family-event-history.svg).

[Every person's research and obituary status](pkg/kinship-data/src/kinship_data/research/README.md) links life summaries, individual profiles, sources and next records. A notice mentioning a relative is not that relative's own obituary. Searches and archive failures are retained in [bounded receipts](pkg/kinship-data/src/kinship_data/research/searches.jsonl).

[One lifetime chart](studies/lifetimes/README.md) retains every active identity, including people with no dates. [Archive coverage](pkg/kinship-data/src/kinship_data/research/archives.md) distinguishes searchable holdings from unavailable pages. Research is ongoing; no all-newspaper or complete obituary coverage is claimed.

[Travel and migration](studies/travel/README.md) connects countries and travellers with retained manifest images, census-reported migration years and explicit candidate identities. [Port coverage](pkg/kinship-data/src/kinship_data/research/immigration.md) includes U.S. and Canadian arrivals, land borders, departures and returns.

## Current relatives

[The descendant register](pkg/kinship-data/src/kinship_data/research/current-relatives.md) includes Emma's sisters Lindsey, Serena and Jillian Doyle; confirmed cousins; both parents' named siblings; and the wider families reached through the cited notices. [One relationship chart](studies/current-relatives/README.md) retains 269 active identities and 302 relationship or unlinked-person rows, with the source and exact relationship type beside each link. Some relatives have only a first name in a source and remain unresolved identities.

The complete network plot and GraphML include these relationships. The historical ancestry view follows only the recorded ancestral line. Later-life spouses remain, but their separate families are not expanded without an independent blood connection; [scope decisions](pkg/kinship-data/src/kinship_data/research/scope.md) preserve the uncertainty. Missing parents, step relationships and named companions remain explicit; a shared surname or property does not supply a parent-child link.

## Data contracts

Typed attrs records and strict cattrs conversion define every person, research profile, life record, relationship, work observation and repository route. Fifteen JSON schemas are generated from those declarations. Validation checks identity coverage, source references and relationship endpoints while keeping household layout separate from genealogical claims.

```sh
poetry run kinship --root . contracts check
poetry run kinship --root . contracts schema --name person-record
poetry run kinship --root . contracts schema --name relationship
```

[The contract guide](docs/contracts.md) explains relationship types, evidence status, schema generation, JSON export and the reviewed format migration. These commands read local files and need no credentials.

## Branches and sources

- [Maternal tree · Misso–Paolini and Fackler–Allis](pkg/kinship-data/src/kinship_data/trees/maternal-misso-paolini/README.md) · [chart PNG](studies/households/households.png) · [chart SVG](studies/households/households.svg)
- [Paternal tree · Doyle](pkg/kinship-data/src/kinship_data/trees/paternal-doyle/README.md) · [chart PNG](studies/households/households.png) · [chart SVG](studies/households/households.svg)

[All studies](studies/README.md) · [World map](studies/world-map/README.md) · [Country birthplace study](studies/country-density/README.md) · [NetworkX kinship graph](studies/kinship-network/README.md) · [Press and land records](studies/press-and-land/README.md)

[Source register](pkg/kinship-data/src/kinship_data/sources/README.md) | [Portraits](pkg/kinship-data/src/kinship_data/sources/photos.md) | [Historical addresses](pkg/kinship-data/src/kinship_data/sources/historical-addresses.csv) | [Evidence and research skill](SKILL.md) | [Directory index](docs/tree-index.md)

## Maintain the archive

The `kinship` package separates domain records, storage, graphs, research, analysis, presentation, validation and CLI composition. `kinship-questions` separates questionnaire models, persistence, workflow and commands. `kinship-data` owns the bundled evidence under `pkg/kinship-data/src/kinship_data/`. Generated figures stay under `studies/`. See the [package hierarchy](docs/architecture.md). Edit the data package in this checkout, then run the offline generators:

```sh
poetry run kinship-study all
poetry run pytest
```

[Research commands](docs/research.md) document inventory, query planning, bounded free searches, receipt recording and reviewed event updates. [The project skill](SKILL.md) preserves open questions, conflicting records and the recursive research workflow.

Add stable IDs and cited relationships to `family.json`, events to `timelines.json`, and per-person obituary assessments to `research/people.json`. Regenerate navigation and charts. The folder tree groups households; the graph and research records keep people separate.

Historical addresses belong to dated records. Current contact information and private living-person details are excluded. Original newspaper pages and memorial images are linked when redistribution rights are unclear.
