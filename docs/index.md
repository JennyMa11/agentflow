# AgentFlow

> Modular multi-agent collaboration platform

AgentFlow lets you define AI agents as directories, extend them with skills, and orchestrate them through YAML workflows.

## Key Concepts

| Concept | What it is | Analogy |
|---------|-----------|---------|
| **Agent** | Directory + `Agent.md` | A person with a resume, skills, and tools |
| **Skill** | Directory + `skill.json` + scripts | An installable skill pack |
| **Workflow** | YAML file | A workflow diagram (who does what) |

## Quick Example

```bash
# Install
pip install -e .

# Start the web UI
agentflow run

# Or use the CLI
agentflow agent list
agentflow workflow run default_pipeline -d "Build a REST API"
```

## Architecture

```
User Request
     │
     ▼
┌─────────┐   decompose   ┌─────────┐   implement   ┌─────────┐
│  Brain  │ ──────────────>│  Coder  │ ─────────────>│ Tester  │
│ (plan)  │                │ (build) │               │ (verify)│
└─────────┘                └─────────┘               └─────────┘
```

## Links

- [GitHub](https://github.com/your-username/agentflow)
- [Getting Started](getting-started/installation.md)
- [Contributing](development/contributing.md)
