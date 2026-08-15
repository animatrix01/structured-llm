<div align="center">

# LLM Reliability Engine

### Make every LLM response reliable.

Automatically extract, repair, validate, and retry LLM responses until they become reliable, schema-validated Python objects.

---

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Async](https://img.shields.io/badge/Async-First-success)

</div>

---

# What is LLM Reliability Engine?

Large Language Models are powerful—but they are not always reliable.

Even when you ask for JSON, models frequently return:

- JSON wrapped inside Markdown
- Extra explanations before or after the JSON
- Invalid JSON syntax
- Wrong field types
- Missing required fields
- Outputs that fail schema validation

Every AI application eventually has to solve these problems.

**LLM Reliability Engine** solves them automatically.

Instead of manually handling extraction, parsing, validation, retries, and malformed responses in every project, developers simply call one API while the engine manages the complete reliability pipeline.

```python
result = await engine.generate(
    prompt="Generate a user profile",
    schema=User,
)
```

The engine takes care of everything else.

---

# Why?

Most developers begin with something like this:

```python
response = await llm(prompt)

data = json.loads(response)

user = User.model_validate(data)
```

This works...

Until the model responds with:

````text
Sure! Here's the JSON:

```json
{
    "name": "John",
    "age": 25,
}
```

Hope this helps!

---

# Installation

## Install from Source

```bash
git clone https://github.com/1divyanshdev/llm-reliability-engine.git

cd llm-reliability-engine

pip install -e .
```

## Install from PyPI

> Coming soon

```bash
pip install llm-reliability-engine
```

---

# Quick Start

Define your output schema.

```python
from pydantic import BaseModel

class User(BaseModel):
    name: str
    age: int
```

Create an LLM provider.

```python
from groq import AsyncGroq

client = AsyncGroq(api_key="YOUR_API_KEY")


async def groq_llm(prompt: str) -> str:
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
```

Create the engine.

```python
from llm_reliability_engine import (
    ReliabilityConfig,
    ReliabilityEngine,
)

engine = ReliabilityEngine(
    llm=groq_llm,
    config=ReliabilityConfig(),
)
```

Generate structured output.

```python
result = await engine.generate(
    prompt="Generate a fictional user profile.",
    schema=User,
)

print(result.data)
print(result.metadata)
```

---

# Example Output

```python
User(
    name="Emily Wilson",
    age=32,
)
```

Metadata

```python
ReliabilityMetadata(
    success=True,
    attempts=1,
    validation_passed=True,
    parse_method="direct",
    repair_strategies_used=[],
    validation_errors=[],
    retry_reasons=[],
)
```

---

# Using Any LLM Provider

LLM Reliability Engine is **provider-agnostic**.

If your provider implements:

```python
async def my_llm(prompt: str) -> str:
    ...
```

it can be used with the engine.

```python
engine = ReliabilityEngine(
    llm=my_llm,
    config=ReliabilityConfig(),
)
```

Supported providers include:

- Groq
- OpenAI
- Anthropic
- Google Gemini
- Ollama
- Together AI
- Cerebras
- OpenRouter
- Any custom provider

---

# How It Works

```text
Developer
      │
      ▼
engine.generate()
      │
      ▼
Prompt Builder
      │
      ▼
LLM Provider
      │
      ▼
JSON Extraction
      │
      ▼
JSON Parsing
      │
      ▼
Deterministic Repair
      │
      ▼
Schema Validation
      │
      ▼
Retry Policy
      │
      ▼
StructuredResult[T]
```

The application interacts with only a single public API while the engine handles the entire reliability pipeline internally.

---

# Philosophy

LLMs should not return strings.

They should return reliable, validated objects.

Instead of writing extraction, parsing, validation and retry logic in every project, applications should simply define the expected schema and let the engine guarantee the output.

---

# Architecture

LLM Reliability Engine is built around a modular pipeline where every stage has a single responsibility.

```text
                    Developer
                         │
                         ▼
               ReliabilityEngine.generate()
                         │
                         ▼
                 Prompt Builder
                         │
                         ▼
                 LLM Provider
         (Groq, OpenAI, Gemini...)
                         │
                         ▼
              Raw LLM Response
                         │
         ┌───────────────┴───────────────┐
         ▼                               ▼
 JSON Extraction                  Already JSON
         │                               │
         └───────────────┬───────────────┘
                         ▼
                   JSON Parser
                         │
             ┌───────────┴───────────┐
             ▼                       ▼
         Parse Failed          Parse Success
             │                       │
             ▼                       ▼
   Deterministic Repair      Schema Validation
             │                       │
             ▼                       ▼
        Parse Again           Validation Success?
                                     │
                      ┌──────────────┴──────────────┐
                      ▼                             ▼
                 Success                    Validation Failed
                      │                             │
                      ▼                             ▼
            StructuredResult<T>          Retry Decision
                                                │
                                                ▼
                                         LLM Repair Prompt
                                                │
                                                ▼
                                             Retry Loop
```

---

# Reliability Pipeline

Every call to `generate()` follows the same sequence.

| Stage | Responsibility |
|--------|----------------|
| Prompt Builder | Builds the final prompt and injects the schema |
| LLM Provider | Sends the prompt to the language model |
| Extraction | Finds JSON inside noisy responses |
| Parsing | Converts JSON text into Python objects |
| Repair | Repairs malformed JSON without another API call |
| Validation | Validates against the provided Pydantic schema |
| Retry Policy | Decides whether another LLM attempt is required |
| Result | Returns a validated object with metadata |

---

# Project Structure

```text
src/
└── llm_reliability_engine/
    ├── engine.py
    ├── config.py
    ├── protocols.py
    ├── models/
    │   ├── result.py
    │   └── errors.py
    ├── pipeline/
    │   ├── extract.py
    │   ├── parse.py
    │   ├── repair.py
    │   └── validate.py
    ├── prompts/
    │   └── builder.py
    └── retry/
        └── policy.py
```

Each module has a single responsibility, making the library easier to test, maintain, and extend.

---

# Configuration

The engine is configured through `ReliabilityConfig`.

```python
config = ReliabilityConfig(
    max_retries=3,
    enable_llm_repair=True,
    retry_on_validation_failure=True,
    include_schema_in_prompt=True,
)
```

| Option | Description |
|----------|-------------|
| `max_retries` | Maximum number of LLM retry attempts |
| `enable_llm_repair` | Enables retry prompts after failures |
| `retry_on_validation_failure` | Retry when schema validation fails |
| `include_schema_in_prompt` | Automatically inject the JSON schema |
| `include_raw_response` | Include the original LLM response in the result |

---

# Understanding Reliability Metadata

Every generation includes a detailed metadata object describing exactly what happened during execution.

```python
ReliabilityMetadata(
    success=True,
    attempts=2,
    validation_passed=True,
    parse_method="llm_repair",
    repair_strategies_used=[
        "deterministic_repair"
    ],
    validation_errors=[],
    retry_reasons=[
        "validation_error"
    ],
)
```

---

## Metadata Fields

### success

Whether the engine successfully produced a validated object.

```python
success = True
```

---

### attempts

How many LLM calls were required.

```python
attempts = 1
```

means the first response succeeded.

```python
attempts = 2
```

means one retry was needed.

---

### parse_method

Indicates how the JSON was obtained.

Possible values:

- `direct`
- `extracted`
- `deterministic_repair`
- `llm_repair`

---

### repair_strategies_used

Records every repair strategy applied during execution.

Example:

```python
[
    "deterministic_repair"
]
```

---

### validation_errors

Structured Pydantic validation errors.

Example:

```python
[
    {
        "field": "age",
        "error": "Input should be a valid integer"
    }
]
```

---

### retry_reasons

Explains why another LLM attempt was made.

Example:

```python
[
    "validation_error"
]
```

---

# Error Handling

When retries are exhausted, the engine raises:

```python
ReliabilityExhaustedError
```

Example:

```python
try:
    result = await engine.generate(...)
except ReliabilityExhaustedError as exc:
    print(exc.metadata)
```

When `raise_on_failure=False`, the engine instead returns:

```python
StructuredResult(
    data=None,
    metadata=...
)
```

allowing applications to continue without exceptions.
