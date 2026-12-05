# Kinship network

How do current relatives and earlier generations connect?

Both plots run top-down, from current family toward earlier generations, using the original evidence colors and person cards. The ancestry view includes name-only current anchors. Canvas width grows to preserve full-size names; SVG is scalable and PNG is exported at 240 dpi.

## Historical ancestry

[![Historical ancestry](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/kinship-network/kinship-ancestors.png)](kinship-ancestors.svg)

55 people in the recorded ancestral closure. Provisional links remain qualified. [SVG](kinship-ancestors.svg) | [PNG](kinship-ancestors.png) | [GraphML](kinship-ancestors.graphml) | [Coverage](kinship-ancestors-coverage.json)

## All current and historical relatives

[![Complete family network](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/kinship-network/kinship-network.png)](kinship-network.svg)

The GraphML contains 265 individual people, 23 household connectors and 349 source-bound edges. Every active identity appears in this plot, including unlinked research identities. A household connector is not a person or a separate parent assertion.

[SVG](kinship-network.svg) | [PNG](kinship-network.png) | [Complete GraphML](kinship-network.graphml) | [DOT](kinship-network.dot) | [Coverage and line accounting](coverage.json)

Repeated claims share drawing lines. Sibling or grandparent claims already represented by an explicit ancestral path remain in the [complete statement register](statements.md). Groups marked Parents not assigned are layout connectors, never invented ancestors. The GraphML retains every original claim, including multiplicity, direction, source, status and wording.

Missing parents, late-remarriage scope and uncertain identities remain explicit. [Research scope](../../pkg/kinship-data/src/kinship_data/research/scope.md) | [One household plot](../households/README.md) | [One relationship plot](../current-relatives/README.md) | [One lifetime plot](../lifetimes/README.md)
