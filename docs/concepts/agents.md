# Agents

An Agent in AgentFlow is a directory containing an `Agent.md` file that defines the agent's identity, capabilities, and relationships.

## Agent.md structure

```markdown
# Agent: Coder

## Identity
- id: coder
- name: Code Artisan
- icon: 💻
- role: worker
- version: 1.0.0

## Model
- provider: openai
- model: gpt-4
- temperature: 0.3
- max_tokens: 8192

## System Prompt

You are Coder, a senior software engineer.
Write clean, well-documented code with type hints.

## Skills
- tdd
- refactor

## Collaboration

### Can Call
- tester: "After writing code, ask Tester to test"
- reviewer: "After writing code, ask Reviewer to review"

### Can Be Called By
- brain: "Brain assigns coding tasks to me"

### Data Flow
- input: task_description (from brain)
- output: code_result (to tester, reviewer)
```

## Agent roles

| Role | Description |
|------|-------------|
| `orchestrator` | Plans, decomposes, and coordinates tasks |
| `worker` | Executes specific tasks |

## Built-in agents

- **Brain** — Task planning and decomposition
- **Coder** — Code implementation
- **Tester** — Test writing and execution
- **Reviewer** — Code review and quality checks
- **Debater** — Multi-perspective analysis
- **Researcher** — Technical research

## Creating an agent

```bash
# Via CLI
agentflow agent create my_agent --role worker --icon "🔧"

# Or manually
mkdir agents/my_agent
# Create agents/my_agent/Agent.md
```

## Agent runtime

When an agent runs, it:

1. Loads its `Agent.md` configuration
2. Loads assigned skills as tools
3. Calls the LLM with system prompt + tools
4. Handles tool-call loops (up to 10 iterations)
5. Returns the final response
