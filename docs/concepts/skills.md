# Skills

Skills are installable packages that extend agent capabilities with custom tools.

## Skill structure

```
skills/my_skill/
├── skill.json          # Metadata and tool definitions
├── README.md           # Documentation (optional)
├── tools/              # Tool scripts
│   ├── analyze.py
│   └── report.py
└── tests/              # Skill tests (optional)
    └── test_analyze.py
```

## skill.json format

```json
{
  "id": "code_review",
  "name": "Code Review",
  "version": "1.2.0",
  "description": "Automated code quality analysis",
  "author": "agentflow-team",
  "license": "MIT",
  "category": "quality",
  "icon": "🔍",
  "tools": [
    {
      "name": "analyze_code",
      "description": "Analyze code quality",
      "script": "tools/analyze.py",
      "parameters": {
        "type": "object",
        "properties": {
          "file_path": {"type": "string"}
        },
        "required": ["file_path"]
      }
    }
  ],
  "dependencies": {},
  "compatibility": {"agentflow": ">=0.1.0"}
}
```

## Installing skills

```bash
# From local directory
agentflow skill install ./my_skill/

# From URL (zip)
agentflow skill install https://example.com/skill.zip

# From Git
agentflow skill install github:agentflow-skills/tdd

# From npm
agentflow skill install @agentflow/code_review

# Install to specific agent
agentflow skill install ./skills/tdd --agent coder
```

## Creating a skill

```bash
# Create template
agentflow skill create my_skill

# Edit skill.json and add tools
vim skills/my_skill/skill.json

# Test
agentflow skill run my_skill my_tool --args '{"file_path": "main.py"}'
```

## How skills become tools

When an agent runs, its assigned skills are loaded and converted to OpenAI function-calling format. The LLM can then call these tools during its reasoning loop.
