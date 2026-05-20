# CLI Reference

## Global options

```
agentflow [-h] [-v] {agent,skill,workflow,init,run} ...
```

| Option | Description |
|--------|-------------|
| `-v, --verbose` | Enable verbose logging |
| `-h, --help` | Show help |

## agent

### agentflow agent list

List all configured agents.

### agentflow agent info \<name\>

Show detailed information about an agent.

### agentflow agent create \<name\>

Create a new agent.

| Option | Description | Default |
|--------|-------------|---------|
| `--display-name, -n` | Display name | Auto from ID |
| `--role, -r` | Role (orchestrator/worker) | worker |
| `--icon, -i` | Icon emoji | 🤖 |

### agentflow agent link \<from\> \<to\>

Create a collaboration link between agents.

| Option | Description |
|--------|-------------|
| `--description, -d` | Link description |

## skill

### agentflow skill list

List installed skills.

### agentflow skill install \<source\>

Install a skill from path, URL, Git, or npm.

| Option | Description |
|--------|-------------|
| `--agent, -a` | Install to specific agent |
| `--version, -V` | Version to install |
| `--force, -f` | Force overwrite |

### agentflow skill uninstall \<name\>

Uninstall a skill.

| Option | Description |
|--------|-------------|
| `-y, --yes` | Skip confirmation |

### agentflow skill create \<name\>

Create a skill template.

### agentflow skill run \<id\> \<tool\>

Run a skill tool directly.

| Option | Description |
|--------|-------------|
| `--args, -a` | Arguments (JSON or key=value) |
| `--workspace, -w` | Workspace path |

## workflow

### agentflow workflow list

List available workflows.

### agentflow workflow run \<name\>

Run a workflow.

| Option | Description |
|--------|-------------|
| `--description, -d` | Task description |
| `--workspace, -w` | Workspace path |

## Other

### agentflow init

Initialize project directory structure.

### agentflow run

Start the web server.

| Option | Description | Default |
|--------|-------------|---------|
| `--port` | Server port | 8765 |
| `--host` | Server host | 0.0.0.0 |
