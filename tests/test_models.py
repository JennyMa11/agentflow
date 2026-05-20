"""Tests for agentflow.models — data classes and serialization."""

import json

from agentflow.models import (
    AgentConfig,
    Message,
    Session,
    Task,
    TaskStatus,
    ToolCall,
)


class TestMessage:
    def test_create_basic_message(self):
        msg = Message(role="user", content="hello")
        assert msg.role == "user"
        assert msg.content == "hello"
        assert msg.tool_calls == []

    def test_message_to_dict(self):
        msg = Message(role="assistant", content="hi", agent_id="brain")
        d = msg.to_dict()
        assert d["role"] == "assistant"
        assert d["content"] == "hi"
        assert d["agent_id"] == "brain"

    def test_message_roundtrip(self):
        original = Message(role="user", content="test message")
        d = original.to_dict()
        restored = Message.from_dict(d)
        assert restored.role == original.role
        assert restored.content == original.content

    def test_message_with_tool_calls(self):
        tc = ToolCall(id="tc1", name="read_file", arguments={"path": "main.py"})
        msg = Message(role="assistant", content="", tool_calls=[tc])
        d = msg.to_dict()
        assert len(d["tool_calls"]) == 1
        assert d["tool_calls"][0]["name"] == "read_file"

    def test_to_api_message_basic(self):
        msg = Message(role="user", content="hello")
        api = msg.to_api_message()
        assert api == {"role": "user", "content": "hello"}

    def test_to_api_message_tool_result(self):
        tc = ToolCall(id="tc1", name="read_file", arguments={"path": "x.py"})
        msg = Message(role="tool", content="file content", tool_calls=[tc])
        msg.tool_result = "file content"  # tool messages use tool_result field
        api = msg.to_api_message()
        assert api["role"] == "tool"
        assert api["tool_call_id"] == "tc1"
        assert api["content"] == "file content"

    def test_to_api_message_assistant_with_tools(self):
        tc = ToolCall(id="tc1", name="read_file", arguments={"path": "main.py"})
        msg = Message(role="assistant", content="Let me read that.", tool_calls=[tc])
        api = msg.to_api_message()
        assert api["role"] == "assistant"
        assert len(api["tool_calls"]) == 1
        assert api["tool_calls"][0]["id"] == "tc1"


class TestToolCall:
    def test_create_tool_call(self):
        tc = ToolCall(id="123", name="search", arguments={"q": "test"})
        assert tc.id == "123"
        assert tc.name == "search"
        assert tc.arguments == {"q": "test"}
        assert tc.result is None

    def test_tool_call_to_dict(self):
        tc = ToolCall(id="1", name="run", arguments={"cmd": "ls"})
        tc.result = '{"files": []}'
        d = tc.to_dict()
        assert d["id"] == "1"
        assert d["result"] == '{"files": []}'


class TestTask:
    def test_create_task(self):
        task = Task(title="Fix bug", description="Fix the login bug", assignee="coder")
        assert task.title == "Fix bug"
        assert task.assignee == "coder"
        assert task.status == TaskStatus.PENDING

    def test_task_to_dict(self):
        task = Task(title="Test", description="desc", assignee="tester")
        d = task.to_dict()
        assert d["title"] == "Test"
        assert d["status"] == "pending"

    def test_task_roundtrip(self):
        original = Task(title="Build", description="Build the app", assignee="coder")
        original.status = TaskStatus.DONE
        original.result = "Built successfully"
        d = original.to_dict()
        restored = Task.from_dict(d)
        assert restored.title == original.title
        assert restored.status == TaskStatus.DONE
        assert restored.result == "Built successfully"


class TestSession:
    def test_create_session(self):
        session = Session(title="Test Session")
        assert session.title == "Test Session"
        assert session.messages == []
        assert session.id  # auto-generated

    def test_session_roundtrip(self):
        session = Session(title="Roundtrip", workspace_path="/tmp/test")
        session.messages.append(Message(role="user", content="hello"))
        d = session.to_dict()
        restored = Session.from_dict(d)
        assert restored.title == "Roundtrip"
        assert len(restored.messages) == 1
        assert restored.messages[0].content == "hello"


class TestAgentConfig:
    def test_from_dict_minimal(self):
        data = {
            "id": "test",
            "name": "Test Agent",
            "model": "gpt-4",
        }
        config = AgentConfig.from_dict(data)
        assert config.id == "test"
        assert config.name == "Test Agent"
        assert config.model == "gpt-4"
        assert config.temperature == 0.7  # default

    def test_from_dict_full(self):
        data = {
            "id": "coder",
            "name": "Coder",
            "role": "worker",
            "icon": "💻",
            "model": "mimo-v2.5-pro",
            "provider": "xiaomi",
            "base_url": "https://api.example.com",
            "api_key": "sk-test",
            "temperature": 0.3,
            "max_tokens": 8192,
            "system_prompt": "You are a coder.",
            "skills": ["tdd", "refactor"],
        }
        config = AgentConfig.from_dict(data)
        assert config.temperature == 0.3
        assert config.max_tokens == 8192
        assert "tdd" in config.skills


class TestTaskStatus:
    def test_values(self):
        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.RUNNING.value == "running"
        assert TaskStatus.DONE.value == "done"
        assert TaskStatus.ERROR.value == "error"
