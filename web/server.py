#!/usr/bin/env python3
"""AgentFlow — Multi-Agent Coding Platform Web Server."""

import http.server
import json
import logging
import os
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# Add project root to path
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))

from agentflow.models import AgentConfig, Message, Session
from agentflow.workspace import Workspace
from agentflow.agent import AgentRuntime
from agentflow.session import SessionManager
from agentflow.pipeline import PipelineEngine

logger = logging.getLogger("agentflow.server")
from agentflow.skill_manager import SkillManager

WEB_DIR = Path(__file__).parent
STATIC_DIR = WEB_DIR / "static"
CONFIG_DIR = WEB_DIR / "config"
WORKSPACE_DIR = BASE_DIR / "workspace"

AGENTS_FILE = CONFIG_DIR / "agents.json"
WORKFLOWS_FILE = CONFIG_DIR / "workflows.json"
PROJECTS_FILE = CONFIG_DIR / "projects.json"

# ── Global State ──
event_log: list[dict] = []
event_lock = threading.Lock()
session_manager = SessionManager()
active_pipelines: dict[str, PipelineEngine] = {}
skill_manager = SkillManager()


def emit(event_type: str, data: dict, project_id: str = ""):
    with event_lock:
        evt = {
            "id": str(uuid.uuid4())[:8],
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "project_id": project_id,
            **data,
        }
        event_log.append(evt)
        if len(event_log) > 1000:
            event_log.pop(0)
        return evt


# ── Config Helpers ──
def load_json(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def get_agents_config() -> dict:
    return load_json(AGENTS_FILE)


def get_agents() -> dict[str, AgentConfig]:
    """Load all agents as AgentConfig objects keyed by ID."""
    cfg = get_agents_config()
    agents = {}
    for a in cfg.get("agents", []):
        agents[a["id"]] = AgentConfig.from_dict(a)
    return agents


def get_workflows() -> dict:
    return load_json(WORKFLOWS_FILE)


def get_projects() -> list:
    d = load_json(PROJECTS_FILE)
    return d.get("projects", [])


def save_projects(projects: list):
    d = load_json(PROJECTS_FILE)
    d["projects"] = projects
    save_json(PROJECTS_FILE, d)


# ── HTTP Handler ──
class AgentFlowHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _json(self, data: dict, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _html(self, html: str):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path: Path):
        if not path.exists():
            self.send_error(404)
            return
        ct_map = {
            ".css": "text/css", ".js": "application/javascript",
            ".png": "image/png", ".svg": "image/svg+xml",
            ".ico": "image/x-icon", ".json": "application/json",
        }
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ct_map.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> dict:
        cl = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(cl) if cl else b""
        try:
            return json.loads(body) if body else {}
        except Exception:
            return {}

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ── GET Routes ──
    def do_GET(self):
        p = urlparse(self.path).path
        qs = parse_qs(urlparse(self.path).query)

        # Static files
        if p == "/" or p == "/index.html":
            self._html((STATIC_DIR / "index.html").read_text(encoding="utf-8"))
        elif p.startswith("/static/"):
            self._file(STATIC_DIR / p[8:])

        # ── Agents API ──
        elif p == "/api/agents":
            self._json(get_agents_config())

        # ── Sessions API ──
        elif p == "/api/sessions":
            self._json({"sessions": session_manager.list_sessions()})
        elif p.startswith("/api/sessions/") and len(p.split("/")) == 4:
            sid = p.split("/")[3]
            session = session_manager.get_session(sid)
            if session:
                self._json({"session": session.to_dict()})
            else:
                self._json({"error": "Session not found"}, 404)

        # ── Workspace API ──
        elif p == "/api/workspace/files":
            ws_path = qs.get("path", ["."])[0]
            ws = _get_workspace(qs)
            self._json({"files": ws.list_files("*")})
        elif p == "/api/workspace/file":
            fpath = qs.get("path", [""])[0]
            if not fpath:
                self._json({"error": "Missing path parameter"}, 400)
                return
            ws = _get_workspace(qs)
            try:
                content = ws.read_file(fpath)
                self._json({"path": fpath, "content": content})
            except FileNotFoundError:
                self._json({"error": f"File not found: {fpath}"}, 404)
            except Exception as e:
                self._json({"error": str(e)}, 400)

        # ── Projects API ──
        elif p == "/api/projects":
            self._json({"projects": get_projects()})

        # ── Workflows API ──
        elif p == "/api/workflows":
            self._json(get_workflows())
        elif p == "/api/workflows/active":
            wf = get_workflows()
            active_id = wf.get("active_pattern", "pipeline")
            active = next((pp for pp in wf.get("patterns", []) if pp["id"] == active_id), None)
            self._json({"active": active, "id": active_id})

        # ── Events SSE ──
        elif p == "/api/events":
            pid = qs.get("project_id", [""])[0]
            if pid:
                evts = [e for e in event_log if e.get("project_id") == pid]
            else:
                evts = event_log[-200:]
            self._json({"events": evts})
        elif p == "/api/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            last = 0
            try:
                while True:
                    with event_lock:
                        if len(event_log) > last:
                            for e in event_log[last:]:
                                data = json.dumps(e, ensure_ascii=False)
                                self.wfile.write(f"data: {data}\n\n".encode())
                            last = len(event_log)
                            self.wfile.flush()
                    time.sleep(0.3)
            except Exception:
                pass

        # ── Communication flows ──
        elif p == "/api/communication_flows":
            cfg = get_agents_config()
            self._json({"flows": cfg.get("communication_flows", {})})

        # ── Providers ──
        elif p == "/api/providers":
            cfg = get_agents_config()
            self._json({"providers": cfg.get("providers", [])})

        # ── Skills API ──
        elif p == "/api/skills":
            skills = skill_manager.list_installed_skills()
            self._json({"skills": skills})
        elif p.startswith("/api/skills/") and len(p.split("/")) == 4:
            skill_id = p.split("/")[3]
            skill_path = skill_manager.get_skill_path(skill_id)
            if skill_path:
                skill_json = skill_path / "skill.json"
                if skill_json.exists():
                    config = json.loads(skill_json.read_text(encoding="utf-8"))
                    config["path"] = str(skill_path)
                    self._json({"skill": config})
                else:
                    self._json({"error": "Skill config not found"}, 404)
            else:
                self._json({"error": "Skill not found"}, 404)

        else:
            self.send_error(404)

    # ── POST Routes ──
    def do_POST(self):
        p = urlparse(self.path).path
        data = self._read_body()

        # ── Chat API (core feature) ──
        if p == "/api/chat":
            self._handle_chat(data)

        # ── Session Management ──
        elif p == "/api/sessions/create":
            title = data.get("title", "新会话")
            ws_path = data.get("workspace_path", str(WORKSPACE_DIR))
            session = session_manager.create_session(title, ws_path)
            emit("session_created", {"session_id": session.id, "title": title})
            self._json({"ok": True, "session": session.to_dict()})

        elif p == "/api/sessions/delete":
            sid = data.get("session_id", "")
            ok = session_manager.delete_session(sid)
            self._json({"ok": ok})

        # ── Pipeline API ──
        elif p == "/api/pipeline/start":
            self._handle_pipeline_start(data)
        elif p == "/api/pipeline/stop":
            pid = data.get("project_id", "")
            if pid in active_pipelines:
                active_pipelines[pid].stop()
                self._json({"ok": True})
            else:
                self._json({"error": "No active pipeline"}, 404)

        # ── Workspace Operations ──
        elif p == "/api/workspace/file":
            fpath = data.get("path", "")
            content = data.get("content", "")
            ws = _get_workspace(data)
            try:
                result = ws.write_file(fpath, content)
                emit("file_written", {"path": fpath, "size": result["size"]})
                self._json({"ok": True, **result})
            except Exception as e:
                self._json({"error": str(e)}, 400)

        elif p == "/api/workspace/edit":
            ws = _get_workspace(data)
            try:
                result = ws.edit_file(data["path"], data["old_string"], data["new_string"])
                emit("file_edited", {"path": data["path"]})
                self._json({"ok": True, **result})
            except Exception as e:
                self._json({"error": str(e)}, 400)

        elif p == "/api/workspace/search":
            ws = _get_workspace(data)
            results = ws.search_files(data.get("pattern", ""), data.get("file_glob", "*"))
            self._json({"results": results, "count": len(results)})

        elif p == "/api/workspace/command":
            ws = _get_workspace(data)
            cmd = data.get("cmd", "")
            if not cmd:
                self._json({"error": "Missing cmd"}, 400)
                return
            result = ws.run_command(cmd, data.get("timeout", 30))
            emit("command_run", {"cmd": cmd, "returncode": result["returncode"]})
            self._json(result)

        # ── Agent Config ──
        elif p == "/api/agents":
            save_json(AGENTS_FILE, data)
            emit("config_updated", {"message": "Agent配置已保存"})
            self._json({"ok": True})
        elif p == "/api/agents/test":
            self._test_agent(data)

        # ── Projects ──
        elif p == "/api/projects/create":
            self._create_project(data)
        elif p == "/api/projects/delete":
            pid = data.get("project_id", "")
            projects = [pp for pp in get_projects() if pp["id"] != pid]
            save_projects(projects)
            self._json({"ok": True})

        # ── Workflows ──
        elif p == "/api/workflows/activate":
            pattern_id = data.get("pattern_id", "")
            wf = get_workflows()
            if any(pp["id"] == pattern_id for pp in wf.get("patterns", [])):
                wf["active_pattern"] = pattern_id
                save_json(WORKFLOWS_FILE, wf)
                emit("workflow_activated", {"pattern": pattern_id})
                self._json({"ok": True})
            else:
                self._json({"error": "Pattern not found"}, 404)

        # ── Skills API ──
        elif p == "/api/skills/import":
            self._handle_skill_import(data)
        elif p == "/api/skills/uninstall":
            skill_id = data.get("skill_id", "")
            if not skill_id:
                self._json({"error": "Missing skill_id"}, 400)
                return
            result = skill_manager.uninstall_skill(skill_id)
            if result["success"]:
                emit("skill_uninstalled", {"skill_id": skill_id})
                self._json({"ok": True})
            else:
                self._json({"error": result["error"]}, 400)
        elif p == "/api/skills/create":
            self._handle_skill_create(data)
        elif p == "/api/skills/assign":
            skill_id = data.get("skill_id", "")
            agent_id = data.get("agent_id", "")
            if not skill_id or not agent_id:
                self._json({"error": "Missing skill_id or agent_id"}, 400)
                return
            success = skill_manager._assign_skill_to_agent(skill_id, agent_id)
            if success:
                emit("skill_assigned", {"skill_id": skill_id, "agent_id": agent_id})
                self._json({"ok": True})
            else:
                self._json({"error": "Failed to assign skill"}, 400)
        elif p == "/api/skills/run":
            self._handle_skill_run(data)

        else:
            self.send_error(404)

    # ── PUT Routes ──
    def do_PUT(self):
        p = urlparse(self.path).path
        data = self._read_body()
        if p == "/api/agents":
            save_json(AGENTS_FILE, data)
            emit("config_updated", {"message": "Agent配置已更新"})
            self._json({"ok": True})
        else:
            self.send_error(404)

    # ── DELETE Routes ──
    def do_DELETE(self):
        p = urlparse(self.path).path
        data = self._read_body()
        if p == "/api/sessions/delete":
            sid = data.get("session_id", "")
            ok = session_manager.delete_session(sid)
            self._json({"ok": ok})
        elif p == "/api/projects/delete":
            pid = data.get("project_id", "")
            projects = [pp for pp in get_projects() if pp["id"] != pid]
            save_projects(projects)
            self._json({"ok": True})
        else:
            self.send_error(404)

    # ── Handlers ──

    def _handle_chat(self, data: dict):
        """Handle chat message — core feature of AgentFlow."""
        session_id = data.get("session_id", "")
        content = data.get("content", "")
        agent_id = data.get("agent_id", "")  # Empty = auto-route via Brain
        workspace_path = data.get("workspace_path", "")

        if not content:
            self._json({"error": "Empty message"}, 400)
            return

        # Get or create session
        if session_id:
            session = session_manager.get_session(session_id)
            if not session:
                self._json({"error": "Session not found"}, 404)
                return
        else:
            session = session_manager.create_session(
                title=content[:50],
                workspace_path=workspace_path or str(WORKSPACE_DIR),
            )

        # Add user message
        user_msg = Message(role="user", content=content)
        session.messages.append(user_msg)
        session_manager.save_session(session)

        # Determine which agent to use
        agents = get_agents()
        if agent_id and agent_id in agents:
            target_agent = agents[agent_id]
        elif "brain" in agents:
            target_agent = agents["brain"]
        else:
            # Use first available agent
            target_agent = next(iter(agents.values())) if agents else None

        if not target_agent:
            self._json({"error": "No agents configured"}, 400)
            return

        # Create workspace and agent runtime
        ws_path = session.workspace_path or workspace_path or str(WORKSPACE_DIR)
        ws = Workspace(ws_path)
        runtime = AgentRuntime(target_agent, ws)

        # Set up SSE streaming
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        full_response = ""

        try:
            # Stream the agent's response
            for event in runtime.chat_stream(session.messages):
                sse_data = json.dumps(event, ensure_ascii=False)
                self.wfile.write(f"data: {sse_data}\n\n".encode())
                self.wfile.flush()

                if event["type"] == "delta":
                    full_response += event["content"]
                elif event["type"] == "done":
                    full_response = event["message"].content
                    emit("chat_response", {
                        "session_id": session.id,
                        "agent_id": target_agent.id,
                        "length": len(full_response),
                    })

            # Save the assistant's response
            if full_response:
                assistant_msg = Message(role="assistant", content=full_response, agent_id=target_agent.id)
                session.messages.append(assistant_msg)
                session_manager.save_session(session)

            # Send final event with session info
            final = json.dumps({
                "type": "session_info",
                "session_id": session.id,
                "agent_id": target_agent.id,
            }, ensure_ascii=False)
            self.wfile.write(f"data: {final}\n\n".encode())
            self.wfile.flush()

        except Exception as e:
            error_data = json.dumps({"type": "error", "message": str(e)}, ensure_ascii=False)
            self.wfile.write(f"data: {error_data}\n\n".encode())
            self.wfile.flush()

    def _handle_pipeline_start(self, data: dict):
        """Start a multi-agent pipeline."""
        project_id = data.get("project_id", "")
        description = data.get("description", "")
        pattern = data.get("pattern", "pipeline")
        lang = data.get("lang", "zh")
        workspace_path = data.get("workspace_path", "")

        if not project_id:
            self._json({"error": "Missing project_id"}, 400)
            return

        agents = get_agents()
        ws = Workspace(workspace_path or str(WORKSPACE_DIR / project_id))
        pipeline = PipelineEngine(agents, ws, session_manager)
        active_pipelines[project_id] = pipeline

        def run():
            for event in pipeline.run(project_id, description, pattern, lang):
                emit(event["type"], event, project_id)
                if event["type"] in ("pipeline_done", "pipeline_error", "stopped"):
                    break

        threading.Thread(target=run, daemon=True).start()
        self._json({"ok": True, "message": "Pipeline started"})

    def _create_project(self, data: dict):
        name = data.get("name", "Untitled")
        desc = data.get("description", "")
        projects = get_projects()
        cfg = load_json(PROJECTS_FILE)
        pid = f"proj_{cfg.get('next_id', 1):04d}"
        cfg["next_id"] = cfg.get("next_id", 1) + 1

        project = {
            "id": pid, "name": name, "description": desc,
            "status": "created",
            "created_at": datetime.now().isoformat(),
            "workspace": str(WORKSPACE_DIR / pid),
        }
        projects.append(project)
        cfg["projects"] = projects
        save_json(PROJECTS_FILE, cfg)

        # Create workspace directory
        (WORKSPACE_DIR / pid).mkdir(parents=True, exist_ok=True)

        emit("project_created", {"project_id": pid, "name": name}, pid)
        self._json({"ok": True, "project": project})

    def _test_agent(self, data: dict):
        """Test an agent's API connection."""
        base_url = data.get("base_url", "")
        api_key = data.get("api_key", "")
        model = data.get("model", "")

        if not base_url or not api_key:
            self._json({"ok": False, "error": "Missing base_url or api_key"})
            return

        try:
            import urllib.request
            req = urllib.request.Request(
                f"{base_url.rstrip('/')}/chat/completions",
                data=json.dumps({
                    "model": model,
                    "messages": [{"role": "user", "content": "Say 'OK'"}],
                    "max_tokens": 10,
                }).encode(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                self._json({"ok": True, "response": content})
        except Exception as e:
            self._json({"ok": False, "error": str(e)})

    def _handle_skill_import(self, data: dict):
        """Handle skill import request."""
        source_path = data.get("path", "")
        agent_id = data.get("agent_id")
        overwrite = data.get("overwrite", False)

        if not source_path:
            self._json({"error": "Missing path"}, 400)
            return

        result = skill_manager.import_skill(source_path, agent_id, overwrite)

        if result["success"]:
            emit("skill_imported", {
                "skill_id": result["skill_id"],
                "agent_id": agent_id
            })
            self._json({"ok": True, "skill_id": result["skill_id"]})
        else:
            self._json({"error": result["error"]}, 400)

    def _handle_skill_create(self, data: dict):
        """Handle skill creation request."""
        skill_id = data.get("id", "")
        name = data.get("name", "")
        description = data.get("description", "")

        if not skill_id or not name:
            self._json({"error": "Missing id or name"}, 400)
            return

        result = skill_manager.create_skill_template(skill_id, name, description)

        if result["success"]:
            emit("skill_created", {"skill_id": skill_id})
            self._json({"ok": True, "path": result["path"]})
        else:
            self._json({"error": result["error"]}, 400)

    def _handle_skill_run(self, data: dict):
        """Handle skill tool execution."""
        skill_id = data.get("skill_id", "")
        tool_name = data.get("tool", "")
        arguments = data.get("arguments", {})
        workspace_path = data.get("workspace_path", str(WORKSPACE_DIR))

        if not skill_id or not tool_name:
            self._json({"error": "Missing skill_id or tool"}, 400)
            return

        result = skill_manager.execute_skill_tool(
            skill_id, tool_name, arguments, workspace_path
        )

        if "error" in result:
            self._json({"error": result["error"]}, 400)
        else:
            emit("skill_tool_run", {
                "skill_id": skill_id,
                "tool": tool_name,
                "success": result.get("success", False)
            })
            self._json({"ok": True, "result": result})


def _get_workspace(data: dict) -> Workspace:
    """Get a Workspace from request data."""
    ws_path = data.get("workspace_path", data.get("path", ""))
    if not ws_path:
        ws_path = str(WORKSPACE_DIR)
    return Workspace(ws_path)


def main(host='0.0.0.0', port=8765):
    # Use parameters if provided, otherwise check module globals
    import inspect
    _frame = inspect.currentframe()
    _locals = _frame.f_locals if _frame else {}
    _globals = _frame.f_globals if _frame else {}
    
    # Priority: function args > module globals > defaults
    if host == '0.0.0.0' and 'HOST' in _globals:
        host = _globals['HOST']
    if port == 8765 and 'PORT' in _globals:
        port = _globals['PORT']

    # Ensure workspace directory exists
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

    server = http.server.ThreadingHTTPServer((host, port), AgentFlowHandler)
    emit("server_start", {"message": f"🚀 AgentFlow started on http://localhost:{port}"})
    print(f"🤖 AgentFlow — Multi-Agent Coding Platform")
    print(f"   http://localhost:{port}")
    print(f"   Press Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Stopped.")


if __name__ == "__main__":
    main()
