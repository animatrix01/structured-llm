"""
OpenAI example using LLM Reliability Engine.

Requirements:
    pip install openai python-dotenv

Environment:
    OPENAI_API_KEY=<your_api_key>

This example has not been executed as part of the v0.1.0 release.
"""


"""
OpenAI example using LLM Reliability Engine.
"""

import asyncio
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic import BaseModel

from llm_reliability_engine import (
    ReliabilityConfig,
    ReliabilityEngine,
)

load_dotenv()


class User(BaseModel):
    name: str
    age: int


client = AsyncOpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
)


async def openai_llm(prompt: str) -> str:
    print("\n========== PROMPT SENT TO OPENAI ==========\n")
    print(prompt)
    print("\n==========================================\n")

    response = await client.responses.create(
        model="gpt-5.5",
        input=prompt,
    )

    return response.output_text


async def main():
    engine = ReliabilityEngine(
        llm=openai_llm,
        config=ReliabilityConfig(),
    )

    result = await engine.generate(
        prompt="Generate a fictional user profile.",
        schema=User,
    )

    print("\n========== STRUCTURED DATA ==========\n")
    print(result.data)

    print("\n========== METADATA ==========\n")
    print(result.metadata)


if __name__ == "__main__":
    asyncio.run(main())