# Contributing to LLM Reliability Engine

First off, thank you for considering contributing to **LLM Reliability Engine**! 🎉

Whether you're fixing a bug, improving documentation, adding tests, or proposing a new feature, your contributions are welcome.

---

## Development Setup

Clone the repository:

```bash
git clone https://github.com/1divyanshdev/llm-reliability-engine.git
cd llm-reliability-engine
```

Install the package in editable mode:

```bash
pip install -e .
```

Install development dependencies:

```bash
pip install -e ".[dev]"
```

---

## Running Tests

Run the full test suite:

```bash
pytest
```

---

## Code Formatting

Format the project using Black:

```bash
black .
```

Check code quality with Ruff:

```bash
ruff check .
```

---

## Project Structure

```
src/
    llm_reliability_engine/

tests/

examples/

docs/

assets/
```

---

## Pull Requests

Before opening a pull request, please ensure that:

- All tests pass.
- New features include appropriate tests.
- Code is formatted with Black.
- Ruff reports no linting issues.
- Documentation is updated where necessary.

---

## Reporting Issues

If you discover a bug, please open a GitHub Issue with:

- A clear description of the problem.
- Steps to reproduce it.
- Expected behavior.
- Actual behavior.
- Python version.
- Package version.

---

## Feature Requests

Feature requests are welcome.

Please open an issue describing:

- The problem you're trying to solve.
- Your proposed solution.
- Alternative approaches you've considered.

---

## Code of Conduct

Please be respectful and constructive when interacting with the community.

We want this project to be welcoming to everyone.

---

Thank you for helping improve **LLM Reliability Engine**! 🚀