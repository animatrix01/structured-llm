"""Validate parsed JSON data against a Pydantic schema."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True, slots=True)
class ValidationResult(Generic[T]):
    """Outcome of validating parsed data against a Pydantic schema.

    On success, ``data`` is a validated model instance and ``errors`` is empty.
    On failure, ``data`` is ``None`` and ``errors`` holds structured field errors.
    """

    data: T | None = None
    errors: list[dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Return True when validation produced a model instance."""
        return self.data is not None and not self.errors


def validate_against_schema(
    data: dict[str, Any] | list[Any],
    schema: type[T],
) -> ValidationResult[T]:
    """Validate parsed JSON data against a Pydantic model class.

    Does not extract, parse, or repair JSON. Callers should pass the ``data``
    from a successful parse stage.

    Args:
        data: Parsed JSON object or array from ``parse_json``.
        schema: Pydantic ``BaseModel`` subclass to validate against.

    Returns:
        A ``ValidationResult`` with either a validated instance or structured
        field errors suitable for metadata and repair prompts.
    """
    try:
        instance = schema.model_validate(data)
    except ValidationError as exc:
        return ValidationResult(errors=_format_validation_errors(exc))

    return ValidationResult(data=instance)


def _format_validation_errors(exc: ValidationError) -> list[dict[str, Any]]:
    """Convert Pydantic errors into a stable, prompt-friendly structure."""
    formatted: list[dict[str, Any]] = []
    for err in exc.errors():
        loc = err.get("loc", ())
        field_path = ".".join(str(part) for part in loc) if loc else ""
        formatted.append(
            {
                "field": field_path,
                "error": err.get("msg", ""),
                "type": err.get("type", ""),
                "input": err.get("input"),
            }
        )
    return formatted
