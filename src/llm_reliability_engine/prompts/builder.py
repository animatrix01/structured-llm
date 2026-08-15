"""Build initial and repair prompts for LLM structured output."""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel

from llm_reliability_engine.config import ReliabilityConfig

FailureKind = Literal["extract_error", "json_parse_error", "validation_error"]

_DEFAULT_REPAIR_TEMPLATE = """\
Your previous response could not be used.

Original task:
{original_prompt}

Expected JSON schema:
{schema_json}

Your previous response:
{raw_response}

Error details:
{error_details}

Return ONLY corrected valid JSON matching the schema.
No markdown fences, no explanation.\
"""

_SCHEMA_INSTRUCTION = """\
Respond with valid JSON matching this schema:
```json
{schema_json}
```

Return only the JSON object or array. No markdown fences, no explanation.\
"""


def build_initial_prompt(
    prompt: str,
    schema: type[BaseModel],
    config: ReliabilityConfig,
) -> str:
    """Build the first LLM prompt for a ``generate()`` run.

    Optionally prepends ``config.system_prompt`` and appends the Pydantic JSON
    schema when ``config.include_schema_in_prompt`` is enabled.

    Args:
        prompt: User task or instruction.
        schema: Pydantic model class defining the expected output shape.
        config: Engine configuration.

    Returns:
        The full prompt string to send to the LLM.
    """
    sections: list[str] = []

    if config.system_prompt:
        sections.append(config.system_prompt.strip())

    sections.append(prompt.strip())

    if config.include_schema_in_prompt:
        sections.append(_SCHEMA_INSTRUCTION.format(schema_json=_schema_json(schema)))

    return "\n\n".join(sections)


def build_repair_prompt(
    *,
    original_prompt: str,
    schema: type[BaseModel],
    raw_response: str,
    failure_kind: FailureKind,
    config: ReliabilityConfig,
    parse_error: str | None = None,
    validation_errors: list[dict[str, Any]] | None = None,
) -> str:
    """Build a repair prompt after extract, parse, or validation failure.

    Args:
        original_prompt: The user's original task prompt (not the augmented
            initial prompt).
        schema: Pydantic model class for the expected output.
        raw_response: Last raw LLM text from the failed attempt.
        failure_kind: Which stage failed before this repair attempt.
        config: Engine configuration.
        parse_error: Parse error message when ``failure_kind`` is
            ``json_parse_error``.
        validation_errors: Structured field errors when ``failure_kind`` is
            ``validation_error``.

    Returns:
        The repair prompt string to send to the LLM.
    """
    error_details = _format_error_details(
        failure_kind=failure_kind,
        parse_error=parse_error,
        validation_errors=validation_errors,
    )
    schema_json = _schema_json(schema)

    template = config.repair_prompt_template or _DEFAULT_REPAIR_TEMPLATE
    repair_body = template.format(
        original_prompt=original_prompt.strip(),
        schema_json=schema_json,
        raw_response=raw_response.strip(),
        error_details=error_details,
    )

    if config.system_prompt:
        return f"{config.system_prompt.strip()}\n\n{repair_body}"

    return repair_body


def _schema_json(schema: type[BaseModel]) -> str:
    """Serialize a Pydantic model's JSON schema for prompt injection."""
    return json.dumps(schema.model_json_schema(), indent=2)


def _format_error_details(
    *,
    failure_kind: FailureKind,
    parse_error: str | None,
    validation_errors: list[dict[str, Any]] | None,
) -> str:
    """Format failure context for a repair prompt."""
    if failure_kind == "extract_error":
        return (
            "No JSON object or array could be extracted from the response. "
            "Return only valid JSON matching the schema."
        )

    if failure_kind == "json_parse_error":
        message = parse_error or "The response was not valid JSON."
        return f"JSON parse error: {message}"

    if failure_kind == "validation_error":
        if not validation_errors:
            return "The JSON did not match the required schema."
        lines = ["Schema validation errors:"]
        for err in validation_errors:
            field = err.get("field") or "(root)"
            error = err.get("error", "")
            input_value = err.get("input")
            lines.append(f"- {field}: {error} (received: {input_value!r})")
        return "\n".join(lines)

    return "The response could not be used."
