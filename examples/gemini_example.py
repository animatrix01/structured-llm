"""Gemini example using LLM Reliability Engine.

Requirements:
    pip install gemini python-dotenv

Environment:
    GEMINI_API_KEY=<your_api_key>

This example has not been executed as part of the v0.1.0 release.
"""





"""
Google Gemini example using LLM Reliability Engine.
"""

import asyncio
import os

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

from llm_reliability_engine import (
    ReliabilityConfig,
    ReliabilityEngine,
)

load_dotenv()


class User(BaseModel):
    name: str
    age: int


client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
)


async def gemini_llm(prompt: str) -> str:
    print("\n========== PROMPT SENT TO GEMINI ==========\n")
    print(prompt)
    print("\n==========================================\n")

    response = await client.aio.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    return response.text


async def main():
    engine = ReliabilityEngine(
        llm=gemini_llm,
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