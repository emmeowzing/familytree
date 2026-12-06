# Packages

| Package | Responsibility |
| --- | --- |
| [kinship](kinship/pyproject.toml) | Typed archive records, storage, graph operations, research, analysis, presentation and command dispatch. |
| [kinship-data](kinship-data/pyproject.toml) | Bundled evidence, profiles, source records, questionnaires and historical navigation. |
| [kinship-questions](kinship-questions/pyproject.toml) | Resumable evidence-backed questions, immutable history and full-inventory completion checks. |

The [recursive module hierarchy](../docs/architecture.md) documents subpackage
ownership and development commands. Generated study output lives outside the
distributions under [studies](../studies/README.md).
