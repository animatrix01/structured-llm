"""Shared pytest fixtures."""

from __future__ import annotations

import asyncio

import pytest
from pydantic import BaseModel


class User(BaseModel):
    """Simple schema used across integration tests."""

    name: str
    age: int


class MockLLM:
    """Async LLM stub that returns a scripted sequence of responses."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = responses
        self.prompts: list[str] = []
        self._index = 0

    async def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if self._index >= len(self._responses):
            return self._responses[-1]
        response = self._responses[self._index]
        self._index += 1
        return response


@pytest.fixture
def user_schema() -> type[User]:
    return User


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip real backoff delays during retry integration tests."""

    async def instant_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", instant_sleep)


@pytest.fixture
def fast_config_kwargs() -> dict[str, float | int]:
    """Small backoff for tests that exercise retry timing."""
    return {"max_retries": 2, "retry_backoff_seconds": 0.0}
