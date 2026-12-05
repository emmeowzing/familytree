# Kinship

A sourced family-history archive with individual timelines, obituary evidence and readable household diagrams. The maternal Misso-Paolini and Fackler-Allis branches and paternal Doyle and Barry branches connect through Emma Doyle. Unconfirmed identities remain explicit research leads.

## Contents

- [Quick start](#quick-start)
- [Family tree](#family-tree)
- [Life and work](#life-and-work)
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

[![Three-generation family pedigree](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/kinship-network/kinship-network.png)](studies/kinship-network/kinship-network.svg)

The overview shows parents and grandparents. [All household diagrams](studies/households/README.md) keep every linked relative at readable scale. The [complete GraphML](studies/kinship-network/kinship-network.graphml) retains individual identities, household junctions, spouse links and provisional relationships.

## Life and work

[One merged event history](studies/event-history/README.md) traces every recorded life along a single tall, annotated timeline, from the latest dated observation back to the earliest. [Open the full SVG](studies/event-history/family-event-history.svg).

[Every person's research and obituary status](pkg/kinship-data/src/kinship_data/research/README.md) links life summaries, individual profiles, sources and next records. A notice mentioning a relative is not that relative's own obituary. Searches and archive failures are retained in [bounded receipts](pkg/kinship-data/src/kinship_data/research/searches.jsonl).

[Lifetime charts](studies/lifetimes/README.md) use horizontal names and numbered pages, including people with no dates. [Archive coverage](pkg/kinship-data/src/kinship_data/research/archives.md) distinguishes searchable holdings from unavailable pages. Research is ongoing; no all-newspaper or complete obituary coverage is claimed.

[Travel and migration](studies/travel/README.md) connects countries and travellers with retained manifest images, census-reported migration years and explicit candidate identities. [Port coverage](pkg/kinship-data/src/kinship_data/research/immigration.md) includes U.S. and Canadian arrivals, land borders, departures and returns.

## Branches and sources

- [Maternal tree · Misso–Paolini and Fackler–Allis](pkg/kinship-data/src/kinship_data/trees/maternal-misso-paolini/README.md) · [chart PNG](studies/households/maternal-misso-paolini.png) · [chart SVG](studies/households/maternal-misso-paolini.svg)
- [Paternal tree · Doyle](pkg/kinship-data/src/kinship_data/trees/paternal-doyle/README.md) · [chart PNG](studies/households/paternal-doyle.png) · [chart SVG](studies/households/paternal-doyle.svg)

[Country birthplace study](studies/country-density/README.md) · [NetworkX kinship graph](studies/kinship-network/README.md) · [Press and land records](studies/press-and-land/README.md)

[Source register](pkg/kinship-data/src/kinship_data/sources/README.md) | [Portraits](pkg/kinship-data/src/kinship_data/sources/photos.md) | [Historical addresses](pkg/kinship-data/src/kinship_data/sources/historical-addresses.csv) | [Evidence and research skill](SKILL.md) | [Directory index](docs/tree-index.md)

## Maintain the archive

The `kinship` package owns research and rendering code. `kinship-data` owns the bundled evidence under `pkg/kinship-data/src/kinship_data/`. Generated figures stay under `studies/`. Edit the data package in this checkout, then run the offline generators:

```sh
poetry run kinship-study households
poetry run kinship-study network
poetry run kinship-study lifetimes
poetry run kinship-study fackler
poetry run kinship-study travel
poetry run kinship-study history
poetry run kinship-study index
poetry run kinship-study timelines
poetry run kinship --root . render
poetry run kinship-study validate
poetry run pytest
```

[Research commands](docs/research.md) document inventory, query planning, bounded free searches, receipt recording and reviewed event updates. [The project skill](SKILL.md) preserves open questions, conflicting records and the recursive research workflow.

Add stable IDs and cited relationships to `family.json`, events to `timelines.json`, and per-person obituary assessments to `research/people.json`. Regenerate navigation and charts. The folder tree groups households; the graph and research records keep people separate.

Historical addresses belong to dated records. Current contact information and private living-person details are excluded. Original newspaper pages and memorial images are linked when redistribution rights are unclear.
