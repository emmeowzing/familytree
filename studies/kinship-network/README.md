# Kinship network

[PNG overview](kinship-network.png) · [SVG zoomable graph](kinship-network.svg) · [GraphML for further analysis](kinship-network.graphml) · [Structured tree data](../../family.json)

This NetworkX view contains individual people, with a single box per person. Household junctions in the GraphML are routing points only and are not drawn as standalone nodes. It is complementary to the folder trees, which put a household together as one directory where useful. Solid edges are sourced relationships, dashed edges are owner-reported or research hypotheses, and gray nodes are not promoted to the documented tree. The two family branches meet at **Emma Doyle**, the tree’s subject, through two family-reported parent–child links. The subject’s dates are not stored. This node joins the graph without implying that the two parents share any earlier ancestor; the branch directories are still separate. Family-approved names are shown; unverified identities remain placeholders. See [the open-lead log](../../leads/README.md) for supporting records and explanations.

[Albion Fackler working graph](../fackler-leads/README.md) keeps the unlinked research cluster separate from the confirmed tree.


## Reading the layout

The subject sits at the top. The maternal branch is on the left and the paternal branch on the right; both expand downward. Each row is a generation: moving down one row moves back one generation. Siblings sit side by side, and spouses share their generation rather than taking another row. Partners sit side by side and are joined by a horizontal violet line; sibling groups sit outside the couple. The newest generations are centered above the branches they connect to, not centered on the canvas. Parentage lines run through the space between generations and converge on a shared connector where siblings share a parent household. Rerender with `python tools/render_studies.py` after installing the Python requirements. The layout verifies that adjacent partner boxes share a row and that boxes do not overlap.

## Multiple marriages and two descendant levels

Keep one stable node per person, and a separate, source-backed relationship or household junction for each documented union. Where records establish two parents, link each child to the correct union; an unassigned child remains unassigned. Expand each union down to its documented children and then grandchildren (two descendant levels). Use dated events to distinguish spouses, later marriages, and other partnerships. An ended union remains historical evidence and does not change parentage. Do not infer a marriage or assign a child just because people lived in the same household.

The present graph does not substantiate more than one marriage for Earl James Doyle. Unverified spouses are not plotted.

### Examples already supported by the archive

| Union | Level 1: children | Level 2: grandchildren |
| --- | --- | --- |
| Thomas Wells Allis and Elizabeth Clements | James C. Allis | Oliver J. Allis, through James |
| Clement Coy Allis and Ida Pearl Mead | Pearl Allis and siblings | The Fackler children shown on the graph, through Pearl |
| John M. Doyle and Frances E. Doyle | Earl James Doyle and siblings | James Earl Doyle, whose relationship to Earl is family-reported |
| John Edward Fackler and Pearl Allis | The Fackler children shown on the graph | Patricia Ann Doyle, through Phyllis Fackler Misso |

These rows illustrate linked descendants, not a count of everyone in each family. Other linked relatives remain visible in the graph or branch folders.
