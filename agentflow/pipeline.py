"""Multi-agent pipeline engine — orchestrates Brain→Coder→Tester and other patterns."""

import json
import time
from datetime import datetime, timezone
from typing import Any, Generator, Optional

from agentflow.agent import AgentRuntime
from agentflow.models import AgentConfig, Message, Task, TaskStatus
from agentflow.session import SessionManager
from agentflow.workspace import Workspace


def _now():
    return datetime.now(timezone.utc)


def _uuid():
    from uuid import uuid4
    return str(uuid4())[:8]


class PipelineEngine:
    """Orchestrates multi-agent workflows."""

    def __init__(self, agents: dict[str, AgentConfig], workspace: Workspace,
                 session_manager: SessionManager):
        self.agents = agents
        self.workspace = workspace
        self.session_manager = session_manager
        self._active = False
        self._current_project_id: Optional[str] = None

    def _get_agent(self, agent_id: str) -> Optional[AgentRuntime]:
        """Get an AgentRuntime for the given agent ID.
        
        Note: Skills are automatically loaded from agent config.skills
        """
        config = self.agents.get(agent_id)
        if not config:
            return None
        return AgentRuntime(config, self.workspace)

    def _build_context(self, messages: list[Message], max_chars: int = 8000) -> str:
        """Build a context string from recent messages, truncated to max_chars."""
        parts = []
        total = 0
        for msg in reversed(messages):
            entry = f"[{msg.role}] {msg.content}"
            if total + len(entry) > max_chars:
                break
            parts.append(entry)
            total += len(entry)
        parts.reverse()
        return "\n\n".join(parts)

    def run(self, project_id: str, description: str, pattern: str = "pipeline",
            lang: str = "zh") -> Generator[dict, None, None]:
        """Run a multi-agent pipeline. Yields progress events.

        Yields dicts with: type, agent_id, message, data
        """
        self._active = True
        self._current_project_id = project_id

        patterns = {
            "pipeline": self._run_pipeline,
            "hierarchical": self._run_hierarchical,
            "debate": self._run_debate,
            "reflection": self._run_reflection,
        }

        runner = patterns.get(pattern, self._run_pipeline)

        try:
            yield {"type": "pipeline_start", "project_id": project_id,
                   "message": f"🚀 开始执行: {description}" if lang == "zh" else f"🚀 Starting: {description}"}
            yield from runner(project_id, description, lang)
            yield {"type": "pipeline_done", "project_id": project_id,
                   "message": "🎉 全部完成!" if lang == "zh" else "🎉 All done!"}
        except Exception as e:
            yield {"type": "pipeline_error", "project_id": project_id,
                   "message": f"❌ 错误: {e}" if lang == "zh" else f"❌ Error: {e}"}
        finally:
            self._active = False
            self._current_project_id = None

    def stop(self):
        """Signal the pipeline to stop."""
        self._active = False

    # ── Pattern: Pipeline (Brain → Coder → Tester) ──

    def _run_pipeline(self, project_id: str, description: str, lang: str
                      ) -> Generator[dict, None, None]:
        """Classic sequential pipeline: Brain plans, Coder implements, Tester tests."""

        # Phase 1: Brain decomposes the task
        yield {"type": "phase", "agent_id": "brain", "message": "🧠 需求分析中..." if lang == "zh" else "🧠 Analyzing requirements..."}

        brain = self._get_agent("brain")
        if not brain:
            yield {"type": "error", "message": "Brain agent not configured"}
            return

        plan_messages = [Message(
            role="user",
            content=f"""请将以下需求分解为具体可执行的开发任务，输出 JSON 数组格式:
[
  {{"title": "任务标题", "description": "具体描述", "assignee": "coder|tester"}},
  ...
]

需求: {description}"""
        )]

        plan_response = brain.chat(plan_messages)

        # Parse tasks from Brain's response
        tasks = self._parse_tasks(plan_response.content)

        yield {"type": "plan", "agent_id": "brain", "message": f"📋 分解为 {len(tasks)} 个任务",
               "data": {"tasks": [t.to_dict() for t in tasks]}}

        # Phase 2: Execute tasks with assigned agents
        for i, task in enumerate(tasks):
            if not self._active:
                yield {"type": "stopped", "message": "⛔ 已停止"}
                return

            task.status = TaskStatus.RUNNING
            yield {"type": "task_start", "agent_id": task.assignee,
                   "message": f"▶ [{i+1}/{len(tasks)}] {task.title}",
                   "data": task.to_dict()}

            agent = self._get_agent(task.assignee)
            if not agent:
                task.status = TaskStatus.ERROR
                task.result = f"Agent '{task.assignee}' not found"
                yield {"type": "task_error", "agent_id": task.assignee,
                       "message": f"❌ Agent '{task.assignee}' 未配置"}
                continue

            # Build task context
            prev_results = ""
            for prev_task in tasks[:i]:
                if prev_task.result:
                    prev_results += f"\n\n--- {prev_task.title} 的结果 ---\n{prev_task.result[:2000]}"

            task_messages = [Message(
                role="user",
                content=f"""任务: {task.title}
描述: {task.description}
工作目录: {self.workspace.root_path}
{prev_results}

请直接开始工作。使用 read_file、write_file、edit_file、run_command 等工具来完成任务。
完成后输出一段总结。"""
            )]

            # Stream the agent's work
            for event in agent.chat_stream(task_messages):
                if not self._active:
                    break
                if event["type"] == "delta":
                    yield {"type": "agent_delta", "agent_id": task.assignee,
                           "message": event["content"]}
                elif event["type"] == "tool_call":
                    yield {"type": "tool_call", "agent_id": task.assignee,
                           "message": f"🔧 {event['name']}({event.get('arguments', {})})",
                           "data": event}
                elif event["type"] == "tool_result":
                    yield {"type": "tool_result", "agent_id": task.assignee,
                           "message": f"✅ {event['name']} 完成",
                           "data": event}
                elif event["type"] == "done":
                    task.result = event["message"].content
                    task.status = TaskStatus.DONE
                    task.completed_at = _now()
                elif event["type"] == "error":
                    task.status = TaskStatus.ERROR
                    task.result = event["message"]

            yield {"type": "task_done", "agent_id": task.assignee,
                   "message": f"✅ {task.title} 完成",
                   "data": task.to_dict()}

    # ── Pattern: Hierarchical (Brain splits → parallel workers → aggregate) ──

    def _run_hierarchical(self, project_id: str, description: str, lang: str
                          ) -> Generator[dict, None, None]:
        """Hierarchical pattern: Brain decomposes, workers execute in parallel, Brain aggregates."""
        yield {"type": "phase", "agent_id": "brain",
               "message": "🏗️ 层级分解模式" if lang == "zh" else "🏗️ Hierarchical mode"}

        brain = self._get_agent("brain")
        if not brain:
            yield {"type": "error", "message": "Brain agent not configured"}
            return

        # Brain plans
        plan_msgs = [Message(role="user", content=f"将以下需求分解为可并行执行的任务:\n\n{description}\n\n输出JSON数组: [{{title, description, assignee}}]")]
        plan_resp = brain.chat(plan_msgs)
        tasks = self._parse_tasks(plan_resp.content)

        yield {"type": "plan", "agent_id": "brain",
               "message": f"📋 {len(tasks)} 个子任务", "data": {"tasks": [t.to_dict() for t in tasks]}}

        # Execute all tasks sequentially (stdlib has no real async)
        results = []
        for task in tasks:
            if not self._active:
                break
            task.status = TaskStatus.RUNNING
            yield {"type": "task_start", "agent_id": task.assignee,
                   "message": f"▶ {task.title}", "data": task.to_dict()}

            agent = self._get_agent(task.assignee)
            if not agent:
                continue

            msgs = [Message(role="user", content=f"任务: {task.title}\n{task.description}\n工作目录: {self.workspace.root_path}")]
            result = agent.chat(msgs)
            task.result = result.content
            task.status = TaskStatus.DONE
            task.completed_at = _now()
            results.append(task)

            yield {"type": "task_done", "agent_id": task.assignee,
                   "message": f"✅ {task.title}", "data": task.to_dict()}

        # Brain aggregates results
        if self._active and results:
            yield {"type": "phase", "agent_id": "brain",
                   "message": "📊 汇总结果..." if lang == "zh" else "📊 Aggregating results..."}

            summary_input = "\n\n".join(
                f"=== {t.title} ({t.assignee}) ===\n{t.result}" for t in results if t.result
            )
            agg_msgs = [Message(role="user", content=f"请汇总以下任务结果，给出最终报告:\n\n{summary_input}")]
            agg_resp = brain.chat(agg_msgs)
            yield {"type": "aggregate", "agent_id": "brain",
                   "message": agg_resp.content}

    # ── Pattern: Debate ──

    def _run_debate(self, project_id: str, description: str, lang: str
                    ) -> Generator[dict, None, None]:
        """Debate pattern: multiple agents analyze from different perspectives."""
        yield {"type": "phase", "agent_id": "brain",
               "message": "⚔️ 辩论模式" if lang == "zh" else "⚔️ Debate mode"}

        debaters = ["coder", "reviewer", "debater"]
        perspectives = []

        for agent_id in debaters:
            if not self._active:
                break
            agent = self._get_agent(agent_id)
            if not agent:
                continue

            yield {"type": "phase", "agent_id": agent_id,
                   "message": f"💬 {self.agents[agent_id].name} 分析中..."}

            msgs = [Message(role="user", content=f"从你的专业角度分析以下方案的优劣:\n\n{description}")]
            resp = agent.chat(msgs)
            perspectives.append(f"=== {self.agents[agent_id].name} ===\n{resp.content}")

            yield {"type": "perspective", "agent_id": agent_id,
                   "message": resp.content}

        # Brain makes final decision
        if self._active:
            brain = self._get_agent("brain")
            if brain:
                yield {"type": "phase", "agent_id": "brain",
                       "message": "🧠 综合决策..." if lang == "zh" else "🧠 Final decision..."}

                debate_input = "\n\n".join(perspectives)
                msgs = [Message(role="user", content=f"以下是各方分析:\n\n{debate_input}\n\n请综合各方观点，给出最终建议。")]
                resp = brain.chat(msgs)
                yield {"type": "decision", "agent_id": "brain", "message": resp.content}

    # ── Pattern: Reflection (code → review → fix loop) ──

    def _run_reflection(self, project_id: str, description: str, lang: str
                        ) -> Generator[dict, None, None]:
        """Reflection pattern: iterative code-review-fix loop."""
        yield {"type": "phase", "agent_id": "coder",
               "message": "🔄 反思改进模式" if lang == "zh" else "🔄 Reflection mode"}

        max_iterations = 3
        current_code = ""

        for iteration in range(max_iterations):
            if not self._active:
                break

            yield {"type": "iteration", "message": f"--- 第 {iteration+1} 轮 ---" if lang == "zh" else f"--- Iteration {iteration+1} ---"}

            # Coder implements
            coder = self._get_agent("coder")
            if not coder:
                break

            prompt = f"需求: {description}"
            if current_code:
                prompt += f"\n\n当前代码:\n{current_code}\n\n根据审查反馈改进代码。"

            msgs = [Message(role="user", content=prompt)]
            yield {"type": "phase", "agent_id": "coder", "message": "💻 编码中..."}

            result = coder.chat(msgs)
            current_code = result.content
            yield {"type": "code", "agent_id": "coder", "message": current_code}

            # Reviewer reviews
            reviewer = self._get_agent("reviewer")
            if not reviewer:
                break

            yield {"type": "phase", "agent_id": "reviewer", "message": "🔍 审查中..."}
            review_msgs = [Message(role="user", content=f"审查以下代码，指出问题和改进建议:\n\n{current_code}")]
            review_result = reviewer.chat(review_msgs)
            yield {"type": "review", "agent_id": "reviewer", "message": review_result.content}

            # Check if reviewer approves
            if "LGTM" in review_result.content.upper() or "通过" in review_result.content:
                yield {"type": "approved", "agent_id": "reviewer",
                       "message": "✅ 代码审查通过"}
                break

    # ── Helpers ──

    def _parse_tasks(self, content: str) -> list[Task]:
        """Parse task list from agent response content."""
        # Try to extract JSON array from the response
        try:
            # Find JSON array in the response
            start = content.find("[")
            end = content.rfind("]") + 1
            if start >= 0 and end > start:
                tasks_data = json.loads(content[start:end])
                return [
                    Task(
                        title=t.get("title", "Untitled"),
                        description=t.get("description", ""),
                        assignee=t.get("assignee", "coder"),
                    )
                    for t in tasks_data
                ]
        except (json.JSONDecodeError, KeyError):
            pass

        # Fallback: create a single task
        return [Task(title="执行任务", description=content, assignee="coder")]
