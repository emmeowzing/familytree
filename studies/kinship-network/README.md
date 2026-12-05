# Kinship network

[PNG overview](kinship-network.png) · [SVG zoomable graph](kinship-network.svg) · [GraphML for further analysis](kinship-network.graphml) · [Structured tree data](../../family.json)

This NetworkX view contains individual people, with identified couples expanded into separate nodes and a small household junction. It is complementary to the folder trees, which put a household together as one directory where useful. Solid edges are sourced relationships, dashed edges are owner-reported or research hypotheses, and gray nodes are not promoted to the documented tree. The two family branches meet at **You · shared descendant**, the tree’s subject, through two family-reported parent–child links. The subject’s name and dates are not stored. This node joins the graph without implying that the two parents share any earlier ancestor; the branch directories are still separate. Living people are relationship placeholders. See [the open-lead log](../../leads/README.md) for supporting records and explanations.

[Albion Fackler working graph](../fackler-leads/README.md) keeps the unlinked research cluster separate from the confirmed tree.


## Reading the layout

The subject sits at the top. The maternal branch is on the left and the paternal branch on the right; both expand downward. Each row is a generation: moving down one row moves back one generation. Siblings sit side by side, and spouses and household connectors share their generation rather than taking another row. A spouse link that closes a cycle remains visible in violet. Rerender with `python tools/render_studies.py` after installing the Python requirements and Graphviz (`dot`). The renderer checks every pair of node and label boxes for overlap.

## Multiple marriages and two descendant levels

Keep one stable node per person, and a separate, source-backed relationship or household junction for each documented union. Where records establish two parents, link each child to the correct union; an unassigned child remains unassigned. Expand each union down to its documented children and then grandchildren (two descendant levels). Use dated events to distinguish spouses, later marriages, and other partnerships. An ended union remains historical evidence and does not change parentage. Do not infer a marriage or assign a child just because people lived in the same household.

The present graph does not substantiate more than one marriage for Earl James Doyle. Unverified spouses are not plotted.

### Examples already supported by the archive

| Union | Level 1: children | Level 2: grandchildren |
| --- | --- | --- |
| Thomas Wells Allis and Elizabeth Clements | James C. Allis | Oliver J. Allis, through James |
| Clement Coy Allis and Ida Pearl Mead | Pearl Allis and siblings | The Fackler children shown on the graph, through Pearl |
| John M. Doyle and Frances E. Doyle | Earl James Doyle and siblings | A family-reported child of Earl, shown without identifying details |
| John Edward Fackler and Pearl Allis | The Fackler children shown on the graph | The maternal starting point, shown without identifying details |

These rows illustrate linked descendants, not a count of everyone in each family. Other linked relatives remain visible in the graph or branch folders.
