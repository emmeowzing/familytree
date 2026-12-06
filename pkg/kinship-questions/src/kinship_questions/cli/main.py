"""
Dispatch one questionnaire command and preserve meaningful process exit status.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


from kinship_questions.cli.options import Options
from kinship_questions.cli.parser import build_parser

LOGGER = logging.getLogger("kinship_questions")

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse once and dispatch one leaf, preserving incomplete and interrupted exit codes.

    Args:
        argv (Sequence[str] | None): Explicit arguments or process arguments when absent.

    Returns:
        int: Zero for success, one for incomplete, two for invalid state or 130 for interruption.
    """
    options = build_parser().parse_args(argv, namespace=Options())
    logging.basicConfig(level=logging.DEBUG if options.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Starting questionnaire command")
    try:
        result = options.handler(options)
    except KeyboardInterrupt:
        LOGGER.warning("Interrupted; committed progress is retained")
        return 130
    except (OSError, ValueError) as error:
        LOGGER.error("Questionnaire stopped: %s", error)
        return 2
    LOGGER.info("Questionnaire command finished with exit code %d", result)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
