# Quick Start

## 1. Set up your API key

AgentFlow uses OpenAI-compatible APIs. Set your key:

```bash
export OPENAI_API_KEY=sk-...
# Or for Xiaomi MiMo:
export XIAOMI_API_KEY=your-key
```

## 2. Start the web server

```bash
agentflow run
```

Open http://localhost:8765 in your browser.

## 3. Chat with an agent

In the web UI, type a message. The Brain agent will respond and can delegate to other agents.

## 4. Run a pipeline from CLI

```bash
# List available workflows
agentflow workflow list

# Run the default pipeline
agentflow workflow run default_pipeline -d "Implement a calculator with add, subtract, multiply, divide"
```

## 5. Create your own agent

```bash
# Create a new agent
agentflow agent create analyst --role worker --icon "📊"

# Edit its persona
vim agents/analyst/Agent.md

# Verify
agentflow agent info analyst
```

## 6. Install a skill

```bash
# List available skills
agentflow skill list

# Create a new skill
agentflow skill create my_analyzer

# Install it to an agent
agentflow skill install ./skills/my_analyzer --agent analyst
```

## 7. Use configuration

Create `agentflow.yaml` in your project root:

```yaml
default_provider: xiaomi
default_model: mimo-v2.5-pro
server:
  port: 9000
```

Or use environment variables:

```bash
export AGENTFLOW_PORT=9000
export AGENTFLOW_DEFAULT_MODEL=mimo-v2.5-pro
```
