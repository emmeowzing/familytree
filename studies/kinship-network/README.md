# Kinship network

[PNG overview](kinship-network.png) · [SVG zoomable graph](kinship-network.svg) · [GraphML for further analysis](kinship-network.graphml) · [Structured tree data](../../pkg/kinship-data/src/kinship_data/family.json)

[Complete aligned graph](kinship-complete.svg) retains the full generation layout,
adjacent partner boxes and automatic label-collision checks. Use the overview and
household pages for reading at ordinary screen size, or zoom the complete graph
to follow relationships across the entire tree.

The GraphML contains 120 individual people and 23 household junctions. The overview shows seven people across three generations; [17 household pages](../households/README.md) retain all 93 branch entries and explicit parental links. The [lifetime pages](../lifetimes/README.md) also retain the separate unlinked research identities. The Fackler research cluster keeps candidate identities distinct from the linked ancestry.

Solid edges are sourced relationships and dashed edges are family-reported or provisional. The two branches meet at **Emma Doyle** through two family-reported parent-child links. The subject's dates are not stored. Family-approved names are shown; unverified identities remain placeholders. See [the research skill](../../SKILL.md) for supporting records and explanations.

[Albion Fackler working graph](../fackler-leads/README.md) keeps the unlinked research cluster separate from the confirmed tree.


## Reading the layout

The subject sits at the top, with maternal relatives on the left and paternal relatives on the right. Each row moves back one generation. Violet lines identify spouse links. The household pages put parents on the left and children in readable vertical lists. A child's spouse is not assigned the child's parents: the Allis lineage links to James, Oliver, Clement and Pearl individually.

Rerender with `poetry run kinship-study network` and `poetry run kinship-study households`. Matplotlib renders both views without Graphviz. Generation consistency and complete household coverage are checked before output; visual review checks the resulting labels and spacing.

## Multiple marriages and two descendant levels

Keep one stable node per person, and a separate, source-backed relationship or household junction for each documented union. Where records establish two parents, link each child to the correct union; an unassigned child remains unassigned. Expand each union down to its documented children and then grandchildren (two descendant levels). Use dated events to distinguish spouses, later marriages, and other partnerships. An ended union remains historical evidence and does not change parentage. Do not infer a marriage or assign a child just because people lived in the same household.

Janet's obituary identifies Earl as her first husband and James Wooldridge as her second. The overview shows the Earl-Janet connection that leads to James Earl Doyle. James Wooldridge remains a follow-up identity in Janet's profile; no unsupported parentage is assigned to him.

### Examples already supported by the archive

| Union | Level 1: children | Level 2: grandchildren |
| --- | --- | --- |
| Thomas Wells Allis and Elizabeth Clements | James C. Allis | Oliver J. Allis, through James |
| Clement Coy Allis and Ida Pearl Mead | Pearl Allis and siblings | The Fackler children shown on the graph, through Pearl |
| John M. Doyle and Frances E. Doyle | Earl James Doyle and siblings | James Earl Doyle, whose relationship to Earl is family-reported |
| John Edward Fackler and Pearl Allis | The Fackler children shown on the graph | Patricia Ann Doyle, through Phyllis Fackler Misso |

These rows illustrate linked descendants, not a count of everyone in each family. Other linked relatives remain visible in the graph or branch folders.
