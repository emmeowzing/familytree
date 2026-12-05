"""
Structure attrs records strictly without coercing permissions, names or numbers.
"""

from __future__ import annotations

from typing import TypeVar, get_args, get_origin

from cattrs import Converter

__all__ = ["CONVERTER"]

CONVERTER = Converter(forbid_extra_keys=True, unstruct_collection_overrides={tuple: list})
T = TypeVar("T")


def scalar[T](value: object, target: type[T]) -> T:
    """
    Require the exact JSON scalar type before returning a typed value.

    Args:
        value (object): Untrusted decoded value.
        target (type[T]): Expected primitive class.

    Returns:
        T: Original value, without conversion or caller-owned mutation.

    Raises:
        ValueError: The actual type differs, including booleans used as integers.
    """
    if type(value) is not target or not isinstance(value, target):
        raise ValueError(f"Expected {target.__name__}")
    return value


def strict_list(value: object, target: object) -> list[object]:
    """
    Require arrays rather than allowing strings or mappings to act as sequences.

    Args:
        value (object): Untrusted decoded sequence.
        target (object): Parameterized list type supplied by cattrs.

    Returns:
        list[object]: Newly owned, typed elements.

    Raises:
        ValueError: The candidate is not a JSON array.
    """
    if not isinstance(value, list):
        raise ValueError("Expected a JSON array")
    item_type = get_args(target)[0]
    return [CONVERTER.structure(item, item_type) for item in value]


def is_list_type(target: object) -> bool:
    """
    Select parameterized lists without depending on cattrs' internal type union.

    Args:
        target (object): Runtime type declaration.

    Returns:
        bool: Whether this declaration has the built-in list origin.
    """
    return get_origin(target) is list


for primitive in (str, bool, int, float):
    CONVERTER.register_structure_hook(primitive, scalar)
CONVERTER.register_structure_hook_func(is_list_type, strict_list)
