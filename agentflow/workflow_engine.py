"""Workflow Engine — 工作流执行引擎

解析 YAML 工作流定义并执行多 Agent 协作。

Usage:
    from agentflow.workflow_engine import WorkflowEngine
    
    engine = WorkflowEngine(agents, workspace)
    
    # 加载工作流
    workflow = engine.load("workflows/code_review_flow.yaml")
    
    # 执行工作流
    for event in engine.run(workflow, "实现一个计算器"):
        print(event)
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Generator, Optional

from agentflow.models import AgentConfig, Message, Task, TaskStatus
from agentflow.agent import AgentRuntime
from agentflow.workspace import Workspace


def _now():
    return datetime.now(timezone.utc)


class StepStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    SKIPPED = "skipped"
    ERROR = "error"
    WAITING = "waiting"


@dataclass
class WorkflowStep:
    """工作流步骤"""
    id: str
    agent: str
    action: str = "execute"
    description: str = ""
    input: Any = None
    output: str = ""
    condition: str = ""
    goto: str = ""
    parallel: bool = False
    status: StepStatus = StepStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "agent": self.agent,
            "action": self.action,
            "description": self.description,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
        }


@dataclass
class Workflow:
    """工作流定义"""
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    agents: list[str] = field(default_factory=list)
    steps: list[WorkflowStep] = field(default_factory=list)
    data_flow: dict[str, Any] = field(default_factory=dict)
    pattern: str = "pipeline"  # pipeline, hierarchical, debate, reflection

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "agents": self.agents,
            "steps": [s.to_dict() for s in self.steps],
            "pattern": self.pattern,
        }


class WorkflowParser:
    """解析工作流 YAML 文件"""

    @staticmethod
    def parse(content: str) -> Workflow:
        """解析 YAML 内容（简化版，支持基本 YAML 语法）"""
        workflow = Workflow()

        # 简单的 YAML 解析（不依赖 PyYAML）
        lines = content.split('\n')
        current_section = None
        current_step = None
        steps = []
        indent_level = 0

        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue

            # 计算缩进
            indent = len(line) - len(line.lstrip())

            # 顶级字段
            if indent == 0:
                if ':' in stripped:
                    key, value = stripped.split(':', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")

                    if key == 'name':
                        workflow.name = value
                    elif key == 'description':
                        workflow.description = value
                    elif key == 'version':
                        workflow.version = value
                    elif key == 'pattern':
                        workflow.pattern = value

            # agents 列表
            elif stripped.startswith('- ') and indent >= 2:
                if current_section == 'agents':
                    agent_id = stripped[2:].strip()
                    workflow.agents.append(agent_id)
                elif current_section == 'steps' and current_step:
                    # 列表项
                    pass

            # section 标题
            elif ':' in stripped and not stripped.startswith('- '):
                key = stripped.split(':')[0].strip()
                if key == 'agents':
                    current_section = 'agents'
                elif key == 'steps':
                    current_section = 'steps'
                elif key == 'data_flow':
                    current_section = 'data_flow'

        return workflow

    @staticmethod
    def parse_yaml_simple(content: str) -> dict:
        """更通用的 YAML 解析（返回字典）"""
        result = {}
        lines = content.split('\n')
        stack = [(result, -1)]

        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue

            indent = len(line) - len(line.lstrip())

            # 弹出栈中缩进更深的项
            while len(stack) > 1 and stack[-1][1] >= indent:
                stack.pop()

            current_dict = stack[-1][0]

            if ':' in stripped:
                key, value = stripped.split(':', 1)
                key = key.strip()
                value = value.strip()

                if value:
                    # 去掉引号
                    value = value.strip('"').strip("'")
                    # 尝试转换类型
                    if value.lower() == 'true':
                        value = True
                    elif value.lower() == 'false':
                        value = False
                    elif value.isdigit():
                        value = int(value)
                    current_dict[key] = value
                else:
                    # 新的嵌套字典或列表
                    new_dict = {}
                    current_dict[key] = new_dict
                    stack.append((new_dict, indent))
            elif stripped.startswith('- '):
                # 列表项
                if not isinstance(current_dict, list):
                    # 找到父键，将其值改为列表
                    parent = stack[-2][0] if len(stack) > 1 else result
                    for k, v in parent.items():
                        if v is current_dict:
                            parent[k] = []
                            current_dict = parent[k]
                            break

                if isinstance(current_dict, list):
                    item_value = stripped[2:].strip().strip('"').strip("'")
                    current_dict.append(item_value)

        return result


class WorkflowEngine:
    """工作流执行引擎"""

    def __init__(self, agents: dict[str, AgentConfig], workspace: Workspace):
        self.agents = agents
        self.workspace = workspace
        self._active = False
        self._step_results: dict[str, Any] = {}

    def load(self, path: str) -> Workflow:
        """从文件加载工作流"""
        content = Path(path).read_text(encoding="utf-8")
        return self._parse_workflow(content)

    def _parse_workflow(self, content: str) -> Workflow:
        """解析工作流内容"""
        workflow = Workflow()

        lines = content.split('\n')
        current_section = None
        current_step = None

        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue

            indent = len(line) - len(line.lstrip())

            # 顶级字段
            if indent == 0 and ':' in stripped:
                key, value = stripped.split(':', 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")

                if key == 'name':
                    workflow.name = value
                elif key == 'description':
                    workflow.description = value
                elif key == 'version':
                    workflow.version = value
                elif key == 'pattern':
                    workflow.pattern = value
                elif key == 'agents':
                    current_section = 'agents'
                elif key == 'steps':
                    current_section = 'steps'

            # agents 列表
            elif current_section == 'agents' and stripped.startswith('- '):
                workflow.agents.append(stripped[2:].strip())

            # steps
            elif current_section == 'steps':
                if stripped.startswith('- id:'):
                    # 新步骤
                    if current_step:
                        workflow.steps.append(current_step)
                    current_step = WorkflowStep(id=stripped.split(':', 1)[1].strip())
                elif current_step and ':' in stripped:
                    key, value = stripped.split(':', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")

                    if key == 'agent':
                        current_step.agent = value
                    elif key == 'action':
                        current_step.action = value
                    elif key == 'description':
                        current_step.description = value
                    elif key == 'output':
                        current_step.output = value
                    elif key == 'condition':
                        current_step.condition = value
                    elif key == 'goto':
                        current_step.goto = value

        # 保存最后一个步骤
        if current_step:
            workflow.steps.append(current_step)

        return workflow

    def run(self, workflow: Workflow, description: str,
            lang: str = "zh") -> Generator[dict, None, None]:
        """执行工作流
        
        Yields:
            {"type": "...", "step_id": "...", "agent_id": "...", "message": "..."}
        """
        self._active = True
        self._step_results = {}

        yield {
            "type": "workflow_start",
            "workflow": workflow.name,
            "message": f"🚀 开始执行工作流: {workflow.name}" if lang == "zh" else f"🚀 Starting workflow: {workflow.name}"
        }

        # 如果没有定义步骤，使用内置模式
        if not workflow.steps:
            yield from self._run_builtin_pattern(workflow.pattern, description, lang)
            return

        # 执行自定义步骤
        step_index = 0
        while step_index < len(workflow.steps) and self._active:
            step = workflow.steps[step_index]

            yield {
                "type": "step_start",
                "step_id": step.id,
                "agent_id": step.agent,
                "message": f"▶ 执行步骤: {step.description or step.id}"
            }

            step.status = StepStatus.RUNNING

            # 检查条件
            if step.condition and not self._evaluate_condition(step.condition):
                step.status = StepStatus.SKIPPED
                yield {
                    "type": "step_skipped",
                    "step_id": step.id,
                    "message": f"⏭ 跳过: 条件不满足"
                }
                step_index += 1
                continue

            # 执行步骤
            try:
                result = yield from self._execute_step(step, description, lang)
                step.result = result
                step.status = StepStatus.DONE

                # 保存结果
                if step.output:
                    self._step_results[step.output] = result

                yield {
                    "type": "step_done",
                    "step_id": step.id,
                    "agent_id": step.agent,
                    "message": f"✅ 完成: {step.description or step.id}"
                }

            except Exception as e:
                step.status = StepStatus.ERROR
                step.error = str(e)
                yield {
                    "type": "step_error",
                    "step_id": step.id,
                    "message": f"❌ 错误: {e}"
                }

            # 处理 goto
            if step.goto and step.status == StepStatus.DONE:
                goto_step = next((s for s in workflow.steps if s.id == step.goto), None)
                if goto_step:
                    step_index = workflow.steps.index(goto_step)
                    continue

            step_index += 1

        yield {
            "type": "workflow_done",
            "message": "🎉 工作流执行完成!" if lang == "zh" else "🎉 Workflow completed!"
        }

    def _execute_step(self, step: WorkflowStep, description: str,
                      lang: str) -> Generator[dict, None, None]:
        """执行单个步骤"""
        agent_config = self.agents.get(step.agent)
        if not agent_config:
            raise ValueError(f"Agent '{step.agent}' not found")

        # 构建输入
        input_text = description
        if step.input:
            if isinstance(step.input, str) and step.input in self._step_results:
                input_text = self._step_results[step.input]
            elif isinstance(step.input, list):
                parts = []
                for inp in step.input:
                    if inp in self._step_results:
                        parts.append(f"=== {inp} ===\n{self._step_results[inp]}")
                if parts:
                    input_text = "\n\n".join(parts)

        # 构建消息
        prompt = f"任务: {step.description}\n\n{input_text}"
        messages = [Message(role="user", content=prompt)]

        # 创建 Agent 运行时
        runtime = AgentRuntime(agent_config, self.workspace)

        full_response = ""

        # 流式执行
        for event in runtime.chat_stream(messages):
            if not self._active:
                break

            if event["type"] == "delta":
                full_response += event["content"]
                yield {
                    "type": "agent_delta",
                    "step_id": step.id,
                    "agent_id": step.agent,
                    "message": event["content"]
                }
            elif event["type"] == "tool_call":
                yield {
                    "type": "tool_call",
                    "step_id": step.id,
                    "agent_id": step.agent,
                    "message": f"🔧 {event['name']}",
                    "data": event
                }
            elif event["type"] == "done":
                full_response = event["message"].content

        return full_response

    def _evaluate_condition(self, condition: str) -> bool:
        """Evaluate a workflow condition expression.

        Supports:
          - Simple boolean: "true" / "false"
          - Step result checks: "result.has_issues", "result.approved"
          - Keyword checks: "result.contains(LGTM)", "result.contains(通过)"
          - Negation: "!result.has_issues"
        """
        if not condition:
            return True

        condition = condition.strip()
        negated = condition.startswith("!")
        if negated:
            condition = condition[1:].strip()

        result = True  # default

        # Direct boolean
        if condition.lower() in ("true", "yes", "1"):
            result = True
        elif condition.lower() in ("false", "no", "0"):
            result = False

        # result.contains(keyword)
        elif ".contains(" in condition and condition.endswith(")"):
            var_name = condition.split(".contains(")[0].strip()
            keyword = condition.split(".contains(")[1].rstrip(")")
            step_result = self._step_results.get(var_name, "")
            result = keyword.lower() in str(step_result).lower()

        # result.has_issues / result.approved etc.
        elif condition.startswith("result."):
            attr = condition.split(".", 1)[1]
            # Check if any step result mentions this
            for key, value in self._step_results.items():
                val_str = str(value).lower()
                if attr == "has_issues":
                    result = any(w in val_str for w in ["issue", "error", "bug", "问题", "错误"])
                    break
                elif attr == "approved":
                    result = any(w in val_str for w in ["lgtm", "approved", "通过", "looks good"])
                    break

        # Check a specific step result variable
        elif condition in self._step_results:
            val = self._step_results[condition]
            result = bool(val) and val.lower() not in ("false", "no", "0", "")

        return not result if negated else result

    def _run_builtin_pattern(self, pattern: str, description: str,
                             lang: str) -> Generator[dict, None, None]:
        """执行内置模式"""
        from agentflow.pipeline import PipelineEngine

        pipeline = PipelineEngine(self.agents, self.workspace, None)
        yield from pipeline.run("workflow", description, pattern, lang)

    def stop(self):
        """停止工作流执行"""
        self._active = False
