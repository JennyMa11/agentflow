# Config Reference

## All configuration keys

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `agents_dir` | string | `./agents` | Agent definitions directory |
| `skills_dir` | string | `./skills` | Skill packages directory |
| `workflows_dir` | string | `./workflows` | Workflow definitions directory |
| `workspace_dir` | string | `./workspace` | Default workspace directory |
| `cache_dir` | string | `./packages/cache` | Package cache directory |
| `default_provider` | string | `openai` | Default LLM provider |
| `default_model` | string | `gpt-4` | Default model name |
| `default_temperature` | float | `0.7` | Default temperature |
| `default_max_tokens` | int | `4096` | Default max tokens |
| `server.host` | string | `0.0.0.0` | Server bind host |
| `server.port` | int | `8765` | Server bind port |
| `logging.level` | string | `INFO` | Log level |
| `api_keys` | dict | `{}` | Provider API keys |

## Environment variables

| Env var | Config key |
|---------|-----------|
| `AGENTFLOW_AGENTS_DIR` | `agents_dir` |
| `AGENTFLOW_SKILLS_DIR` | `skills_dir` |
| `AGENTFLOW_WORKFLOWS_DIR` | `workflows_dir` |
| `AGENTFLOW_WORKSPACE_DIR` | `workspace_dir` |
| `AGENTFLOW_DEFAULT_PROVIDER` | `default_provider` |
| `AGENTFLOW_DEFAULT_MODEL` | `default_model` |
| `AGENTFLOW_LOG_LEVEL` | `logging.level` |
| `AGENTFLOW_HOST` | `server.host` |
| `AGENTFLOW_PORT` | `server.port` |
| `OPENAI_API_KEY` | `api_keys.openai` |

## Example config

```yaml
# agentflow.yaml
default_provider: xiaomi
default_model: mimo-v2.5-pro
default_temperature: 0.3

server:
  host: 127.0.0.1
  port: 9000

logging:
  level: DEBUG

api_keys:
  xiaomi: your-key-here
```
