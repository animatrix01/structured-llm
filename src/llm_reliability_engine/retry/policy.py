"""Retry and backoff policy for LLM Reliability Engine."""

from __future__ import annotations

from dataclasses import dataclass

from llm_reliability_engine.config import ReliabilityConfig
from llm_reliability_engine.prompts.builder import FailureKind


@dataclass(frozen=True, slots=True)
class RetryDecision:
    """Outcome of evaluating whether another LLM attempt should run.

    Attributes:
        should_retry: Whether the engine should schedule another LLM call.
        reason: The failure kind driving the retry, when ``should_retry`` is True.
        backoff_seconds: Delay before the next attempt (0 when not retrying).
    """

    should_retry: bool
    reason: FailureKind | None = None
    backoff_seconds: float = 0.0


def evaluate_retry(
    *,
    failure_kind: FailureKind,
    attempts_made: int,
    config: ReliabilityConfig,
) -> RetryDecision:
    """Decide whether to retry after a failed attempt.

    Pure policy only — does not sleep, build prompts, or call an LLM.

    Attempt accounting: ``attempts_made`` is the number of LLM calls already
    made (including the failed one). With ``max_retries=3``, up to four LLM
    calls may run: one initial attempt plus three repair retries.

    Args:
        failure_kind: Which stage failed on the last attempt.
        attempts_made: Total LLM invocations completed so far.
        config: Engine configuration.

    Returns:
        A ``RetryDecision`` with retry eligibility, reason, and backoff.
    """
    remaining_retries = config.max_retries - (attempts_made - 1)

    if remaining_retries <= 0:
        return RetryDecision(should_retry=False)

    if not config.enable_llm_repair:
        return RetryDecision(should_retry=False)

    if failure_kind == "validation_error" and not config.retry_on_validation_failure:
        return RetryDecision(should_retry=False)

    backoff_seconds = config.retry_backoff_seconds * (2 ** (attempts_made - 1))

    return RetryDecision(
        should_retry=True,
        reason=failure_kind,
        backoff_seconds=backoff_seconds,
    )
