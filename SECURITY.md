# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability in AgentFlow, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

Instead, please email the maintainers directly or use GitHub's private vulnerability reporting feature:

1. Go to the repository's **Security** tab
2. Click **"Report a vulnerability"**
3. Fill in the details

### What to include

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### Response timeline

- **Acknowledgment**: within 48 hours
- **Initial assessment**: within 1 week
- **Fix or mitigation**: depends on severity, typically within 2 weeks

## Security Considerations

AgentFlow executes shell commands and file operations on behalf of agents. Be aware of:

- **Shell injection** — `run_command` tool executes arbitrary commands in the workspace
- **File access** — agents can read/write files within the workspace directory
- **API keys** — stored in Agent.md files; keep these files out of version control
- **Skill scripts** — third-party skills execute arbitrary Python code

### Best practices

- Run AgentFlow in isolated environments (containers, VMs)
- Restrict workspace directories to project-specific paths
- Review third-party skill scripts before installation
- Use environment variables for API keys instead of hardcoding
- Keep dependencies updated
