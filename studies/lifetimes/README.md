# Family lifetimes by calendar year

[Large PNG](family-lifetimes.png) · [Zoomable SVG](family-lifetimes.svg) · [Dates and source IDs](lifespans.json) · [Source register](../../sources/README.md)

This is the chronological companion to the [kinship overview and household views](../kinship-network/README.md). Each person has a horizontal label and a horizontal span. Time runs from left to right on the same year scale on every page. The maternal, paternal and subject records are separate; all 58 graph people appear exactly once, including those without dates.

- **Filled box:** birth to death where both years are supported. Hatching flags an approximate endpoint.
- **Dashed box:** a record-supported portion only, not a complete lifespan. An open or uncertain endpoint must not be read as a birth or death year. In particular, being listed as having predeceased someone does not establish the year of death.
- **Open circle:** one dated observation, with no span to plot.
- **No dates recorded:** the person remains in the chart without an invented lifespan.

Census-derived birth years are estimates from the reported age, often spanning two possible calendar years. No box is extended to the present by default. Dates are recorded at year precision, not a claim about birthdays or exact durations. Family-approved names do not imply permission to add unpublished birth dates.

Regenerate after the kinship graph: `poetry run python tools/render_lifetimes.py`.

## All pages

| Page | Records | Figure |
| --- | --- | --- |
| 1 | Maternal, earlier records | [PNG](family-lifetimes.png) / [SVG](family-lifetimes.svg) |
| 2 | Maternal, middle records | [PNG](family-lifetimes-02.png) / [SVG](family-lifetimes-02.svg) |
| 3 | Maternal, later and undated records | [PNG](family-lifetimes-03.png) / [SVG](family-lifetimes-03.svg) |
| 4 | Paternal records | [PNG](family-lifetimes-04.png) / [SVG](family-lifetimes-04.svg) |
| 5 | Subject, no dates | [PNG](family-lifetimes-05.png) / [SVG](family-lifetimes-05.svg) |

[The page manifest](pages.json) records each page's person IDs so coverage can be checked without reading image text.
