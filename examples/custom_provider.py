"""
Basic custom provider example using LLM Reliability Engine.

This example demonstrates that any async function matching the
LLMProvider protocol can be used with the engine.
"""

import asyncio

from pydantic import BaseModel

from llm_reliability_engine import (
    ReliabilityConfig,
    ReliabilityEngine,
)


class User(BaseModel):
    name: str
    age: int


async def my_llm(prompt: str) -> str:
    """
    Custom LLM implementation.

    Replace this with your own provider.
    """

    # Example:
    # response = await my_company_llm.generate(prompt)
    # return response.text

    return """
{
    "name": "Divyansh",
    "age": 19
}
"""


async def main():
    engine = ReliabilityEngine(
        llm=my_llm,
        config=ReliabilityConfig(),
    )

    result = await engine.generate(
        prompt="Generate a fictional user profile.",
        schema=User,
    )

    print("\nStructured Data")
    print(result.data)

    print("\nMetadata")
    print(result.metadata)


if __name__ == "__main__":
    asyncio.run(main())