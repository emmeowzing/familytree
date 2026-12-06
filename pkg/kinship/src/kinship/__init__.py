"""
Maintain the Kinship research archive through explicit, reviewable operations.
"""

from __future__ import annotations

import os

__all__ = ["env"]

# Capture the documented browser override once. An absent override and an empty
# override remain distinct; consumers decide whether an empty value is valid.
env: dict[str, str] = {name: os.environ[name] for name in ("PUPPETEER_EXECUTABLE_PATH",) if name in os.environ}
