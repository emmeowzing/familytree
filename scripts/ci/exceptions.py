"""
Describe actionable failures at automation boundaries.
"""


class AutomationError(ValueError):
    """
    Report invalid source, artifact, or host state before an unsafe mutation.
    """
