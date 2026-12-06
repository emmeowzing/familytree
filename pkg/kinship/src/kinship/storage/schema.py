"""
Generate JSON Schema from the supported attrs annotations and validate boundaries.

The generator deliberately supports only the annotations used by these records.
An unsupported annotation raises a diagnostic instead of weakening a schema.
External references are never fetched; all generated definitions are local.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from types import UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints

from attrs import NOTHING, fields, frozen, has
from cattrs.errors import BaseValidationError
from jsonschema import Draft202012Validator

from kinship.exceptions import ContractError
from kinship.storage.serialization import CONVERTER

__all__ = ["Codec", "schema_for", "validate_value"]

Schema = dict[str, object]
DIALECT = "https://json-schema.org/draft/2020-12/schema"


def _definition(annotation: object, definitions: dict[str, Schema]) -> Schema:
    """
    Translate one supported annotation while collecting referenced attrs classes.

    Args:
        annotation (object): Resolved runtime type annotation.
        definitions (dict[str, Schema]): Owned definition accumulator for this generation.

    Returns:
        Schema: JSON Schema fragment for the exact annotated domain.

    Raises:
        ContractError: A type, dictionary key, or tuple form is unsupported.
    """
    primitive_names = {str: "string", int: "integer", float: "number", bool: "boolean", type(None): "null"}
    if annotation in primitive_names:
        return {"type": primitive_names[annotation]}
    origin = get_origin(annotation)
    arguments = get_args(annotation)
    if origin is Literal:
        return {"enum": list(arguments)}
    if origin in (Union, UnionType):
        return {"anyOf": [_definition(member, definitions) for member in arguments]}
    if origin is list or (origin is tuple and len(arguments) == 2 and arguments[1] is Ellipsis):
        return {"type": "array", "items": _definition(arguments[0], definitions)}
    if origin is tuple and arguments:
        return {
            "type": "array",
            "prefixItems": [_definition(member, definitions) for member in arguments],
            "minItems": len(arguments),
            "maxItems": len(arguments),
            "items": False,
        }
    if origin is dict and arguments[0] is str:
        return {"type": "object", "additionalProperties": _definition(arguments[1], definitions)}
    if not isinstance(annotation, type) or not has(annotation):
        raise ContractError(f"Unsupported schema annotation: {annotation!r}")

    # Register before descending so recursive classes can use local references.
    name = annotation.__name__
    if name not in definitions:
        definition: Schema = {"type": "object", "additionalProperties": False}
        definitions[name] = definition
        hints = get_type_hints(annotation)
        properties: dict[str, Schema] = {}
        required: list[str] = []
        for attribute in fields(annotation):
            properties[attribute.name] = _definition(hints[attribute.name], definitions) | dict(attribute.metadata)
            if attribute.default is NOTHING:
                required.append(attribute.name)
        definition.update(title=name, properties=properties, required=required)
    return {"$ref": f"#/$defs/{name}"}


def schema_for(annotation: object) -> Schema:
    """
    Build a new schema solely from annotations, defaults and field constraints.

    Args:
        annotation (object): Supported attrs class or parameterized collection type.

    Returns:
        Schema: Fresh Draft 2020-12 document with all references embedded.

    Unsupported annotations propagate ContractError from the definition compiler.
    """
    definitions: dict[str, Schema] = {}
    root = _definition(annotation, definitions)
    schema = {"$schema": DIALECT, **root, "$defs": definitions}
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=64)
def _validator(annotation: object) -> Draft202012Validator:
    """
    Compile a bounded process-local validator for an immutable type definition.

    Args:
        annotation (object): Supported hashable type declaration.

    Returns:
        Draft202012Validator: Validator with no external resolution requirements.
    """
    return Draft202012Validator(schema_for(annotation))


def validate_value(value: object, annotation: object) -> None:
    """
    Reject unknown keys and invalid field shapes without including payloads in errors.

    Args:
        value (object): Decoded JSON input, never mutated.
        annotation (object): Authoritative schema type.

    Returns:
        None: Completes after structural validation.

    Raises:
        ContractError: The first schema error identifies a path and violated keyword.
    """
    error = next(_validator(annotation).iter_errors(value), None)
    if error is not None:
        path = "/".join(str(item) for item in error.absolute_path) or "$"
        raise ContractError(f"Contract violation at {path}: {error.validator}")


@frozen
class Codec[T]:
    """
    Bind strict JSON validation and cattrs conversion to one authoritative type.

    Attributes:
        target (type[T]): Attrs record or supported collection type for this codec.
    """

    target: type[T]

    def decode(self, value: object) -> T:
        """
        Validate a JSON shape and structure a newly owned typed record with cattrs.

        Args:
            value (object): Untrusted JSON input, unchanged on success and failure.

        Returns:
            T: Structured record with immutable tuple collections where declared.

        Raises:
            ContractError: Shape, primitive types or constructor constraints are invalid.
        """
        validate_value(value, self.target)
        try:
            return CONVERTER.structure(value, self.target)
        except (BaseValidationError, TypeError, ValueError) as error:
            raise ContractError("Validated shape cannot be structured into its declared types") from error

    def read(self, path: Path) -> T:
        """
        Read one UTF-8 JSON source through its authoritative typed boundary.

        Filesystem errors propagate unchanged as OSError.

        Args:
            path (Path): Existing source file.

        Returns:
            T: Fresh validated record; no source files are changed.

        Raises:
            ContractError: JSON syntax, shape or primitive types are invalid.
        """
        try:
            value: object = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ContractError(f"Invalid JSON at line {error.lineno}, column {error.colno}") from error
        return self.decode(value)
