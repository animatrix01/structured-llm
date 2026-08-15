"""Deterministic JSON syntax repair using json-repair."""

from __future__ import annotations

from dataclasses import dataclass

import json_repair


@dataclass(frozen=True, slots=True)
class RepairResult:
    """Outcome of deterministic JSON repair.

    On success, ``repaired`` is a JSON candidate string ready for ``parse_json``.
    On failure, ``repaired`` is ``None`` and ``error`` explains why.
    """

    repaired: str | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        """Return True when repair produced a non-empty candidate string."""
        return self.repaired is not None and self.error is None


def repair_json_text(candidate: str) -> RepairResult:
    """Attempt syntax repair on a JSON candidate string.

    Uses the ``json-repair`` library to fix common LLM JSON issues (trailing
    commas, truncated quotes, etc.). Does not extract JSON from prose,
    validate against a schema, or call an LLM.

    The returned string must still be passed through ``parse_json`` by the
    caller — this stage does not parse.

    Args:
        candidate: Broken or partial JSON candidate from the extract stage.

    Returns:
        A ``RepairResult`` with either a repaired candidate string or an error.
    """
    if not candidate or not candidate.strip():
        return RepairResult(error="Candidate is empty.")

    try:
        repaired = json_repair.repair_json(candidate, return_objects=False)
    except Exception as exc:  # noqa: BLE001 - library may raise various errors
        return RepairResult(error=f"Deterministic repair failed: {exc}")

    if not isinstance(repaired, str):
        return RepairResult(
            error=(
                "Deterministic repair returned "
                f"{type(repaired).__name__}, expected str."
            )
        )

    if not repaired.strip():
        return RepairResult(error="Deterministic repair produced an empty result.")

    return RepairResult(repaired=repaired)
    