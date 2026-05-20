"""Agent runtime — call LLM APIs and handle tool loops."""

import json
import logging
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any, Generator, Optional

from agentflow.models import AgentConfig, Message, ToolCall
from agentflow.workspace import Workspace
from agentflow.skill_loader import load_skill_tools, get_skill_loader

logger = logging.getLogger("agentflow.agent")


# Built-in tool definitions for the OpenAI function-calling format
BUILTIN_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the content of a file in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace root"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file. Creates parent directories as needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace root"},
                    "content": {"type": "string", "description": "Content to write to the file"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Find and replace a unique string in a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace root"},
                    "old_string": {"type": "string", "description": "The exact string to find"},
                    "new_string": {"type": "string", "description": "The replacement string"}
                },
                "required": ["path", "old_string", "new_string"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in the workspace matching a glob pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Glob pattern (default: '*')", "default": "*"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a regex pattern across files in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to search for"},
                    "file_glob": {"type": "string", "description": "File glob filter (default: '*')", "default": "*"}
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cmd": {"type": "string", "description": "Shell command to execute"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds (default: 30)", "default": 30}
                },
                "required": ["cmd"]
            }
        }
    },
]


def execute_tool(name: str, arguments: dict, workspace: Workspace,
                 skill_tools: Optional[list[dict]] = None) -> str:
    """Execute a built-in or skill tool and return the result as a string."""
    try:
        # Built-in tools
        if name == "read_file":
            return workspace.read_file(arguments["path"])
        elif name == "write_file":
            r = workspace.write_file(arguments["path"], arguments["content"])
            return json.dumps(r)
        elif name == "edit_file":
            r = workspace.edit_file(arguments["path"], arguments["old_string"], arguments["new_string"])
            return json.dumps(r)
        elif name == "list_files":
            r = workspace.list_files(arguments.get("pattern", "*"))
            return json.dumps(r, indent=2)
        elif name == "search_files":
            r = workspace.search_files(arguments["pattern"], arguments.get("file_glob", "*"))
            return json.dumps(r, indent=2)
        elif name == "run_command":
            r = workspace.run_command(arguments["cmd"], arguments.get("timeout", 30))
            return json.dumps(r, indent=2)
        # Skill tools — delegate to skill tool executor
        elif skill_tools and any(t["function"]["name"] == name for t in skill_tools):
            return _execute_skill_tool(name, arguments, workspace)
        else:
            return json.dumps({"error": f"Unknown tool: {name}"})
    except Exception as e:
        return json.dumps({"error": f"{type(e).__name__}: {e}"})


def _execute_skill_tool(name: str, arguments: dict, workspace: Workspace) -> str:
    """Execute a skill-provided tool by finding and running its script.

    Searches loaded skill tools for a matching name, then executes the
    associated Python script in a subprocess.
    """
    import importlib.util
    import subprocess

    # Try to find the skill tool script via skill_loader
    try:
        from agentflow.skill_loader import get_skill_loader
        loader = get_skill_loader()
        # Search all skills for a tool with this name
        config = loader._load_skills_config()
        for skill in config.get("skills", []):
            for tool_def in skill.get("tools", []):
                if tool_def.get("name") == name:
                    script_path = tool_def.get("script", "")
                    if script_path:
                        # Resolve relative to the skill directory
                        skill_path = Path(skill.get("path", ""))
                        full_script = skill_path / script_path
                        if full_script.exists():
                            return _run_skill_script(full_script, arguments, workspace)
    except Exception as e:
        logger.debug("Skill loader lookup failed: %s", e)

    # Fallback: try to find in global skills directory
    skills_dir = Path(__file__).parent.parent / "skills"
    for skill_dir in skills_dir.iterdir():
        if not skill_dir.is_dir():
            continue
        skill_json = skill_dir / "skill.json"
        if not skill_json.exists():
            continue
        try:
            data = json.loads(skill_json.read_text(encoding="utf-8"))
            for tool_def in data.get("tools", []):
                if tool_def.get("name") == name:
                    script_path = tool_def.get("script", "")
                    if script_path:
                        full_script = skill_dir / script_path
                        if full_script.exists():
                            return _run_skill_script(full_script, arguments, workspace)
        except (json.JSONDecodeError, KeyError):
            continue

    return json.dumps({"error": f"Skill tool '{name}' not found"})


def _run_skill_script(script_path: Path, arguments: dict, workspace: Workspace) -> str:
    """Run a skill tool script as a subprocess."""
    import subprocess

    try:
        result = subprocess.run(
            ["python3", str(script_path)],
            input=json.dumps(arguments),
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(workspace.root_path),
        )
        if result.returncode == 0:
            return result.stdout.strip() or json.dumps({"status": "ok"})
        else:
            return json.dumps({
                "error": f"Script exited with code {result.returncode}",
                "stderr": result.stderr.strip(),
            })
    except subprocess.TimeoutExpired:
        return json.dumps({"error": f"Script timed out after 60s"})
    except Exception as e:
        return json.dumps({"error": f"Failed to run script: {e}"})


class AgentRuntime:
    """Calls an LLM via OpenAI-compatible API and handles tool loops."""

    def __init__(self, config: AgentConfig, workspace: Optional[Workspace] = None,
                 skill_tools: Optional[list[dict]] = None):
        """Initialize the agent runtime.
        
        Args:
            config: Agent configuration
            workspace: Optional workspace for file operations
            skill_tools: Optional list of skill-provided tools in OpenAI format.
                        If None and config has skills, they will be loaded automatically.
        """
        self.config = config
        self.workspace = workspace
        
        # Load skill tools from config if not provided
        if skill_tools is None and config.skills:
            self.skill_tools = load_skill_tools(config.skills)
        else:
            self.skill_tools = skill_tools or []
        
        # Combine built-in tools with skill tools
        self.all_tools = BUILTIN_TOOLS + self.skill_tools

    def _call_api(self, messages: list[dict], tools: Optional[list] = None,
                  stream: bool = False) -> Any:
        """Make a raw API call to the LLM provider."""
        body: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": stream,
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"

        data = json.dumps(body).encode("utf-8")
        url = f"{self.config.base_url.rstrip('/')}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        resp = urllib.request.urlopen(req, timeout=120)
        if stream:
            return resp  # Return the raw response for streaming
        return json.loads(resp.read().decode("utf-8"))

    def _build_messages(self, messages: list[Message]) -> list[dict]:
        """Convert Message objects to API format, prepending system prompt."""
        api_msgs = []
        if self.config.system_prompt:
            # Enhance system prompt with skill information
            system_prompt = self.config.system_prompt
            if self.skill_tools:
                loader = get_skill_loader()
                skill_desc = loader.get_skill_description_for_prompt(self.config.skills)
                if skill_desc:
                    system_prompt += "\n\n" + skill_desc
            api_msgs.append({"role": "system", "content": system_prompt})
        for msg in messages:
            api_msgs.append(msg.to_api_message())
        return api_msgs

    def chat(self, messages: list[Message], use_tools: bool = True) -> Message:
        """Send messages to LLM and return the response. Handles tool loops.

        If the model requests tool calls, executes them and calls the model again,
        up to 10 iterations.
        """
        for _ in range(10):
            api_msgs = self._build_messages(messages)
            tools = self.all_tools if (use_tools and self.workspace) else None

            result = self._call_api(api_msgs, tools=tools)
            choice = result["choices"][0]
            msg_data = choice["message"]

            # Build response message
            tool_calls = []
            if msg_data.get("tool_calls"):
                for tc in msg_data["tool_calls"]:
                    fn = tc["function"]
                    try:
                        args = json.loads(fn["arguments"])
                    except json.JSONDecodeError:
                        args = {"raw": fn["arguments"]}
                    tool_calls.append(ToolCall(
                        id=tc["id"],
                        name=fn["name"],
                        arguments=args,
                    ))

            response = Message(
                role="assistant",
                content=msg_data.get("content") or "",
                agent_id=self.config.id,
                tool_calls=tool_calls,
            )

            # Append assistant message to conversation
            messages.append(response)

            # If no tool calls, we're done
            if not tool_calls:
                return response

            # Execute each tool call
            for tc in tool_calls:
                if self.workspace:
                    result_str = execute_tool(tc.name, tc.arguments, self.workspace,
                                             self.skill_tools)
                else:
                    result_str = json.dumps({"error": "No workspace available"})
                tc.result = result_str

                # Add tool result message
                tool_msg = Message(
                    role="tool",
                    content=result_str,
                    tool_calls=[tc],
                )
                messages.append(tool_msg)

        return response  # Return last response if loop exhausted

    def chat_stream(self, messages: list[Message], use_tools: bool = True
                    ) -> Generator[dict, None, None]:
        """Stream response from LLM. Yields SSE-compatible dicts.

        Yields:
            {"type": "delta", "content": "..."} for text chunks
            {"type": "tool_call", "name": "...", "arguments": "..."} for tool calls
            {"type": "done", "message": Message} when complete
            {"type": "error", "message": "..."} on error
        """
        try:
            api_msgs = self._build_messages(messages)
            tools = self.all_tools if (use_tools and self.workspace) else None

            resp = self._call_api(api_msgs, tools=tools, stream=True)

            full_content = ""
            tool_calls_data: dict[int, dict] = {}  # index -> {id, name, arguments}

            for line in resp:
                line = line.decode("utf-8").strip()
                if not line or not line.startswith("data: "):
                    continue
                data_str = line[6:]
                if data_str == "[DONE]":
                    break

                chunk = json.loads(data_str)
                delta = chunk["choices"][0].get("delta", {})

                # Text content
                if delta.get("content"):
                    full_content += delta["content"]
                    yield {"type": "delta", "content": delta["content"]}

                # Tool calls
                if delta.get("tool_calls"):
                    for tc in delta["tool_calls"]:
                        idx = tc.get("index", 0)
                        if idx not in tool_calls_data:
                            tool_calls_data[idx] = {"id": "", "name": "", "arguments": ""}
                        if tc.get("id"):
                            tool_calls_data[idx]["id"] = tc["id"]
                        if tc.get("function", {}).get("name"):
                            tool_calls_data[idx]["name"] = tc["function"]["name"]
                        if tc.get("function", {}).get("arguments"):
                            tool_calls_data[idx]["arguments"] += tc["function"]["arguments"]

            # Build response message
            tool_calls = []
            for idx in sorted(tool_calls_data.keys()):
                td = tool_calls_data[idx]
                try:
                    args = json.loads(td["arguments"])
                except json.JSONDecodeError:
                    args = {"raw": td["arguments"]}
                tc_obj = ToolCall(id=td["id"], name=td["name"], arguments=args)
                tool_calls.append(tc_obj)
                yield {"type": "tool_call", "id": tc_obj.id, "name": tc_obj.name, "arguments": args}

            response = Message(
                role="assistant",
                content=full_content,
                agent_id=self.config.id,
                tool_calls=tool_calls,
            )
            messages.append(response)

            # Execute tools and yield results
            for tc in tool_calls:
                if self.workspace:
                    result_str = execute_tool(tc.name, tc.arguments, self.workspace,
                                             self.skill_tools)
                else:
                    result_str = json.dumps({"error": "No workspace available"})
                tc.result = result_str
                yield {"type": "tool_result", "id": tc.id, "name": tc.name, "result": result_str}

                tool_msg = Message(role="tool", content=result_str, tool_calls=[tc])
                messages.append(tool_msg)

            # If there were tool calls, continue the conversation (non-streaming)
            if tool_calls:
                yield {"type": "thinking", "content": "处理工具结果中..."}
                follow_up = self.chat(messages, use_tools=use_tools)
                yield {"type": "done", "message": follow_up}
            else:
                yield {"type": "done", "message": response}

        except Exception as e:
            yield {"type": "error", "message": str(e)}
