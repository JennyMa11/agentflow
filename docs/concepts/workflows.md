# Workflows

Workflows define multi-agent collaboration patterns using YAML.

## Workflow format

```yaml
name: Code Review Pipeline
description: Code -> Test -> Review -> Fix

agents: [brain, coder, tester, reviewer]

steps:
  - id: plan
    agent: brain
    action: decompose
    output: tasks

  - id: implement
    agent: coder
    action: execute
    input: tasks
    output: code

  - id: test
    agent: tester
    action: execute
    input: code
    output: test_result

  - id: review
    agent: reviewer
    action: execute
    input: [code, test_result]
    output: review_result

  - id: fix
    agent: coder
    action: fix
    input: review_result
    condition: "review_result.has_issues"
    goto: test
```

## Built-in patterns

| Pattern | Description |
|---------|-------------|
| `pipeline` | Brain -> Coder -> Tester (sequential) |
| `hierarchical` | Brain splits -> parallel workers -> aggregate |
| `debate` | Multiple agents analyze from different perspectives |
| `reflection` | Code -> Review -> Fix loop (max 3 iterations) |

## Running workflows

```bash
# List workflows
agentflow workflow list

# Run a workflow
agentflow workflow run default_pipeline -d "Implement a REST API"

# Run a built-in pattern
agentflow workflow run default_pipeline -d "Build a calculator" --workspace ./my_project
```

## Conditions

Workflow steps support conditions:

```yaml
- id: fix
  agent: coder
  condition: "result.has_issues"
  goto: test
```

Supported conditions:

- `true` / `false` — always/never execute
- `result.has_issues` — checks if result mentions issues/errors
- `result.approved` — checks for LGTM/approved/通过
- `result.contains(keyword)` — checks for specific text
- `!result.has_issues` — negation
