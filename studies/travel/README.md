# Travel and migration evidence

Countries and travellers are separate nodes. Solid green links preserve census-reported immigration years; amber dashed links are manifests whose family identity remains unresolved. Dotted grey links show country context, not a physical route.

[![Countries and travellers](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/travel/travel.png)](travel.svg)

[Open the full travel graph](travel.svg) | [Explore all historical places](../world-map/README.md)

<!-- toc:start -->
- [Evidence table](#evidence-table)
- [Reproduce](#reproduce)
<!-- toc:end -->

## Evidence table

The two John Fackler records may concern one migration, so observations are not unique journey counts. Bavaria retains its original country wording within the Germany grouping. No outbound or return journey has been established.[^scope]

| Traveller | Date | Evidence and identity | Departure | Arrival | Vessel | Original or source |
| --- | --- | --- | --- | --- | --- | --- |
| Frederick Francis Blissett | 1873 (reported in 1900) | reported-migration; matched | Unknown | Unknown | Unknown | S74 (transcription; original pending) |
| Sarah (Collier) Blissett | 1873 (reported in 1900) | reported-migration; matched | Unknown | Unknown | Unknown | S74 (transcription; original pending) |
| Fackler Johann | 1854-03-31 (declaration) | manifest; candidate | Havre | New York | Mary Elizabeth | S58; [image 1](../../pkg/kinship-data/src/kinship_data/sources/fackler-1854-m237-136-593.jpg), [image 2](../../pkg/kinship-data/src/kinship_data/sources/fackler-1854-m237-136-595.jpg) |
| Giovanni Misso | 1911-08-29 | manifest; candidate | Naples (original); Genoa (index) | New York | Duca di Genova | S57; [image 1](../../pkg/kinship-data/src/kinship_data/sources/misso-1911-1738-107.jpg), [image 2](../../pkg/kinship-data/src/kinship_data/sources/misso-1911-1738-109.jpg) |
| John Fackler | 1854 (reported in 1900) | reported-migration; matched | Unknown | Unknown | Unknown | S49 (transcription; original pending) |
| Elizabeth Fackler | 1853 (reported in 1900) | reported-migration; matched | Unknown | Unknown | Unknown | S49 (transcription; original pending) |
| Elizabeth D. Fackler | 1885 (reported in 1900) | reported-migration; matched | Unknown | Unknown | Unknown | S49 (transcription; original pending) |
| J. Arthur Elson | 1895 (reported in 1900) | reported-migration; matched | Unknown | Unknown | Unknown | S49 (transcription; original pending) |

## Reproduce

From the repository root, with the locked Poetry environment installed:

```sh
poetry run kinship --root . travel
poetry run kinship-study travel
```

Add `--debug` to the renderer for diagnostic logs on stderr. Every country/person label uses the shared 14-point size; the renderer checks label collisions and box containment.

[^scope]: [Structured crossing evidence](../../pkg/kinship-data/src/kinship_data/research/travel.json), [source graph](travel.graphml) and [port coverage](../../pkg/kinship-data/src/kinship_data/research/immigration.md).
