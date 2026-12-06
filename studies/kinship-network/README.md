# Kinship network

How do current relatives and earlier generations connect?

Start with the present and follow the family downward into earlier generations. Spouses share one labeled junction and a stem below it. Short branch names identify each partner's ancestry. Dashed paths keep uncertain relationships visible, and extra rows give branches room without adding people or ancestors.[^layout]

## Historical ancestry

[![Historical ancestry](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/kinship-network/kinship-ancestors.png)](kinship-ancestors.svg)

55 people across 9 nominal generation levels, including name-only current anchors. The current layout uses 17 display rows.[^ancestors]

[Open the full ancestry view](kinship-ancestors.svg) | [Browse its people](../family-tree/directory.md)

## All current and historical relatives

[![Complete family network](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/kinship-network/kinship-network.png)](kinship-network.svg)

The complete view keeps all 269 people and 354 source statements, including current relatives and disconnected research leads. Its 10 nominal generation levels occupy 20 display rows.[^complete]

[Open the full network](kinship-network.svg) | [Explore the linked family tree](../family-tree/README.md)

Repeated claims can share a line. Groups marked Parents not assigned identify a gap; they do not create missing ancestors. The statement register preserves every claim's wording, status and sources.[^statements]

[Households](../households/README.md) | [Relationships](../current-relatives/README.md) | [Lifetimes](../lifetimes/README.md)

## Sources and settings

The saved layout uses generation lenience **1**. The [generation guide](../../docs/studies.md#family-views) explains the setting, source-preserving constraints and commands. All person cards use the same font size.

[^layout]: [Layout method and settings](../../docs/studies.md#family-views) and [research scope](../../pkg/kinship-data/src/kinship_data/research/scope.md).
[^ancestors]: [Ancestry coverage](kinship-ancestors-coverage.json) and [source graph](kinship-ancestors.graphml).
[^complete]: [Coverage and line accounting](coverage.json), [source graph](kinship-network.graphml) and [layout source](kinship-network.dot). The source graph also retains 23 household connectors, which are not people.
[^statements]: [Complete relationship statement register](statements.md).
