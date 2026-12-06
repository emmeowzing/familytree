# Kinship network

How do current relatives and earlier generations connect?

Follow dated households from earlier records above to later records below. Children branch beneath their recorded household or parent. Each partnership has its own junction, and matching person references identify repeated cards across households. Dotted lines connect occurrences of the same person; dashed relationship lines retain uncertainty.[^layout]

<!-- toc:start -->
- [Historical ancestry](#historical-ancestry)
- [All current and historical relatives](#all-current-and-historical-relatives)
- [Expanded research tree, including unconfirmed leads](#expanded-research-tree-including-unconfirmed-leads)
- [Sources and settings](#sources-and-settings)
<!-- toc:end -->

## Historical ancestry

[![Historical ancestry](https://raw.githubusercontent.com/emmeowzing/kinship/research/political-activity-and-affiliations/studies/kinship-network/kinship-ancestors.png)](kinship-ancestors.svg)

57 independent people, including name-only current anchors, occupy 40 display rows. Repeated cards are occurrences of those people, not additional ancestors.[^ancestors]

[Open the full ancestry view](kinship-ancestors.svg) | [Browse its people](../family-tree/directory.md)

## All current and historical relatives

[![Complete family network](https://raw.githubusercontent.com/emmeowzing/kinship/research/political-activity-and-affiliations/studies/kinship-network/kinship-network.png)](kinship-network.svg)

The complete view keeps all 283 independent people and 378 source statements, including current relatives and disconnected research leads, across 55 display rows.[^complete]

[Open the full network](kinship-network.svg) | [Explore the linked family tree](../family-tree/README.md)

Repeated claims can share a line. Groups marked Parents not assigned identify a gap; they do not create missing ancestors. The statement register preserves every claim's wording, status and sources.[^statements]

## Expanded research tree, including unconfirmed leads

[![Expanded research tree with unconfirmed leads](https://raw.githubusercontent.com/emmeowzing/kinship/research/political-activity-and-affiliations/studies/kinship-network/kinship-unconfirmed.png)](kinship-unconfirmed.svg)

The third view retains all 283 people and highlights 201 identities and 278 relationship or lineage statements for further review. Amber dashed cards and lines mark explicit uncertainty or limited citations. Other records remain visible for context; their presence does not certify independent corroboration.[^unconfirmed]

[Open the expanded research tree](kinship-unconfirmed.svg) | [Read each highlight's evidence and reason](unconfirmed.md)

[Households](../households/README.md) | [Relationships](../current-relatives/README.md) | [Lifetimes](../lifetimes/README.md)

## Sources and settings

The saved layout is **chronological**, with row lenience **1**. The [layout guide](../../docs/studies.md#family-views) explains calendar bands, repeated identities and the optional generation view. All person cards use the same font size.

A child birth used to place a household does not date its marriage. Cards marked undated have no inferred year; their position follows recorded relationships. Calendar bands are ordered, but row spacing is not a linear time scale.

[^layout]: [Layout method and settings](../../docs/studies.md#family-views) and [research scope](../../pkg/kinship-data/src/kinship_data/research/scope.md).
[^ancestors]: [Ancestry coverage](kinship-ancestors-coverage.json) and [source graph](kinship-ancestors.graphml).
[^complete]: [Coverage and line accounting](coverage.json), [source graph](kinship-network.graphml) and [layout source](kinship-network.dot). The source graph also retains 23 household connectors, which are not people.
[^statements]: [Complete relationship statement register](statements.md).
[^unconfirmed]: [Evidence register](unconfirmed.md), [coverage and input hashes](kinship-unconfirmed-coverage.json), and [source graph with original statuses](kinship-unconfirmed.graphml). Citation counts are not a measure of independent confirmation.
