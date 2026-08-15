"""
Basic Groq example using LLM Reliability Engine.

Requirements:
    pip install groq python-dotenv

Environment:
    GROQ_API_KEY=<your-api-key>
"""

import asyncio
import os

from dotenv import load_dotenv
from groq import AsyncGroq
from pydantic import BaseModel

from llm_reliability_engine import (
    ReliabilityConfig,
    ReliabilityEngine,
)

load_dotenv()

client = AsyncGroq(
    api_key=os.getenv("GROQ_API_KEY"),
)


class User(BaseModel):
    """Expected structured output."""

    name: str
    age: int


async def groq_llm(prompt: str) -> str:
    """Groq provider implementation."""

    response = await client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        temperature=0,
    )

    return response.choices[0].message.content


async def main():
    engine = ReliabilityEngine(
        llm=groq_llm,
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