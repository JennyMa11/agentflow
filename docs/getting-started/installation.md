# Installation

## From source

```bash
git clone https://github.com/your-username/agentflow.git
cd agentflow
pip install -e .
```

## With dev dependencies

```bash
pip install -e ".[dev]"
```

## With Docker

```bash
git clone https://github.com/your-username/agentflow.git
cd agentflow
docker compose up
```

## Verify installation

```bash
agentflow --help
```

You should see:

```
usage: agentflow [-h] [-v] {agent,skill,workflow,init,run} ...
```

## Requirements

- Python 3.10+
- No mandatory third-party dependencies (stdlib only for core)
- An OpenAI-compatible API key for LLM calls
