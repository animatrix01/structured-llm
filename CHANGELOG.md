# Changelog

All notable changes to this project will be documented in this file.

The format is inspired by [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project follows [Semantic Versioning](https://semver.org/).

---

## [0.1.0] - 2026-07-30

### Added

- Initial public release of **LLM Reliability Engine**
- ReliabilityEngine orchestration pipeline
- ReliabilityConfig for configurable reliability behavior
- StructuredResult and ReliabilityMetadata models
- LLMProvider protocol for provider-agnostic integrations
- Automatic JSON extraction from mixed LLM responses
- Deterministic JSON repair using `json-repair`
- Pydantic schema validation
- Configurable retry and exponential backoff policies
- Prompt builder for structured output generation
- ReliabilityExhaustedError for terminal failures
- Public package exports
- Integration and unit test suite
- Groq provider example
- Custom provider example
- MIT License
- Initial project documentation

---

## Upcoming

Planned improvements for future releases include:

- OpenAI provider example
- Gemini provider example
- Additional documentation
- Project website
- PyPI release
- Additional reliability strategies
- Performance benchmarks