"""AgentFlow — Multi-agent coding platform."""

import importlib.metadata
from pathlib import Path

try:
    __version__ = importlib.metadata.version("agentflow")
except importlib.metadata.PackageNotFoundError:
    # Fallback: read from VERSION file during development
    _version_file = Path(__file__).parent.parent / "VERSION"
    if _version_file.exists():
        __version__ = _version_file.read_text(encoding="utf-8").strip()
    else:
        __version__ = "0.0.0-dev"

from agentflow.config import AgentFlowConfig, get_config, load_config
from agentflow.models import AgentConfig, Message, Session, Task, TaskStatus, ToolCall
from agentflow.workspace import Workspace
from agentflow.agent import AgentRuntime
from agentflow.session import SessionManager
from agentflow.pipeline import PipelineEngine

__all__ = [
    "__version__",
    "AgentConfig",
    "AgentFlowConfig",
    "AgentRuntime",
    "get_config",
    "load_config",
    "Message",
    "PipelineEngine",
    "Session",
    "SessionManager",
    "Task",
    "TaskStatus",
    "ToolCall",
    "Workspace",
]
