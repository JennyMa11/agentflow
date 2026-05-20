# 🤖 AgentFlow

> 模块化多 Agent 协作平台 — 让每个 Agent 成为独立个体，通过 Skill 扩展能力，通过 Workflow 定义协作

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## ✨ 特性

- 🧩 **模块化设计** — Agent、Skill、Workflow 都是独立模块，可自由组合
- 📝 **Agent.md 驱动** — 每个 Agent 通过 Markdown 文件定义人设、技能、联动关系
- 📦 **包管理器** — 支持从本地、URL、Git、npm 安装 Skill
- 🔄 **工作流引擎** — YAML 定义多 Agent 协作流程
- 🌐 **Web GUI** — 暗色主题界面，实时可视化 Agent 执行过程
- 🛠️ **CLI 工具** — 命令行管理 Agent、Skill、Workflow

---

## 🚀 快速开始

### 安装

```bash
git clone https://github.com/your-username/agentflow.git
cd agentflow
pip install -e .
```

### 启动

```bash
# 方式 1: CLI
python cli/agentflow.py run

# 方式 2: 直接
python web/server.py
```

访问 http://localhost:8765

---

## 📁 项目结构

```
agentflow/
├── agents/                      # Agent 仓库（每个 Agent 独立目录）
│   ├── brain/
│   │   └── Agent.md             # Agent 人设、技能、联动声明
│   ├── coder/
│   ├── tester/
│   └── ...
│
├── skills/                      # 技能仓库（全局）
│   ├── code_review/
│   │   ├── skill.json           # 技能元数据
│   │   └── tools/               # 工具脚本
│   └── tdd/
│
├── workflows/                   # 工作流仓库
│   └── default_pipeline.yaml
│
├── agentflow/                   # 核心引擎
│   ├── agent_loader.py          # Agent.md 解析器
│   ├── package_manager.py       # Skill 包管理器
│   └── workflow_engine.py       # 工作流引擎
│
└── cli/                         # 命令行工具
    └── agentflow.py
```

---

## 🧠 Agent 系统

每个 Agent 是一个独立目录，通过 `Agent.md` 定义自己：

```markdown
# Agent: Coder

## Identity
- id: coder
- name: 代码工匠
- icon: 💻
- role: worker

## Model
- provider: xiaomi
- model: mimo-v2.5-pro
- temperature: 0.3

## System Prompt

You are Coder, a senior software engineer.
Write clean, well-documented code with type hints.

## Skills
- tdd
- refactor
- code_generation@1.2.0

## Collaboration

### Can Call
- tester: "写完代码后请Tester测试"
- reviewer: "写完代码后请Reviewer审查"

### Can Be Called By
- brain: "Brain分配编码任务给我"
```

### 内置 Agent

| Agent | 角色 | 描述 |
|-------|------|------|
| 🧠 Brain | orchestrator | 任务规划与分解 |
| 💻 Coder | worker | 代码实现 |
| 🧪 Tester | worker | 测试编写 |
| 🔍 Reviewer | worker | 代码审查 |
| ⚔️ Debater | worker | 方案辩论 |
| 📚 Researcher | worker | 技术调研 |

---

## 📦 Skill 系统

### 安装来源

```bash
# 从本地目录
agentflow skill install ./my_skill/

# 从 URL
agentflow skill install https://example.com/skill.zip

# 从 Git
agentflow skill install github:agentflow-skills/tdd

# 从 npm
agentflow skill install @agentflow/code_review

# 安装到指定 Agent
agentflow skill install ./skills/tdd --agent coder
```

### skill.json 规范

```json
{
  "id": "code_review",
  "name": "代码审查",
  "version": "1.2.0",
  "description": "自动代码质量检查",
  "icon": "🔍",
  "tools": [
    {
      "name": "analyze_code",
      "description": "分析代码质量",
      "script": "tools/analyze.py"
    }
  ]
}
```

### 创建 Skill

```bash
# 创建模板
agentflow skill create my_skill

# 编辑 skill.json 和工具脚本
vim skills/my_skill/skill.json

# 安装到 Agent
agentflow skill install ./skills/my_skill --agent coder
```

---

## 🔄 Workflow 系统

### YAML 格式

```yaml
name: 代码审查流程
description: 编码→测试→审查→修复

agents: [brain, coder, tester, reviewer]

steps:
  - id: plan
    agent: brain
    action: decompose
    output: tasks

  - id: implement
    agent: coder
    action: execute
    input: tasks
    output: code

  - id: test
    agent: tester
    action: execute
    input: code
    output: test_result

  - id: review
    agent: reviewer
    action: execute
    input: [code, test_result]
    output: review_result
```

### 内置模式

```bash
# 流水线模式
agentflow workflow run default_pipeline

# 辩论模式
agentflow workflow run debate_flow

# 反思模式
agentflow workflow run reflection_flow
```

---

## 🛠️ CLI 命令

### Agent 管理

```bash
agentflow agent list                    # 列出所有 Agent
agentflow agent info <name>             # 查看 Agent 详情
agentflow agent create <name>           # 创建新 Agent
agentflow agent link <from> <to>        # 建立 Agent 联动
```

### Skill 管理

```bash
agentflow skill list                    # 列出已安装技能
agentflow skill install <source>        # 安装技能
agentflow skill uninstall <name>        # 卸载技能
agentflow skill create <name>           # 创建技能模板
agentflow skill run <id> <tool>         # 运行技能工具
```

### Workflow 管理

```bash
agentflow workflow list                 # 列出工作流
agentflow workflow run <name>           # 运行工作流
agentflow workflow create <name>        # 创建工作流
```

---

## 🌐 Web API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/agents` | 获取 Agent 配置 |
| GET | `/api/skills` | 列出已安装技能 |
| GET | `/api/workflows` | 列出工作流 |
| POST | `/api/chat` | 发送消息（SSE 流式响应） |
| POST | `/api/skills/import` | 导入技能 |
| POST | `/api/pipeline/start` | 启动流水线 |

---

## 🤝 贡献

欢迎贡献 Skill 和 Agent！

### 贡献 Skill

1. Fork 本仓库
2. 创建你的 Skill: `agentflow skill create my_skill`
3. 编写工具脚本
4. 提交 PR

### 贡献 Agent

1. 创建 Agent: `agentflow agent create my_agent`
2. 编辑 `Agent.md`
3. 安装所需 Skill
4. 提交 PR

---

## 📄 License

MIT License

---

## 🙏 致谢

- [OpenAI](https://openai.com/) — API 格式参考
- [Marked](https://marked.js.org/) — Markdown 渲染
- [Highlight.js](https://highlightjs.org/) — 代码高亮
