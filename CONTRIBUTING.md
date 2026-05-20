# Contributing to AgentFlow

Thank you for your interest in contributing to AgentFlow! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [How to Contribute](#how-to-contribute)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Commit Convention](#commit-convention)

## Code of Conduct

This project follows our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## Getting Started

1. **Fork** the repository on GitHub
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/YOUR-USERNAME/agentflow.git
   cd agentflow
   ```
3. **Set up** the development environment (see below)
4. **Create a branch** for your changes:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install in editable mode with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests to verify setup
pytest
```

### Running the Web Server

```bash
# Start the server
agentflow run

# Or directly
python web/server.py
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=agentflow --cov-report=term-missing

# Run specific test file
pytest tests/test_models.py

# Run tests matching a pattern
pytest -k "test_parse"
```

### Code Quality

```bash
# Lint
ruff check agentflow/ tests/

# Format
ruff format agentflow/ tests/

# Type check
mypy agentflow/
```

## How to Contribute

### Reporting Bugs

- Use the [Bug Report template](.github/ISSUE_TEMPLATE/bug_report.md)
- Include steps to reproduce, expected behavior, and actual behavior
- Include your Python version and OS

### Suggesting Features

- Use the [Feature Request template](.github/ISSUE_TEMPLATE/feature_request.md)
- Explain the use case and why it would be valuable

### Contributing Code

1. **Agents** — Create new Agent definitions (Agent.md)
2. **Skills** — Build reusable skill packages
3. **Workflows** — Design workflow patterns
4. **Core** — Improve the engine, CLI, or web UI
5. **Tests** — Increase test coverage
6. **Docs** — Improve documentation

### Contributing a Skill

1. Create your skill:
   ```bash
   agentflow skill create my_skill
   ```
2. Edit `skills/my_skill/skill.json` and add tool scripts
3. Test locally:
   ```bash
   agentflow skill install ./skills/my_skill --agent coder
   agentflow skill run my_skill my_tool --args '{"key": "value"}'
   ```
4. Submit a PR

### Contributing an Agent

1. Create your agent:
   ```bash
   agentflow agent create my_agent --role worker --icon "🔧"
   ```
2. Edit `agents/my_agent/Agent.md` with the agent's persona, model, and skills
3. Test via the web UI or CLI
4. Submit a PR

## Pull Request Process

1. **Update documentation** if your change affects the public API
2. **Add tests** for new functionality
3. **Ensure all tests pass**: `pytest`
4. **Ensure code quality**: `ruff check . && mypy agentflow/`
5. **Update CHANGELOG.md** with your changes under the `[Unreleased]` section
6. **Open a PR** with a clear title and description
7. **Wait for review** — maintainers will review within a few days

### PR Title Convention

Use the same format as commit messages:

```
feat: add parallel workflow execution
fix: handle empty Agent.md gracefully
docs: update skill development guide
test: add tests for PackageManager
```

## Coding Standards

- **Python 3.10+** — use modern syntax (match/case, `X | Y` unions, etc.)
- **Type hints** — add type annotations to public functions
- **Docstrings** — document public classes and functions
- **No third-party deps** in core — stdlib only (PyYAML is optional)
- **Logging** — use `logging` module, not `print()`
- **Line length** — 100 characters max (enforced by ruff)

## Commit Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>: <description>

[optional body]

[optional footer]
```

Types:
- `feat:` — New feature
- `fix:` — Bug fix
- `docs:` — Documentation
- `test:` — Tests
- `refactor:` — Code refactoring
- `perf:` — Performance improvement
- `chore:` — Maintenance tasks
- `ci:` — CI/CD changes

Examples:
```
feat: add debate workflow pattern
fix: parse Agent.md with Windows line endings
docs: add quickstart guide
test: cover PackageManager edge cases
```

## Questions?

- Open a [Discussion](https://github.com/your-username/agentflow/discussions) for general questions
- Open an [Issue](https://github.com/your-username/agentflow/issues) for bugs/features

Thank you for contributing! 🎉
