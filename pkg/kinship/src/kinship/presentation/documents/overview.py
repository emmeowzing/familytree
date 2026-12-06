"""
Compose the data-first archive overview with compact provenance footnotes.
"""

from __future__ import annotations

from collections.abc import Mapping

from attrs import frozen

from kinship.presentation.documents.contents import with_contents


@frozen
class Overview:
    """
    Carry reviewed counts and source links into the README without filesystem access.

    Attributes:
        people (int): Independent identities in the complete graph.
        ancestors (int): People in the ancestral closure, including current anchors.
        civilian (int): People with supported civilian-work observations.
        military (int): People with affirmative service evidence.
        relationships (int): Relationship or unlinked-person rows.
        observations (int): Retained life observations, including undated records.
        places (int): Reviewed mapped localities and broader geographic areas.
        sources (Mapping[str, str]): Registered source IDs and their public URLs.
    """

    people: int
    ancestors: int
    civilian: int
    military: int
    relationships: int
    observations: int
    places: int
    sources: Mapping[str, str]


def render_overview(evidence: Overview) -> str:
    """
    Render family findings first and put source and maintenance detail at the end.

    Args:
        evidence (Overview): Current reviewed coverage counts and citation URLs.

    Returns:
        str: Complete Markdown with GitHub superscript footnotes and a final newline.
    """
    asset = "https://raw.githubusercontent.com/emmeowzing/kinship/master/studies/"
    archive = "pkg/kinship-data/src/kinship_data/"

    def sources(*identifiers: str) -> str:
        return ", ".join(f"[{identifier}]({evidence.sources[identifier]})" for identifier in identifiers)

    lines = [
        "# Kinship",
        "",
        "My family tree.",
        "",
        "[Open the interactive family explorer](https://tree.aperiodicity.com/) to search people, pan and zoom through "
        "the tree, and follow timelines, documents and source evidence. [Website development and deployment](docs/website.md).",
        "",
        "## Family tree",
        "",
        f"[![Historical ancestry]({asset}kinship-network/kinship-ancestors.png)](studies/kinship-network/kinship-ancestors.svg)",
        "",
        f"The archive follows **{evidence.people} people**. This ancestry view shows {evidence.ancestors} people, "
        "including name-only current anchors. The family views retain each household and its children, with matching references "
        "for people who appear in later partnerships. Dashed links preserve uncertainty.[^tree]",
        "",
        "[Explore everyone](studies/family-tree/README.md) | [Browse the ancestor directory](studies/family-tree/directory.md) | "
        "[Open the complete network](studies/kinship-network/kinship-network.svg) | "
        "[Full tree with unconfirmed leads highlighted](studies/kinship-network/kinship-unconfirmed.svg)",
        "",
        f"The [merged life history](studies/event-history/README.md) brings together **{evidence.observations} source observations**. "
        "A separate [lifetime chart](studies/lifetimes/README.md) keeps people with missing or conflicting dates visible.[^history]",
        "",
        "## Life and work",
        "",
        f"[![Recorded occupations]({asset}work-and-service/occupations.png)](studies/work-and-service/README.md)",
        "",
        f"Retained records describe civilian work for **{evidence.civilian} people** and affirmative military service for "
        f"**{evidence.military} people**. The chart allows several careers in one life, counting each person once per category.[^work]",
        "",
        "| Relative | Work and contributions |",
        "| --- | --- |",
        "| Roger L. Misso | Kodak employee, parish usher and former Knights of Columbus Grand Knight.[^roger] |",
        "| Janet Doyle Wooldridge and Bonnie Fackler Stremich | Janet was a nurse's aide at Orleans County Nursing Home; Bonnie worked as a certified nursing assistant for 46 years.[^care] |",
        "| James L. Fackler | Orleans County dispatcher and farmer.[^dispatch] |",
        "| John Philip Fackler Sr., John Philip Fackler Jr. and Leonard Fackler | Cigar-making and agricultural work. The J. & L. Fackler listing remains an ownership question.[^fackler] |",
        "| Clark Allis and Thomas Wells Allis | Clark's fruit-growing and association work; Thomas's farming memoir and reported service as a justice of the peace.[^allis] |",
        "| John Francis Panek | Thirty years at Kodak and development of Panek Farms.[^panek] |",
        "| Abijah Lewis, Arthur and Ivan Barry, John M. Doyle and David G. Pratt | Carpentry in census and obituary evidence.[^work] |",
        "",
        "### Military service",
        "",
        "| Relative | What the records establish |",
        "| --- | --- |",
        "| Roger L. Misso | Marine Corps, 1959-1963.[^roger] |",
        "| George N., Daniel Ganson and Wesley Alpheus Aber | Civil War service in official publications. Their proposed connection to Jeanette Aber remains unproved.[^aber] |",
        "| Wesley Fillmore Barry | Company A, 8th New York Artillery, then Company K, 10th Infantry. The final register places his June 30, 1865 muster-out at Munson's Hill, Virginia; the separate July 3 discharge report remains unresolved.[^barry] |",
        "| Walter M. Lewis | Private, 1st New York Artillery, Battery K then H, September 1864 to May 1865.[^lewis] |",
        "| Earl James Doyle | Army PFC in World War II. Guarding German POWs near New York City remains family-reported.[^doyle] |",
        "| John Francis Panek | Two years in the Army, according to his obituary.[^panek] |",
        "| Otto Misso and Joseph Piazza Sr. | Otto's obituary reports World War II service; Joseph's spouse's obituary identifies him as a veteran. Their units remain unknown.[^other-service] |",
        "",
        "The [service study](studies/work-and-service/README.md) retains every military observation, including unconfirmed candidates. "
        "The assignment review distinguishes an individual's documented presence from the movements of a whole unit.[^assignments]",
        "",
        "## Places and journeys",
        "",
        f"[![Historical places and movements]({asset}world-map/world-map.png)](studies/world-map/README.md)",
        "",
        f"The world map brings together **{evidence.places} reviewed places**. Birthplaces, residences, property and document origins "
        "remain distinct. A line represents a sourced movement, not a journey inferred between two dates.[^places]",
        "",
        "[Travel and migration](studies/travel/README.md) preserves passenger candidates and census-reported arrival years. "
        "The arrival search covers U.S. and Canadian ports, land borders and possible returns, with its actual search limits recorded.[^travel]",
        "",
        f"[![Travel and migration evidence]({asset}travel/travel.png)](studies/travel/README.md)",
        "",
        "## Current relatives",
        "",
        "The descendant register includes Emma's sisters Lindsey, Serena and Jillian Doyle, confirmed cousins, both parents' named siblings, "
        "and wider families identified in the cited notices. Some first-name-only relatives remain unresolved identities.[^relatives]",
        "",
        f"[The complete relationship chart](studies/current-relatives/README.md) keeps {evidence.relationships} relationship or unlinked-person "
        "rows. [The household hierarchy](studies/households/README.md) follows children into their later households while preserving each "
        "parent's stated role. Later spouses remain in the archive; their separate families need an independent blood connection before expansion.[^scope]",
        "",
        "## Research in progress",
        "",
        "| Branch or record | Next evidence needed |",
        "| --- | --- |",
        "| Italian origins | Original records connecting John Misso and Antina Paolini to their towns and parents. Passenger and civil-record namesakes remain separate. |",
        "| German and Canadian links | A locality and family bridge for the Fackler and Dayworker candidates. |",
        "| English ancestry | Parish and civil records for the Blissett, Collier and Talbot leads, including the Wroughton coverage gap. |",
        "| Business, land and service | Historical ownership filings, deed images and individual service files behind the retained indexes and summaries. |",
        "",
        "The country-by-country review and question journal retain those gaps. Official record routes include all 50 U.S. state business "
        "registries, Canada and the referenced European countries; a cataloged repository is still a route to research, not a completed search.[^open]",
        "",
        "[Every person's research status](pkg/kinship-data/src/kinship_data/research/README.md) | "
        "[All studies](studies/README.md) | [Source register](pkg/kinship-data/src/kinship_data/sources/README.md)",
        "",
        "## Contribute",
        "",
        "Use Python 3.13 and Poetry. On macOS, `brew bundle` supplies native prerequisites. From this checkout:",
        "",
        "```sh",
        "poetry sync",
        "npm ci --prefix .config/diagrams",
        "npm ci --prefix web --ignore-scripts",
        "poetry run pre-commit install",
        "poetry run kinship --root . inventory",
        "poetry run kinship-study all",
        "poetry run pytest",
        "```",
        "",
        "The [research guide](docs/research.md) covers reviewed data changes; [study settings](docs/studies.md) explain generation lenience. "
        "The [development guide](docs/development.md) covers the shared local/CI checks; "
        "[release setup](docs/releases.md) explains signed tags, artifact verification and repository-scoped keys. "
        "Python architecture, schema contracts and validation evidence live in the documentation.[^methods]",
        "",
        "## Sources and methods",
        "",
        "Source notes below link the retained evidence and its limitations. An occupation does not establish ownership, a draft card does not "
        "establish service, and mention in a relative's obituary is not a person's own obituary. Current contact details and sensitive living-person "
        "history remain outside this archive.",
        "",
        "[^tree]: [Relationship statements](studies/kinship-network/statements.md), [coverage](studies/kinship-network/coverage.json) and [layout method](docs/studies.md#family-views).",
        "[^history]: [Event-history provenance](studies/event-history/receipt.json) and [lifetime coverage](studies/lifetimes/coverage.json).",
        f"[^work]: [Every work and service observation](studies/work-and-service/README.md), [source register]({archive}research/work.json) and [research review]({archive}research/work-and-service.md).",
        f"[^roger]: Roger's obituary, {sources('S03')}.",
        f"[^care]: Janet's and Bonnie's obituaries, {sources('S38', 'S09')}.",
        f"[^dispatch]: James's obituary, {sources('S10')}.",
        f"[^fackler]: Census and business evidence, {sources('S47', 'S49', 'S34', 'S54')}; [identity and ownership assessment]({archive}research/fackler-evidence.md).",
        f"[^allis]: Thomas's memoir and Clark's reported work, {sources('S27', 'S43', 'S44')}.",
        f"[^panek]: John's obituary, {sources('S88')}.",
        f"[^aber]: Official military publications, {sources('S80', 'S81')}.",
        f"[^barry]: Official service entries, {sources('S89', 'S91', 'S115')}; [retained roster page]({archive}sources/ny-tenth-infantry-barry.png).",
        f"[^lewis]: Individual service evidence, {sources('S90', 'S92')}.",
        f"[^doyle]: VA-derived burial listing and separately recorded family recollection, {sources('S07', 'S93')}.",
        f"[^other-service]: Otto's obituary and Anna Piazza's obituary, {sources('S45', 'S04')}.",
        f"[^assignments]: [Individual assignments and unit context]({archive}research/service-assignments.md), with unresolved dates and postings.",
        f"[^places]: [Geographic observations]({archive}research/geography/locations.json) and [coordinate provenance]({archive}research/geography/coordinate-rows.json).",
        f"[^travel]: [Crossing evidence]({archive}research/travel.json) and [port coverage]({archive}research/immigration.md).",
        f"[^relatives]: [Descendant register and supporting notices]({archive}research/current-relatives.md).",
        f"[^scope]: [Scope decisions]({archive}research/scope.md).",
        f"[^open]: [International findings]({archive}research/international-records.md), [official repository catalog]({archive}research/repositories.md) and [questionnaire](docs/questions.md).",
        "[^methods]: [Architecture](docs/architecture.md), [data contracts](docs/contracts.md), [reviewed checks](docs/review.md) and [agent entrypoint](SKILL.md).",
        "",
    ]
    return with_contents("\n".join(lines))
