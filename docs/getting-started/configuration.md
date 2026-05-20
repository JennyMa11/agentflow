# Configuration

AgentFlow loads configuration from multiple sources with clear priority:

1. **Environment variables** (highest priority)
2. **Project config**: `./agentflow.yaml`
3. **User config**: `~/.agentflow/config.yaml`
4. **Built-in defaults** (lowest priority)

## Config file format

```yaml
# agentflow.yaml

# Directories
agents_dir: ./agents
skills_dir: ./skills
workflows_dir: ./workflows
workspace_dir: ./workspace
cache_dir: ./packages/cache

# Default model settings
default_provider: openai
default_model: gpt-4
default_temperature: 0.7
default_max_tokens: 4096

# Web server
server:
  host: 0.0.0.0
  port: 8765

# Logging
logging:
  level: INFO

# API keys (prefer env vars for security)
api_keys:
  openai: sk-...
  xiaomi: your-key
```

## Environment variables

| Variable | Config key | Example |
|----------|-----------|---------|
| `AGENTFLOW_PORT` | `server.port` | `9000` |
| `AGENTFLOW_HOST` | `server.host` | `127.0.0.1` |
| `AGENTFLOW_LOG_LEVEL` | `logging.level` | `DEBUG` |
| `AGENTFLOW_DEFAULT_PROVIDER` | `default_provider` | `xiaomi` |
| `AGENTFLOW_DEFAULT_MODEL` | `default_model` | `mimo-v2.5-pro` |
| `AGENTFLOW_AGENTS_DIR` | `agents_dir` | `./my_agents` |
| `AGENTFLOW_SKILLS_DIR` | `skills_dir` | `./my_skills` |
| `OPENAI_API_KEY` | `api_keys.openai` | `sk-...` |

## API key resolution

AgentFlow resolves API keys in this order:

1. `AGENTFLOW_API_KEY_<PROVIDER>` env var
2. `<PROVIDER>_API_KEY` env var
3. `api_keys.<provider>` in config file
