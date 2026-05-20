# Testing

## Running tests

```bash
# All tests
pytest

# With coverage
pytest --cov=agentflow --cov-report=term-missing

# Specific file
pytest tests/test_models.py

# By pattern
pytest -k "test_agent"

# Verbose
pytest -v
```

## Test structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_agent_loader.py     # Agent.md parsing (12 tests)
├── test_cli.py              # CLI parsing and execution (16 tests)
├── test_models.py           # Data models (17 tests)
├── test_session.py          # Session persistence (10 tests)
├── test_skill_loader.py     # Skill loading (10 tests)
└── test_workspace.py        # File operations (13 tests)
```

## Writing tests

Use pytest fixtures from `conftest.py`:

```python
def test_my_feature(sample_agents_dir, sample_workspace):
    loader = AgentLoader(str(sample_agents_dir))
    config = loader.load("brain")
    assert config is not None
```

Available fixtures:
- `tmp_dir` — temporary directory
- `sample_agents_dir` — agents directory with brain + coder
- `sample_skills_dir` — skills directory with code_review
- `sample_workspace` — workspace with sample files

## Coverage target

Current: ~50% (78 tests)

Target: 70%+

Areas needing more tests:
- `pipeline.py` — multi-agent orchestration
- `workflow_engine.py` — workflow execution
- `config.py` — configuration loading
- `agent.py` — LLM API calls (mock)
