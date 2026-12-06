"""
Own development automation's environment snapshot without logging its values.
"""

from __future__ import annotations

import os

env: dict[str, str] = dict(os.environ)

__all__ = ["env"]
