"""Exception types for LLM Reliability Engine."""

from llm_reliability_engine.models.result import ReliabilityMetadata


class ReliabilityExhaustedError(Exception):
    """Raised when ``generate()`` fails after all retries are exhausted.

    Carries the same diagnostic payload as a soft-failure ``StructuredResult``
    so callers can inspect attempts, repair path, and validation errors.

    Attributes:
        metadata: Diagnostics for the failed run.
        raw_response: Last raw LLM text, when available.
    """

    def __init__(
        self,
        message: str,
        *,
        metadata: ReliabilityMetadata,
        raw_response: str | None = None,
    ) -> None:
        super().__init__(message)
        self.metadata = metadata
        self.raw_response = raw_response
