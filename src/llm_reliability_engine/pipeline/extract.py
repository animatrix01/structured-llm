"""Extract a JSON candidate string from raw LLM output."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

ExtractMethod = Literal["direct", "extracted"]

_FENCE_PATTERN = re.compile(
    r"```(?:json|JSON)?\s*\n?(.*?)\n?```",
    re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    """A JSON candidate located in raw LLM text.

    Attributes:
        candidate: Substring that should be passed to the JSON parser.
        method: ``direct`` if the whole response looked like JSON;
            ``extracted`` if it came from a fence or balanced slice.
    """

    candidate: str
    method: ExtractMethod


def extract_json_candidate(raw_text: str) -> ExtractionResult | None:
    """Return the best JSON candidate from raw LLM output, if any.

    Strategy (first match wins):

    1. Stripped text starts with ``{`` / ``[`` and ends with ``}`` / ``]``
       → ``method="direct"``.
    2. Markdown fenced code block whose body looks like JSON
       → ``method="extracted"``.
    3. First balanced ``{...}`` or ``[...]`` slice (string-aware)
       → ``method="extracted"``.

    This function does not parse, validate, or repair JSON.

    Args:
        raw_text: Unprocessed text returned by the LLM.

    Returns:
        An ``ExtractionResult`` with the candidate string, or ``None`` if
        no plausible JSON candidate was found.
    """
    if not raw_text or not raw_text.strip():
        return None

    stripped = raw_text.strip()

    if _looks_like_json(stripped):
        return ExtractionResult(candidate=stripped, method="direct")

    fence_candidate = _extract_from_fence(raw_text)
    if fence_candidate is not None:
        return ExtractionResult(candidate=fence_candidate, method="extracted")

    slice_candidate = _extract_balanced_json(raw_text)
    if slice_candidate is not None:
        return ExtractionResult(candidate=slice_candidate, method="extracted")

    return None


def _looks_like_json(text: str) -> bool:
    """Heuristic: text is delimited like a JSON object or array."""
    if len(text) < 2:
        return False
    return (text[0] == "{" and text[-1] == "}") or (text[0] == "[" and text[-1] == "]")


def _extract_from_fence(text: str) -> str | None:
    """Return the first fenced block body that looks like JSON, if any."""
    for content in _FENCE_PATTERN.findall(text):
        candidate = content.strip()
        if _looks_like_json(candidate):
            return candidate
    return None


def _extract_balanced_json(text: str) -> str | None:
    """Return the first balanced object/array slice in ``text``, if any."""
    start_obj = text.find("{")
    start_arr = text.find("[")

    if start_obj == -1 and start_arr == -1:
        return None

    if start_obj == -1 or (start_arr != -1 and start_arr < start_obj):
        start = start_arr
        open_ch, close_ch = "[", "]"
    else:
        start = start_obj
        open_ch, close_ch = "{", "}"

    end = _find_balanced_end(text, start, open_ch, close_ch)
    if end is None:
        return None
    return text[start : end + 1]


def _find_balanced_end(
    text: str,
    start: int,
    open_ch: str,
    close_ch: str,
) -> int | None:
    """Find index of the matching closer for ``text[start]``, or ``None``."""
    depth = 0
    in_string = False
    escape = False

    for i in range(start, len(text)):
        ch = text[i]

        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue

        if ch == '"':
            in_string = True
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i
            if depth < 0:
                return None

    return None
