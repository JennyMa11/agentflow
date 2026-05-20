# Examples

This directory contains example projects and configurations for AgentFlow.

## Available examples

- **custom_agent/** — Create a custom agent with specialized skills
- **custom_workflow/** — Define and run a custom workflow
- **custom_skill/** — Build a reusable skill package

## Running examples

```bash
# Custom agent example
cd examples/custom_agent
agentflow agent create data_analyst -n "Data Analyst" -r worker -i "📊"
# Edit the generated Agent.md with the content from this example

# Custom workflow example
cp examples/custom_workflow/research_flow.yaml workflows/
agentflow workflow run research_flow -d "Research the best Python web frameworks"
```
