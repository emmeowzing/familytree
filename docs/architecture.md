# Package architecture

Kinship keeps evidence, research operations and presentation under separate owners.
The three distributions retain their existing command names and archive formats.
Each Python package initializer stays small; importing a domain or graph module
does not load plotting libraries or run a command.

The static React and Plotly application lives under `web/`. Its separate build
projection in `scripts/website/` composes the validated archive models and generates
one JSON Schema for both Python export validation and browser TypeScript/runtime
validation. It preserves every independent person and source statement; the public
profile boundary omits life details for name-only subjects. See [the website
guide](website.md) for navigation, source links and Pages deployment.

## Source hierarchy

```text
pkg/
  kinship/
    src/kinship/
      domain/
        types.py             Evidence and relationship vocabularies
        people.py            Independent people, profiles and obituary citations
        events.py            Life events and qualified lifespan endpoints
        relationships.py     Directed source claims
        layout.py            Archive folders and household input records
      storage/
        paths.py             Bundled resources and explicit editable roots
        json.py              JSON boundaries and atomic replacement
        serialization.py     Shared cattrs conversion
        schema.py            Model-derived schemas and validated decoding
      graph/
        topology.py          Complete people, households and source edges
        hierarchy.py         Display generations and ancestor selection
        households.py        Parent-specific household panels
        relationships.py     Source-preserving relationship rows
        partnerships.py      Adjacent partner chains and junction geometry
        directory.py         Recursive ancestor navigation
        mermaid.py           Complete linked Mermaid export
      research/
        inventory.py         People, profiles, citations and research routes
        models.py            Bounded search receipts
        journal.py           Receipt validation, reading and locked append
        search.py            Library of Congress requests and bounded results
        scan.py              Local document text extraction and matching
        acquire.py           Reviewed public-source downloads
        report.py            Person-level research coverage
        lifetimes.py         Reviewed endpoint updates and gap audits
      analysis/
        history.py           Dated observations and calendar placement
        geography.py         Place, presence and document-origin evidence
        travel.py            Explicit migration observations
      presentation/
        documents/           README, timeline and family-directory generators
        network/             Projection, partner routing and card drawing
        plots/               One renderer per study responsibility
        labels.py            Shared label-fit and export checks
      validation/
        contracts.py         Complete archive acceptance and schema commands
        migration.py         Explicit legacy relationship conversion
        outputs.py           Links, ownership and generated-output integrity
        diagrams.py          Pinned local Mermaid verification
        schemas/             Generated, packaged contract files
      cli/
        commands/            Inventory, search, document and event handlers
        research.py          kinship command composition
        studies.py           Lazy kinship-study dispatch
      exceptions.py          Dependency-light package errors
  kinship-questions/
    src/kinship_questions/
      domain/                Question, evidence, response and progress records
      storage/               Locked journal writes and immutable catalog snapshots
      workflow/              Context, state, validation, mutations and retained imports
      cli/
        commands/            Progress, evidence, catalog and interactive handlers
        options.py           Shared arguments and output boundaries
        views.py             Fingerprinted question packets
        parser.py            Command composition
        main.py              Thin process entry point
      schemas/               Generated questionnaire contracts
      catalog.json           Sole active question-definition catalog
      exceptions.py          Questionnaire errors
  kinship-data/
    src/kinship_data/
      family.json            Retained ancestral directory records
      timelines.json         Reviewed per-person observations
      research/              Profiles, receipts, questions and geographic evidence
      sources/               Registered citations and retained original pages
      studies/               Structured inputs to study generators
      trees/                 Historical profile navigation
```

## Boundaries

Domain records depend on standard Python and attrs. Storage owns decoding and
paths. Graph operations use typed source records and preserve person identity,
relationship direction, source multiplicity and uncertainty. Research operations
own external access and reviewed mutations. Analysis derives study inputs;
presentation owns generated files. CLI modules select an operation and report its
outcome through the established INFO or DEBUG logging options.

Questionnaire workflows depend on the core archive package; the core package does
not import the questionnaire. The data distribution contains resources only.
Its record-relative paths and append-only answer history stay stable through
source reorganizations. Generated plots and navigation belong under `studies/`,
while renderer verification files stay in the ignored `.cache/` directory.

The package root owns the in-memory environment mapping. The local Mermaid check
honors the existing `PUPPETEER_EXECUTABLE_PATH` variable, then detects installed
Chrome or Chromium, then uses the renderer's normal browser resolution. An empty
explicit override is an error. It launches a temporary browser profile and does
not reuse signed-in browser state.

## Development

Use Python 3.13, Poetry, Graphviz and the Node version in `.tool-versions`:

```sh
poetry sync
npm ci --prefix .config/diagrams
poetry run kinship --root . contracts check
poetry run kinship-study family
poetry run kinship-study diagrams
poetry run pytest -q
poetry run pre-commit run --all-files
```

The local diagram check needs permission to launch Chrome or Chromium. Install a
browser before running it, or select an existing executable with
`PUPPETEER_EXECUTABLE_PATH`. The source layout is described here; the archive's
meaning and validation rules are in [the contract guide](contracts.md).
