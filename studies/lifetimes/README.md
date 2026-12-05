# Family lifetimes by calendar year

[Large PNG](family-lifetimes.png) | [Zoomable SVG](family-lifetimes.svg) | [Dates and source IDs](../../pkg/kinship-data/src/kinship_data/studies/lifetimes/lifespans.json) | [Source register](../../pkg/kinship-data/src/kinship_data/sources/README.md)

Which recorded lives and dated observations overlap in time?

All 123 independently registered people and unresolved identities appear exactly once on 10 pages, including those without dates. Maternal, paternal, subject and unlinked research records have separate groups. Time runs left to right on the same year scale on every page. An unlinked identity is not an additional confirmed relative.

- **Filled box:** birth to death where both years are supported. Hatching flags an approximate endpoint.
- **Dashed box:** only the record-supported portion of a life. An uncertain endpoint is not a birth or death year.
- **Open circle:** one recorded year, including birth and death within the same calendar year.
- **No dates recorded:** the identity is retained without an invented lifespan.

Census-derived years are estimates. No box extends to the present by default, and being named as having predeceased someone does not establish a death year. Family-approved names do not authorize unpublished birth dates.

Regenerate from the data package: `poetry run kinship-study lifetimes`.

## All pages

| Page | Records | Figure |
| --- | --- | --- |
| 1 | Maternal: 16 identities | [PNG](family-lifetimes.png) / [SVG](family-lifetimes.svg) |
| 2 | Maternal: 16 identities | [PNG](family-lifetimes-02.png) / [SVG](family-lifetimes-02.svg) |
| 3 | Maternal: 16 identities | [PNG](family-lifetimes-03.png) / [SVG](family-lifetimes-03.svg) |
| 4 | Maternal: 13 identities | [PNG](family-lifetimes-04.png) / [SVG](family-lifetimes-04.svg) |
| 5 | Paternal: 16 identities | [PNG](family-lifetimes-05.png) / [SVG](family-lifetimes-05.svg) |
| 6 | Paternal: 16 identities | [PNG](family-lifetimes-06.png) / [SVG](family-lifetimes-06.svg) |
| 7 | Paternal: 16 identities | [PNG](family-lifetimes-07.png) / [SVG](family-lifetimes-07.svg) |
| 8 | Paternal: 10 identities | [PNG](family-lifetimes-08.png) / [SVG](family-lifetimes-08.svg) |
| 9 | Subject: 1 identities | [PNG](family-lifetimes-09.png) / [SVG](family-lifetimes-09.svg) |
| 10 | Unlinked research identities: 3 identities | [PNG](family-lifetimes-10.png) / [SVG](family-lifetimes-10.svg) |

[The page manifest](pages.json) preserves person IDs for independent coverage checks.
