"""Orchestration for LLM Reliability Engine."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from llm_reliability_engine.config import ReliabilityConfig
from llm_reliability_engine.models.errors import ReliabilityExhaustedError
from llm_reliability_engine.models.result import (
    ParseMethod,
    ReliabilityMetadata,
    StructuredResult,
)
from llm_reliability_engine.pipeline.extract import extract_json_candidate
from llm_reliability_engine.pipeline.parse import parse_json
from llm_reliability_engine.pipeline.repair import repair_json_text
from llm_reliability_engine.pipeline.validate import validate_against_schema
from llm_reliability_engine.prompts.builder import (
    FailureKind,
    build_initial_prompt,
    build_repair_prompt,
)
from llm_reliability_engine.protocols import LLMProvider
from llm_reliability_engine.retry.policy import evaluate_retry

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True, slots=True)
class AttemptOutcome(Generic[T]):
    """Internal result of processing one raw LLM response."""

    success: bool
    data: T | None = None
    failure_kind: FailureKind | None = None
    parse_error: str | None = None
    validation_errors: list[dict[str, Any]] = field(default_factory=list)
    parse_method: ParseMethod | None = None
    used_deterministic_repair: bool = False


class ReliabilityEngine:
    """Reliability middleware for LLM structured outputs."""

    def __init__(
        self,
        llm: LLMProvider,
        config: ReliabilityConfig | None = None,
    ) -> None:
        if not isinstance(llm, LLMProvider):
            raise TypeError("llm must satisfy the LLMProvider protocol.")
        self._llm = llm
        self._config = config or ReliabilityConfig()

    async def generate(
        self,
        prompt: str,
        schema: type[T],
    ) -> StructuredResult[T]:
        """Generate a validated structured output from an LLM response.

        Args:
            prompt: User task or instruction.
            schema: Pydantic model class defining the expected output shape.

        Returns:
            A ``StructuredResult`` with validated data and run metadata.

        Raises:
            TypeError: If ``schema`` is not a Pydantic ``BaseModel`` subclass.
            ReliabilityExhaustedError: When all retries fail and
                ``config.raise_on_failure`` is True.
        """
        if not isinstance(schema, type) or not issubclass(schema, BaseModel):
            raise TypeError("schema must be a Pydantic BaseModel subclass.")

        config = self._config
        run_start = time.perf_counter()

        attempts = 0
        llm_latency_ms = 0.0
        repair_strategies_used: list[str] = []
        retry_reasons: list[str] = []
        validation_errors: list[dict[str, Any]] = []
        last_raw_response = ""
        last_parse_method: ParseMethod | None = None

        current_prompt = build_initial_prompt(prompt, schema, config)

        while True:
            llm_start = time.perf_counter()
            raw_response = await self._llm(current_prompt)
            llm_latency_ms += (time.perf_counter() - llm_start) * 1000

            attempts += 1
            last_raw_response = raw_response

            outcome = self._process_response(raw_response, schema)

            if outcome.used_deterministic_repair:
                repair_strategies_used.append("deterministic_repair")

            if outcome.parse_method is not None:
                last_parse_method = outcome.parse_method

            if outcome.validation_errors:
                validation_errors = outcome.validation_errors

            if outcome.success:
                parse_method = outcome.parse_method
                if attempts >= 2:
                    parse_method = "llm_repair"

                total_latency_ms = (time.perf_counter() - run_start) * 1000
                metadata = self._build_metadata(
                    success=True,
                    attempts=attempts,
                    total_latency_ms=total_latency_ms,
                    llm_latency_ms=llm_latency_ms,
                    validation_passed=True,
                    parse_method=parse_method,
                    repair_strategies_used=repair_strategies_used,
                    validation_errors=[],
                    retry_reasons=retry_reasons,
                )
                return StructuredResult(
                    data=outcome.data,
                    metadata=metadata,
                    raw_response=(
                        last_raw_response if config.include_raw_response else None
                    ),
                )

            failure_kind = outcome.failure_kind
            if failure_kind is None:
                raise RuntimeError("Failed attempt must include a failure_kind.")

            decision = evaluate_retry(
                failure_kind=failure_kind,
                attempts_made=attempts,
                config=config,
            )

            if not decision.should_retry:
                total_latency_ms = (time.perf_counter() - run_start) * 1000
                metadata = self._build_metadata(
                    success=False,
                    attempts=attempts,
                    total_latency_ms=total_latency_ms,
                    llm_latency_ms=llm_latency_ms,
                    validation_passed=False,
                    parse_method=last_parse_method,
                    repair_strategies_used=repair_strategies_used,
                    validation_errors=validation_errors,
                    retry_reasons=retry_reasons,
                )
                raw = last_raw_response if config.include_raw_response else None

                if config.raise_on_failure:
                    raise ReliabilityExhaustedError(
                        (
                            "Failed to produce valid structured output after "
                            f"{attempts} attempt(s)."
                        ),
                        metadata=metadata,
                        raw_response=raw,
                    )

                return StructuredResult(
                    data=None,
                    metadata=metadata,
                    raw_response=raw,
                )

            if decision.reason is None:
                raise RuntimeError("Retry decision must include a reason.")

            retry_reasons.append(decision.reason)
            await asyncio.sleep(decision.backoff_seconds)

            current_prompt = build_repair_prompt(
                original_prompt=prompt,
                schema=schema,
                raw_response=last_raw_response,
                failure_kind=failure_kind,
                config=config,
                parse_error=outcome.parse_error,
                validation_errors=outcome.validation_errors or None,
            )

    def _process_response(
        self,
        raw_text: str,
        schema: type[T],
    ) -> AttemptOutcome[T]:
        """Process one raw LLM response through extract, parse, repair, validate."""
        config = self._config

        extraction = extract_json_candidate(raw_text)
        if extraction is None:
            return AttemptOutcome(success=False, failure_kind="extract_error")

        candidate = extraction.candidate
        used_deterministic_repair = False
        parse_result = parse_json(candidate)

        if not parse_result.ok:
            if config.enable_deterministic_repair:
                repair_result = repair_json_text(candidate)
                if repair_result.ok and repair_result.repaired is not None:
                    used_deterministic_repair = True
                    parse_result = parse_json(repair_result.repaired)

            if not parse_result.ok:
                message = (
                    parse_result.error.message
                    if parse_result.error is not None
                    else "Unknown parse error."
                )
                return AttemptOutcome(
                    success=False,
                    failure_kind="json_parse_error",
                    parse_error=message,
                )

        if parse_result.data is None:
            return AttemptOutcome(
                success=False,
                failure_kind="json_parse_error",
                parse_error="Parse succeeded but returned no data.",
            )

        parse_method: ParseMethod = (
            "deterministic_repair"
            if used_deterministic_repair
            else extraction.method
        )

        validation = validate_against_schema(parse_result.data, schema)
        if validation.ok:
            return AttemptOutcome(
                success=True,
                data=validation.data,
                parse_method=parse_method,
                used_deterministic_repair=used_deterministic_repair,
            )

        return AttemptOutcome(
            success=False,
            failure_kind="validation_error",
            validation_errors=validation.errors,
            parse_method=parse_method,
            used_deterministic_repair=used_deterministic_repair,
        )

    def _build_metadata(
        self,
        *,
        success: bool,
        attempts: int,
        total_latency_ms: float,
        llm_latency_ms: float,
        validation_passed: bool,
        parse_method: ParseMethod | None,
        repair_strategies_used: list[str],
        validation_errors: list[dict[str, Any]],
        retry_reasons: list[str],
    ) -> ReliabilityMetadata:
        """Assemble run metadata for a terminal success or failure outcome."""
        return ReliabilityMetadata(
            success=success,
            attempts=attempts,
            total_latency_ms=total_latency_ms,
            llm_latency_ms=llm_latency_ms,
            validation_passed=validation_passed,
            parse_method=parse_method,
            repair_strategies_used=repair_strategies_used,
            validation_errors=validation_errors,
            retry_reasons=retry_reasons,
        )
