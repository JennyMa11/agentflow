"""Agent Loader — 解析 Agent.md 并加载 Agent 配置

每个 Agent 是一个独立目录，包含:
- Agent.md    — 人设、配置、联动声明
- skills/     — 已安装的技能
- tools/      — 自定义工具脚本

Usage:
    from agentflow.agent_loader import AgentLoader
    
    loader = AgentLoader("./agents")
    agent = loader.load("coder")
    print(agent.name)           # "代码工匠"
    print(agent.skills)         # ["tdd", "refactor"]
    print(agent.collaboration)  # {"can_call": [...], "can_be_called_by": [...]}
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class AgentIdentity:
    """Agent 身份信息"""
    id: str = ""
    name: str = ""
    icon: str = "🤖"
    role: str = "worker"
    version: str = "1.0.0"
    author: str = ""
    description: str = ""


@dataclass
class AgentModel:
    """Agent 模型配置"""
    provider: str = "xiaomi"
    model: str = "mimo-v2.5-pro"
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096


@dataclass
class AgentCollaboration:
    """Agent 联动声明"""
    can_call: list[dict] = field(default_factory=list)        # 我能调用谁
    can_be_called_by: list[dict] = field(default_factory=list)  # 谁能调用我
    data_flow: list[dict] = field(default_factory=list)       # 数据流


@dataclass
class AgentConfig:
    """完整的 Agent 配置（从 Agent.md 解析）"""
    identity: AgentIdentity = field(default_factory=AgentIdentity)
    model: AgentModel = field(default_factory=AgentModel)
    system_prompt: str = ""
    skills: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    collaboration: AgentCollaboration = field(default_factory=AgentCollaboration)
    constraints: dict[str, Any] = field(default_factory=dict)
    path: str = ""  # Agent 目录路径

    @property
    def id(self) -> str:
        return self.identity.id

    @property
    def name(self) -> str:
        return self.identity.name

    @property
    def icon(self) -> str:
        return self.identity.icon


class AgentMdParser:
    """解析 Agent.md 文件"""

    @staticmethod
    def parse(content: str, agent_dir: str = "") -> AgentConfig:
        """解析 Agent.md 内容，返回 AgentConfig"""
        config = AgentConfig(path=agent_dir)

        # 提取各节内容
        sections = AgentMdParser._split_sections(content)

        # 解析 Identity
        if "identity" in sections:
            config.identity = AgentMdParser._parse_identity(sections["identity"])

        # 解析 Model
        if "model" in sections:
            config.model = AgentMdParser._parse_model(sections["model"])

        # 解析 System Prompt
        if "system prompt" in sections:
            config.system_prompt = sections["system prompt"].strip()

        # 解析 Skills
        if "skills" in sections:
            config.skills = AgentMdParser._parse_list(sections["skills"])

        # 解析 Tools
        if "tools" in sections:
            config.tools = AgentMdParser._parse_list(sections["tools"])

        # 解析 Collaboration
        if "collaboration" in sections:
            config.collaboration = AgentMdParser._parse_collaboration(sections["collaboration"])

        # 解析 Constraints
        if "constraints" in sections:
            config.constraints = AgentMdParser._parse_constraints(sections["constraints"])

        return config

    @staticmethod
    def _split_sections(content: str) -> dict[str, str]:
        """将 Markdown 按 ## 分节"""
        sections = {}
        current_section = None
        current_content = []

        for line in content.split('\n'):
            # 匹配 ## 开头的节标题
            match = re.match(r'^##\s+(.+)', line)
            if match:
                # 保存上一节
                if current_section:
                    sections[current_section.lower()] = '\n'.join(current_content)
                current_section = match.group(1).strip()
                current_content = []
            else:
                current_content.append(line)

        # 保存最后一节
        if current_section:
            sections[current_section.lower()] = '\n'.join(current_content)

        return sections

    @staticmethod
    def _parse_identity(content: str) -> AgentIdentity:
        """解析 Identity 节"""
        identity = AgentIdentity()
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            match = re.match(r'-\s+(\w+):\s*(.+)', line)
            if match:
                key, value = match.group(1).lower(), match.group(2).strip()
                if key == 'id':
                    identity.id = value
                elif key == 'name':
                    identity.name = value
                elif key == 'icon':
                    identity.icon = value
                elif key == 'role':
                    identity.role = value
                elif key == 'version':
                    identity.version = value
                elif key == 'author':
                    identity.author = value
                elif key == 'description':
                    identity.description = value
        return identity

    @staticmethod
    def _parse_model(content: str) -> AgentModel:
        """解析 Model 节"""
        model = AgentModel()
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            match = re.match(r'-\s+(\w+):\s*(.+)', line)
            if match:
                key, value = match.group(1).lower(), match.group(2).strip()
                if key == 'provider':
                    model.provider = value
                elif key == 'model':
                    model.model = value
                elif key == 'base_url':
                    model.base_url = value
                elif key == 'api_key':
                    model.api_key = value
                elif key == 'temperature':
                    try:
                        model.temperature = float(value)
                    except ValueError:
                        pass
                elif key == 'max_tokens':
                    try:
                        model.max_tokens = int(value)
                    except ValueError:
                        pass
        return model

    @staticmethod
    def _parse_list(content: str) -> list[str]:
        """解析列表项（Skills、Tools）"""
        items = []
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('- '):
                item = line[2:].strip()
                # 支持注释: - tdd  # 测试驱动
                if '#' in item:
                    item = item.split('#')[0].strip()
                if item:
                    items.append(item)
        return items

    @staticmethod
    def _parse_collaboration(content: str) -> AgentCollaboration:
        """解析 Collaboration 节"""
        collab = AgentCollaboration()
        current_subsection = None

        for line in content.split('\n'):
            stripped = line.strip()

            # 检测子节标题 ### Can Call 等
            sub_match = re.match(r'^###\s+(.+)', stripped)
            if sub_match:
                current_subsection = sub_match.group(1).strip().lower()
                continue

            # 解析联动项
            if stripped.startswith('- ') and current_subsection:
                item = stripped[2:].strip()
                # 格式: agent_id: "描述"
                match = re.match(r'(\w+):\s*"(.+)"', item)
                if match:
                    agent_id = match.group(1)
                    desc = match.group(2)
                    entry = {"agent": agent_id, "description": desc}

                    if "can call" in current_subsection:
                        collab.can_call.append(entry)
                    elif "can be called" in current_subsection:
                        collab.can_be_called_by.append(entry)
                    elif "data flow" in current_subsection:
                        # 格式: input: xxx (来自yyy)
                        flow_match = re.match(r'(input|output):\s*(\w+)\s*(?:\((.+)\))?', item)
                        if flow_match:
                            collab.data_flow.append({
                                "direction": flow_match.group(1),
                                "name": flow_match.group(2),
                                "source": flow_match.group(3) or ""
                            })

        return collab

    @staticmethod
    def _parse_constraints(content: str) -> dict[str, Any]:
        """解析 Constraints 节"""
        constraints = {}
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('- '):
                match = re.match(r'-\s+(\w+):\s*(.+)', line)
                if match:
                    key = match.group(1)
                    value = match.group(2).strip()
                    # 尝试解析数字和列表
                    try:
                        if value.startswith('[') and value.endswith(']'):
                            # 简单列表解析
                            value = [v.strip().strip('"\'') for v in value[1:-1].split(',')]
                        elif value.isdigit():
                            value = int(value)
                        elif value.lower() in ('true', 'false'):
                            value = value.lower() == 'true'
                    except Exception:
                        pass
                    constraints[key] = value
        return constraints


class AgentLoader:
    """加载和管理 Agent 目录"""

    def __init__(self, agents_dir: str):
        self.agents_dir = Path(agents_dir)

    def list_agents(self) -> list[str]:
        """列出所有可用的 Agent"""
        agents = []
        if not self.agents_dir.exists():
            return agents

        for item in sorted(self.agents_dir.iterdir()):
            if item.is_dir() and (item / "Agent.md").exists():
                agents.append(item.name)

        return agents

    def load(self, agent_id: str) -> Optional[AgentConfig]:
        """加载指定的 Agent"""
        agent_dir = self.agents_dir / agent_id
        agent_md = agent_dir / "Agent.md"

        if not agent_md.exists():
            return None

        content = agent_md.read_text(encoding="utf-8")
        config = AgentMdParser.parse(content, str(agent_dir))

        # 如果 Identity.id 为空，使用目录名
        if not config.identity.id:
            config.identity.id = agent_id

        return config

    def load_all(self) -> dict[str, AgentConfig]:
        """加载所有 Agent"""
        agents = {}
        for agent_id in self.list_agents():
            config = self.load(agent_id)
            if config:
                agents[agent_id] = config
        return agents

    def get_installed_skills(self, agent_id: str) -> list[str]:
        """获取 Agent 已安装的技能列表"""
        skills_dir = self.agents_dir / agent_id / "skills"
        if not skills_dir.exists():
            return []

        skills = []
        for item in sorted(skills_dir.iterdir()):
            if item.is_dir() and (item / "skill.json").exists():
                skills.append(item.name)

        return skills

    def create_agent(self, agent_id: str, name: str, role: str = "worker",
                     icon: str = "🤖", model: str = "mimo-v2.5-pro") -> str:
        """创建新 Agent 目录和 Agent.md"""
        agent_dir = self.agents_dir / agent_id
        agent_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        (agent_dir / "skills").mkdir(exist_ok=True)
        (agent_dir / "tools").mkdir(exist_ok=True)

        # 生成 Agent.md
        agent_md = f"""# Agent: {name}

## Identity
- id: {agent_id}
- name: {name}
- icon: {icon}
- role: {role}
- version: 1.0.0

## Model
- provider: xiaomi
- model: {model}
- temperature: 0.7
- max_tokens: 4096

## System Prompt

You are {name}. Define your role and capabilities here.

## Skills

<!-- Add skills here, one per line -->
<!-- - tdd -->
<!-- - code_review -->

## Tools

<!-- Add custom tool scripts here -->
<!-- - tools/my_tool.py -->

## Collaboration

### Can Call
<!-- Define which agents you can call -->

### Can Be Called By
<!-- Define which agents can call you -->

### Data Flow
<!-- Define data flow -->

## Constraints
<!-- Define constraints -->
"""
        (agent_dir / "Agent.md").write_text(agent_md, encoding="utf-8")

        return str(agent_dir)

    def build_communication_graph(self) -> dict[str, list[str]]:
        """构建 Agent 通信图（从所有 Agent 的 Collaboration 中提取）"""
        graph: dict[str, list[str]] = {}
        agents = self.load_all()

        for agent_id, config in agents.items():
            if agent_id not in graph:
                graph[agent_id] = []

            for target in config.collaboration.can_call:
                target_id = target["agent"]
                if target_id not in graph[agent_id]:
                    graph[agent_id].append(target_id)

        return graph
