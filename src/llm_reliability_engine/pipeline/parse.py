"""Parse a JSON candidate string into a Python object."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class JSONParseError:
    """Structured failure from the parse stage (not a raised exception).

    Attributes:
        message: Human-readable reason parsing failed.
        candidate: The string that was passed to the parser.
    """

    message: str
    candidate: str


@dataclass(frozen=True, slots=True)
class ParseResult:
    """Outcome of parsing a JSON candidate.

    On success, ``data`` is a ``dict`` or ``list`` and ``error`` is ``None``.
    On failure, ``data`` is ``None`` and ``error`` describes the failure.
    """

    data: dict[str, Any] | list[Any] | None = None
    error: JSONParseError | None = None

    @property
    def ok(self) -> bool:
        """Return True when parsing produced a JSON object or array."""
        return self.error is None and self.data is not None


def parse_json(candidate: str) -> ParseResult:
    """Parse a JSON candidate into a ``dict`` or ``list``.

    Does not extract JSON from surrounding text, validate against a schema,
    or attempt repair. Callers should pass the output of extraction.

    Args:
        candidate: JSON candidate string from the extract stage.

    Returns:
        A ``ParseResult`` with either ``data`` set or a ``JSONParseError``.
    """
    if not candidate or not candidate.strip():
        return ParseResult(
            error=JSONParseError(
                message="Candidate is empty.",
                candidate=candidate,
            )
        )

    try:
        loaded = json.loads(candidate)
    except json.JSONDecodeError as exc:
        return ParseResult(
            error=JSONParseError(
                message=f"JSON decode error at position {exc.pos}: {exc.msg}",
                candidate=candidate,
            )
        )

    if not isinstance(loaded, (dict, list)):
        return ParseResult(
            error=JSONParseError(
                message=(
                    "Parsed JSON must be an object or array, "
                    f"got {type(loaded).__name__}."
                ),
                candidate=candidate,
            )
        )

    return ParseResult(data=loaded)
