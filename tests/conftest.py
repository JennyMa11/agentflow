"""Shared fixtures for AgentFlow tests."""

import json
import shutil
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def tmp_dir(tmp_path):
    """Provide a temporary directory that is cleaned up after the test."""
    return tmp_path


@pytest.fixture
def sample_agents_dir(tmp_dir):
    """Create a temporary agents directory with a sample agent."""
    agents_dir = tmp_dir / "agents"
    agents_dir.mkdir()

    brain_dir = agents_dir / "brain"
    brain_dir.mkdir()

    agent_md = brain_dir / "Agent.md"
    agent_md.write_text(
        """# Agent: Brain

## Identity
- id: brain
- name: 大脑
- icon: 🧠
- role: orchestrator
- version: 1.0.0

## Model
- provider: openai
- model: gpt-4
- temperature: 0.7
- max_tokens: 4096
- base_url: https://api.openai.com/v1
- api_key: test-key

## System Prompt

You are Brain, the orchestrator agent. Decompose tasks and assign them.

## Skills
- code_review
- tdd

## Collaboration

### Can Call
- coder: "分配编码任务"
- tester: "分配测试任务"

### Can Be Called By
- user: "用户直接对话"

### Data Flow
- input: user_message
- output: task_list
""",
        encoding="utf-8",
    )

    coder_dir = agents_dir / "coder"
    coder_dir.mkdir()
    coder_md = coder_dir / "Agent.md"
    coder_md.write_text(
        """# Agent: Coder

## Identity
- id: coder
- name: 代码工匠
- icon: 💻
- role: worker

## Model
- provider: openai
- model: gpt-4
- temperature: 0.3

## System Prompt

You are Coder, a senior developer.

## Skills
- tdd

## Collaboration

### Can Be Called By
- brain: "Brain分配编码任务"
""",
        encoding="utf-8",
    )

    return agents_dir


@pytest.fixture
def sample_skills_dir(tmp_dir):
    """Create a temporary skills directory with a sample skill."""
    skills_dir = tmp_dir / "skills"
    skills_dir.mkdir()

    skill_dir = skills_dir / "code_review"
    skill_dir.mkdir()

    skill_json = {
        "id": "code_review",
        "name": "Code Review",
        "version": "1.0.0",
        "description": "Automated code quality analysis",
        "icon": "🔍",
        "category": "quality",
        "tools": [
            {
                "name": "analyze_code",
                "description": "Analyze code quality",
                "script": "tools/analyze.py",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string"},
                    },
                    "required": ["file_path"],
                },
            }
        ],
    }

    (skill_dir / "skill.json").write_text(
        json.dumps(skill_json, indent=2), encoding="utf-8"
    )

    tools_dir = skill_dir / "tools"
    tools_dir.mkdir()
    (tools_dir / "analyze.py").write_text(
        '"""Analyze code quality."""\ndef run(args):\n    return {"score": 95}\n',
        encoding="utf-8",
    )

    return skills_dir


@pytest.fixture
def sample_workspace(tmp_dir):
    """Create a temporary workspace directory with sample files."""
    ws_dir = tmp_dir / "workspace"
    ws_dir.mkdir()

    (ws_dir / "main.py").write_text(
        'def hello():\n    return "world"\n\nif __name__ == "__main__":\n    print(hello())\n',
        encoding="utf-8",
    )

    (ws_dir / "README.md").write_text(
        "# Test Project\n\nA sample project.\n",
        encoding="utf-8",
    )

    sub_dir = ws_dir / "src"
    sub_dir.mkdir()
    (sub_dir / "utils.py").write_text(
        "def add(a, b):\n    return a + b\n",
        encoding="utf-8",
    )

    return ws_dir
