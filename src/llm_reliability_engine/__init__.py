"""LLM Reliability Engine — reliability middleware for LLM structured outputs."""

from llm_reliability_engine.config import ReliabilityConfig
from llm_reliability_engine.engine import ReliabilityEngine
from llm_reliability_engine.models.errors import ReliabilityExhaustedError
from llm_reliability_engine.models.result import ReliabilityMetadata, StructuredResult
from llm_reliability_engine.protocols import LLMProvider

__version__ = "0.1.0"

__all__ = [
    "LLMProvider",
    "ReliabilityConfig",
    "ReliabilityEngine",
    "ReliabilityExhaustedError",
    "ReliabilityMetadata",
    "StructuredResult",
    "__version__",
]
