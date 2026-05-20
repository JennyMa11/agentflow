# API Reference

## Web API

AgentFlow exposes a REST API with SSE streaming.

### GET /api/agents

Get all agent configurations.

**Response**: JSON object mapping agent IDs to configs.

### GET /api/skills

List installed skills.

**Response**: JSON array of skill metadata.

### GET /api/workflows

List workflow patterns.

**Response**: JSON object with patterns array.

### POST /api/chat

Send a chat message. Returns SSE stream.

**Request body**:
```json
{
  "session_id": "optional-session-id",
  "content": "Your message",
  "agent_id": "optional-agent-id",
  "workspace_path": "/path/to/workspace"
}
```

**SSE events**:
- `{"type": "delta", "content": "..."}` — text chunk
- `{"type": "tool_call", "name": "...", "arguments": {...}}` — tool call
- `{"type": "tool_result", "name": "...", "result": "..."}` — tool result
- `{"type": "done", "message": {...}}` — complete
- `{"type": "error", "message": "..."}` — error

### POST /api/pipeline/start

Start a multi-agent pipeline.

**Request body**:
```json
{
  "project_id": "my-project",
  "description": "Build a REST API",
  "pattern": "pipeline",
  "lang": "zh"
}
```

### POST /api/skills/import

Import a skill.

### POST /api/workspace/read

Read a file from workspace.

### POST /api/workspace/write

Write a file to workspace.

### POST /api/workspace/command

Run a shell command in workspace.
