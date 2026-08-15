"""Integration tests for ReliabilityEngine.generate()."""

from __future__ import annotations

import pytest
from tests.conftest import MockLLM, User

from llm_reliability_engine import (
    ReliabilityConfig,
    ReliabilityEngine,
    ReliabilityExhaustedError,
)


@pytest.mark.asyncio
async def test_generate_success_on_first_attempt(
    user_schema: type[User],
) -> None:
    llm = MockLLM(['{"name": "Ada", "age": 36}'])
    engine = ReliabilityEngine(llm=llm)

    result = await engine.generate("Extract the user.", user_schema)

    assert result.data == User(name="Ada", age=36)
    assert result.metadata.success is True
    assert result.metadata.attempts == 1
    assert result.metadata.validation_passed is True
    assert result.metadata.parse_method == "direct"
    assert result.metadata.repair_strategies_used == []
    assert result.metadata.retry_reasons == []
    assert result.raw_response == '{"name": "Ada", "age": 36}'
    assert len(llm.prompts) == 1


@pytest.mark.asyncio
async def test_generate_extracts_json_from_markdown_fence(
    user_schema: type[User],
) -> None:
    llm = MockLLM(
        ['Here is the data:\n```json\n{"name": "Ada", "age": 36}\n```\nDone.']
    )
    engine = ReliabilityEngine(llm=llm)

    result = await engine.generate("Extract the user.", user_schema)

    assert result.data == User(name="Ada", age=36)
    assert result.metadata.parse_method == "extracted"
    assert result.metadata.attempts == 1


@pytest.mark.asyncio
async def test_generate_uses_deterministic_repair_without_llm_retry(
    user_schema: type[User],
) -> None:
    llm = MockLLM(['{"name": "Ada", "age": 36,}'])
    engine = ReliabilityEngine(
        llm=llm,
        config=ReliabilityConfig(max_retries=0),
    )

    result = await engine.generate("Extract the user.", user_schema)

    assert result.data == User(name="Ada", age=36)
    assert result.metadata.attempts == 1
    assert result.metadata.parse_method == "deterministic_repair"
    assert result.metadata.repair_strategies_used == ["deterministic_repair"]
    assert result.metadata.retry_reasons == []
    assert len(llm.prompts) == 1


@pytest.mark.asyncio
async def test_generate_retries_after_validation_failure(
    user_schema: type[User],
    no_sleep: None,
) -> None:
    llm = MockLLM(
        [
            '{"name": "Ada", "age": "thirty"}',
            '{"name": "Ada", "age": 36}',
        ]
    )
    engine = ReliabilityEngine(
        llm=llm,
        config=ReliabilityConfig(max_retries=1, retry_backoff_seconds=0.0),
    )

    result = await engine.generate("Extract the user.", user_schema)

    assert result.data == User(name="Ada", age=36)
    assert result.metadata.attempts == 2
    assert result.metadata.parse_method == "llm_repair"
    assert result.metadata.retry_reasons == ["validation_error"]
    assert result.metadata.validation_errors == []
    assert len(llm.prompts) == 2
    assert "Schema validation errors" in llm.prompts[1]


@pytest.mark.asyncio
async def test_generate_raises_when_retries_exhausted(
    user_schema: type[User],
    no_sleep: None,
) -> None:
    llm = MockLLM(["no json here"])
    engine = ReliabilityEngine(
        llm=llm,
        config=ReliabilityConfig(
            max_retries=1,
            retry_backoff_seconds=0.0,
            raise_on_failure=True,
        ),
    )

    with pytest.raises(ReliabilityExhaustedError) as exc_info:
        await engine.generate("Extract the user.", user_schema)

    error = exc_info.value
    assert error.metadata.success is False
    assert error.metadata.attempts == 2
    assert error.metadata.validation_passed is False
    assert error.metadata.parse_method is None
    assert error.metadata.retry_reasons == ["extract_error"]
    assert error.raw_response == "no json here"
    assert len(llm.prompts) == 2


@pytest.mark.asyncio
async def test_generate_returns_failure_result_when_raise_disabled(
    user_schema: type[User],
    no_sleep: None,
) -> None:
    llm = MockLLM(['{"name": "Ada", "age": "thirty"}'])
    engine = ReliabilityEngine(
        llm=llm,
        config=ReliabilityConfig(
            max_retries=0,
            raise_on_failure=False,
        ),
    )

    result = await engine.generate("Extract the user.", user_schema)

    assert result.data is None
    assert result.metadata.success is False
    assert result.metadata.attempts == 1
    assert result.metadata.validation_passed is False
    assert result.metadata.parse_method == "direct"
    assert result.metadata.validation_errors
    assert result.metadata.validation_errors[0]["field"] == "age"
    assert result.metadata.retry_reasons == []


@pytest.mark.asyncio
async def test_generate_rejects_non_basemodel_schema() -> None:
    llm = MockLLM(['{"name": "Ada"}'])

    class NotAModel:
        pass

    engine = ReliabilityEngine(llm=llm)

    with pytest.raises(TypeError, match="Pydantic BaseModel subclass"):
        await engine.generate("Extract the user.", NotAModel)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_generate_rejects_plain_model_instance_as_schema() -> None:
    llm = MockLLM(['{"name": "Ada", "age": 36}'])
    engine = ReliabilityEngine(llm=llm)

    with pytest.raises(TypeError, match="Pydantic BaseModel subclass"):
        await engine.generate("Extract the user.", User(name="Ada", age=36))  # type: ignore[arg-type]
