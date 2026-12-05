# Family history archive

Two browsable branch trees join through Emma Doyle in the kinship graph. The maternal branch includes the Misso–Paolini and Fackler–Allis lines; the paternal branch follows the Doyle household. Older linked people may be supported by published transcriptions rather than an original image. “Earliest” means the earliest generation the evidence can connect, not the date the modern digital scan was published. No unlinked older person is inserted to fill a gap.

## Family tree

[![Family tree: Emma Doyle at the top, with maternal and paternal branches](studies/kinship-network/kinship-network.png)](studies/kinship-network/kinship-network.svg)

Select the image for the zoomable SVG. Each row is one generation.

## Lifetimes by calendar year

[![Family lifetimes: vertical boxes on a calendar-year axis](studies/lifetimes/family-lifetimes.png)](studies/lifetimes/family-lifetimes.svg)

Scroll downward to go back in time. A dashed box is only the portion supported by available records. See the [timeline notes and sources](studies/lifetimes/README.md).

## Start here

- [Maternal tree · Misso–Paolini and Fackler–Allis](trees/maternal-misso-paolini/README.md) · [chart PNG](plots/maternal-misso-paolini.png) · [chart SVG](plots/maternal-misso-paolini.svg)
- [Paternal tree · Doyle](trees/paternal-doyle/README.md) · [chart PNG](plots/paternal-doyle.png) · [chart SVG](plots/paternal-doyle.svg)

[Country birthplace study](studies/country-density/README.md) · [NetworkX kinship graph](studies/kinship-network/README.md) · [Press and land records](studies/press-and-land/README.md)

[Source register](sources/README.md) · [Portraits](sources/photos.md) · [Historical addresses](sources/historical-addresses.csv) · [Evidence and open leads](leads/README.md) · [Structured family records](family.json) · [Machine-readable life timelines](timelines.json)

## Directory structure

From the repository root, run `tree -d --noreport trees`:

```text
trees
├── maternal-misso-paolini
│   ├── c1798-thomas-wells-allis-and-elizabeth
│   │   └── c1825-james-c-allis-and-sarah-e-wheeler
│   │       ├── clark-allis
│   │       ├── ej-allis
│   │       ├── oliver-j-allis-and-hettie-e-coy
│   │       │   ├── c1886-clement-allis-and-c1890-ida-mead
│   │       │   │   ├── albert-allis
│   │       │   │   ├── arlene-allis
│   │       │   │   ├── c1914-john-edward-fackler-and-1919-pearl-allis
│   │       │   │   │   ├── bonnie-fackler-stremich
│   │       │   │   │   ├── james-l-fackler
│   │       │   │   │   ├── marguerite-fackler-churchill
│   │       │   │   │   ├── mariea-fackler-draper
│   │       │   │   │   └── phyllis-fackler-misso
│   │       │   │   ├── edna-allis
│   │       │   │   ├── erma-allis
│   │       │   │   ├── gordon-allis
│   │       │   │   ├── irvin-allis
│   │       │   │   ├── morris-allis
│   │       │   │   └── viola-allis
│   │       │   ├── herbert-allis
│   │       │   └── may-allis
│   │       ├── ruth-allis
│   │       └── seth-allis
│   └── c1887-john-misso-and-c1900-antina-paolini
│       ├── anna-bernice-misso-piazza
│       ├── celeste-misso-rossi
│       ├── irene-misso
│       ├── john-misso-jr
│       ├── mildred-misso-princiavelli
│       ├── nelson-c-misso
│       ├── norman-misso
│       ├── otto-misso
│       └── roger-l-misso
│           └── patricia-ann-doyle
└── paternal-doyle
    └── c1886-john-m-doyle-and-c1894-frances-e-doyle
        ├── 1926-earl-james-doyle
        │   └── james-earl-doyle
        ├── edward-doyle
        ├── irene-doyle
        ├── jay-doyle
        ├── stanley-doyle
        ├── thomas-doyle
        └── william-doyle
```

## Regenerate

```sh
python -m pip install -r requirements.txt
python tools/render.py
python tools/render_studies.py
python tools/render_lifetimes.py
python tools/index_readmes.py
python tools/timelines.py
python tools/validate.py
```

To add a person, create the child folder and README, add a stable ID and cited relationship to family.json, append sourced events to timelines.json, and add only supported birthplace evidence to the study CSV, and regenerate and validate. Keep unverified parent hypotheses in leads and optionally add dashed edges in studies/network-overrides.json.

Historical addresses are tied to their contemporary records; no present-day address or detailed profile for a living person is stored in the tree. Newspaper and memorial images are linked when redistribution rights are unclear. Census scans are the original pages, not redrawn proxies.
