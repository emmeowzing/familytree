"""
Ship reviewed archive resources independently of research and rendering code.

Consumers access the resource tree with importlib.resources.files("kinship_data").
Installed resources are a reading snapshot; maintain source records in a checkout.
"""

from __future__ import annotations

__all__: list[str] = []
