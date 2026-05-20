"""Data models for the multi-agent coding platform."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import uuid4


def _now():
    return datetime.now(timezone.utc)


def _uuid():
    return str(uuid4())


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    ERROR = "error"


@dataclass
class ToolCall:
    """Represents a tool call made by an agent."""
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    id: str = field(default_factory=_uuid)
    result: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "arguments": self.arguments,
            "result": self.result,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ToolCall":
        return cls(
            id=data.get("id", _uuid()),
            name=data["name"],
            arguments=data.get("arguments", {}),
            result=data.get("result"),
        )


@dataclass
class Message:
    """A message in a conversation."""
    role: str  # user, assistant, system, tool
    content: str
    id: str = field(default_factory=_uuid)
    agent_id: Optional[str] = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_result: Optional[str] = None
    timestamp: datetime = field(default_factory=_now)

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
        }
        if self.agent_id:
            d["agent_id"] = self.agent_id
        if self.tool_calls:
            d["tool_calls"] = [tc.to_dict() for tc in self.tool_calls]
        if self.tool_result is not None:
            d["tool_result"] = self.tool_result
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        tool_calls = []
        for tc in data.get("tool_calls", []):
            tool_calls.append(ToolCall.from_dict(tc))
        return cls(
            id=data.get("id", _uuid()),
            role=data["role"],
            content=data["content"],
            agent_id=data.get("agent_id"),
            tool_calls=tool_calls,
            tool_result=data.get("tool_result"),
            timestamp=datetime.fromisoformat(data["timestamp"]) if "timestamp" in data else _now(),
        )

    def to_api_message(self) -> dict:
        """Convert to OpenAI API message format."""
        msg: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.role == "assistant" and self.tool_calls:
            msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                }
                for tc in self.tool_calls
            ]
        if self.role == "tool" and self.tool_result is not None:
            msg["content"] = self.tool_result
            # tool_call_id from the first tool call if present
            if self.tool_calls:
                msg["tool_call_id"] = self.tool_calls[0].id
        return msg


@dataclass
class AgentConfig:
    """Configuration for an agent."""
    id: str
    name: str
    role: str
    icon: str = ""
    model: str = ""
    provider: str = ""
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    system_prompt: str = ""
    enabled: bool = True
    capabilities: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)  # Skill IDs to load as tools

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "icon": self.icon,
            "model": self.model,
            "provider": self.provider,
            "base_url": self.base_url,
            "api_key": self.api_key,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "system_prompt": self.system_prompt,
            "enabled": self.enabled,
            "capabilities": self.capabilities,
            "skills": self.skills,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AgentConfig":
        return cls(
            id=data["id"],
            name=data["name"],
            role=data.get("role", "worker"),
            icon=data.get("icon", ""),
            model=data.get("model", ""),
            provider=data.get("provider", ""),
            base_url=data.get("base_url", ""),
            api_key=data.get("api_key", ""),
            temperature=data.get("temperature", 0.7),
            max_tokens=data.get("max_tokens", 4096),
            system_prompt=data.get("system_prompt", ""),
            enabled=data.get("enabled", True),
            capabilities=data.get("capabilities", []),
            skills=data.get("skills", []),
        )


@dataclass
class Session:
    """A conversation session."""
    id: str = field(default_factory=_uuid)
    title: str = ""
    workspace_path: str = ""
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)
    messages: list[Message] = field(default_factory=list)
    active_agent: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "workspace_path": self.workspace_path,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "messages": [m.to_dict() for m in self.messages],
            "active_agent": self.active_agent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        messages = [Message.from_dict(m) for m in data.get("messages", [])]
        return cls(
            id=data.get("id", _uuid()),
            title=data.get("title", ""),
            workspace_path=data.get("workspace_path", ""),
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else _now(),
            updated_at=datetime.fromisoformat(data["updated_at"]) if "updated_at" in data else _now(),
            messages=messages,
            active_agent=data.get("active_agent"),
        )


@dataclass
class Task:
    """A task in the multi-agent pipeline."""
    title: str
    description: str
    assignee: str  # agent_id
    id: str = field(default_factory=_uuid)
    status: TaskStatus = TaskStatus.PENDING
    parent_ids: list[str] = field(default_factory=list)
    result: Optional[str] = None
    created_at: datetime = field(default_factory=_now)
    completed_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "assignee": self.assignee,
            "status": self.status.value,
            "parent_ids": self.parent_ids,
            "created_at": self.created_at.isoformat(),
        }
        if self.result is not None:
            d["result"] = self.result
        if self.completed_at:
            d["completed_at"] = self.completed_at.isoformat()
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            id=data.get("id", _uuid()),
            title=data["title"],
            description=data.get("description", ""),
            assignee=data["assignee"],
            status=TaskStatus(data.get("status", "pending")),
            parent_ids=data.get("parent_ids", []),
            result=data.get("result"),
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else _now(),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
        )


# Need json import for Message.to_api_message
import json
