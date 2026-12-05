# Family lifetimes by calendar year

[Large PNG](family-lifetimes.png) · [Zoomable SVG](family-lifetimes.svg) · [Dates and source IDs](lifespans.json) · [Source register](../../sources/README.md)

This is the chronological companion to the [generation-aligned family tree](../kinship-network/README.md). Recent years are at the top and earlier years are below. The top heading for each column names the person whose vertical box, if present, is plotted below it. The maternal and paternal sides are separate.

- **Filled box:** birth to death where both years are supported. Hatching flags an approximate endpoint.
- **Dashed box:** a record-supported portion only, not a complete lifespan. An open or uncertain endpoint must not be read as a birth or death year. In particular, being listed as having predeceased someone does not establish the year of death.
- **Open circle:** one dated observation, with no span to plot.
- **Asterisk:** no dates plotted; the person remains in the chart heading and the family tree.

Census-derived birth years are estimates from the reported age, often spanning two possible calendar years. No box is extended to the present by default. Dates are recorded at year precision, not a claim about birthdays or exact durations. Family-approved names do not imply permission to add unpublished birth dates.

Regenerate after the kinship graph: `python tools/render_lifetimes.py`.
