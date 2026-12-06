"""
Preserve prose and Markdown semantics while maintaining shallow navigation.
"""

from __future__ import annotations

import pytest
from kinship.presentation.documents.contents import with_contents


def test_contents_preserve_introduction_and_ignore_code() -> None:
    """
    Keep the data-first introduction visible and ignore example headings.

    Returns:
        None: Contents appear after the introduction with only actual shallow headings.
    """
    document = "# Archive\n\nMy family tree.\n\n## Records\n\n```md\n## Example\n```\n\n### Places\n\n#### Detail\n\nTail.\n"
    result = with_contents(document)
    assert result.startswith("# Archive\n\nMy family tree.\n\n<!-- toc:start -->")
    block = result.split("<!-- toc:end -->")[0]
    assert "[Records](#records)" in block
    assert "  - [Places](#places)" in block
    assert "[Example]" not in block
    assert "[Detail]" not in block
    assert result.endswith("#### Detail\n\nTail.\n")
    assert with_contents(result) == result


def test_contents_allocate_duplicate_slugs_and_preserve_revised_headings() -> None:
    """
    Keep repeated headings unique and remove stale links on regeneration.

    Returns:
        None: Existing markers refresh without accumulating blocks or losing content.
    """
    result = with_contents("# Archive\n\nIntro.\n\n## Before\n\n## Before\n")
    assert "[Before](#before-1)" in result
    updated = with_contents(result.replace("## Before", "## After"))
    assert "#before" not in updated
    assert "[After](#after-1)" in updated
    assert updated.count("<!-- toc:start -->") == 1


@pytest.mark.parametrize(
    "document",
    [
        "# Title\n\n<!-- toc:start -->\n",
        "<!-- toc:end -->\n",
        "<!-- toc:start -->\n<!-- toc:end -->\n<!-- toc:start -->\n<!-- toc:end -->\n",
    ],
)
def test_contents_reject_invalid_marker_ownership(document: str) -> None:
    """
    Reject ambiguous marker ownership instead of deleting uncertain document ranges.

    Args:
        document (str): Incomplete or duplicated navigation markers.

    Returns:
        None: The invalid input receives a diagnostic without mutation.
    """
    with pytest.raises(ValueError, match="markers"):
        with_contents(document)
