# AgentFlow 架构设计文档

> 模块化多Agent协作平台 — 让每个Agent成为独立个体，通过Skill扩展能力，通过Workflow定义协作

---

## 1. 核心理念

```
传统方式:  Agent 是代码中的一个类，修改需要改代码
AgentFlow: Agent 是一个目录，包含 Agent.md + Skills + Tools，修改只需编辑文件
```

**三个核心概念：**

| 概念 | 载体 | 类比 |
|------|------|------|
| Agent | 目录 + Agent.md | 一个人（有简历、技能、工具箱） |
| Skill | 目录 + skill.json + 脚本 | 一个技能包（可安装、可分享） |
| Workflow | YAML 文件 | 一份工作流程图（谁做什么、怎么配合） |

---

## 2. 目录结构

```
agentflow/
├── agents/                      # Agent 仓库（每个Agent独立目录）
│   ├── brain/
│   │   ├── Agent.md             # Agent 人设、能力、联动声明
│   │   ├── skills/              # 已安装的技能
│   │   └── tools/               # Agent 自定义工具
│   ├── coder/
│   │   ├── Agent.md
│   │   ├── skills/
│   │   └── tools/
│   └── ...
│
├── skills/                      # 技能仓库（全局，可被Agent安装引用）
│   ├── code_review/
│   │   ├── skill.json           # 技能元数据
│   │   ├── README.md
│   │   ├── tools/               # 工具脚本
│   │   └── tests/
│   └── ...
│
├── workflows/                   # 工作流仓库
│   ├── default_pipeline.yaml
│   └── custom_flow.yaml
│
├── packages/                    # 本地包缓存
│   └── cache/
│
├── web/                         # Web GUI
├── agentflow/                   # 核心引擎
└── cli/                         # 命令行工具
```

---

## 3. Agent.md 规范

```markdown
# Agent: Coder

## Identity
- id: coder
- name: 代码工匠
- icon: 💻
- role: worker
- version: 1.0.0

## Model
- provider: xiaomi
- model: mimo-v2.5-pro
- temperature: 0.3
- max_tokens: 8192

## System Prompt

You are Coder, a senior software engineer.
Write clean, well-documented code with type hints.

## Skills
- tdd
- refactor
- code_generation@1.2.0

## Tools
- tools/my_formatter.py

## Collaboration

### Can Call
- tester: "写完代码后请Tester测试"
- reviewer: "写完代码后请Reviewer审查"

### Can Be Called By
- brain: "Brain分配编码任务给我"

### Data Flow
- input: task_description (来自brain)
- output: code_result (发给tester, reviewer)
```

---

## 4. Skill 包管理器

### 安装来源

```bash
# 从本地目录
agentflow skill install ./my_skill/

# 从 URL
agentflow skill install https://skills.example.com/code_review.zip

# 从 Git
agentflow skill install github:agentflow-skills/tdd

# 从 npm
agentflow skill install @agentflow/code_review
```

### skill.json 规范

```json
{
  "id": "code_review",
  "name": "代码审查",
  "version": "1.2.0",
  "description": "自动代码质量检查",
  "author": "agentflow-team",
  "license": "MIT",
  "category": "quality",
  "icon": "🔍",
  "tools": [
    {
      "name": "analyze_code",
      "description": "分析代码质量",
      "script": "tools/analyze.py",
      "parameters": {
        "type": "object",
        "properties": {
          "file_path": {"type": "string"}
        },
        "required": ["file_path"]
      }
    }
  ],
  "dependencies": {},
  "compatibility": {"agentflow": ">=0.1.0"}
}
```

---

## 5. Workflow 规范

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

  - id: fix
    agent: coder
    action: fix
    input: review_result
    condition: "review_result.has_issues"
    goto: test

data_flow:
  tasks: {type: json_array, from: plan, to: [implement]}
  code: {type: code, from: implement, to: [test, review]}
```

---

## 6. CLI 设计

```bash
# Agent 管理
agentflow agent list
agentflow agent create <name>
agentflow agent info <name>
agentflow agent link <from> <to>

# Skill 管理
agentflow skill list
agentflow skill install <source>
agentflow skill uninstall <name>
agentflow skill create <name>

# Workflow 管理
agentflow workflow list
agentflow workflow run <name>
agentflow workflow create <name>

# 项目管理
agentflow init
agentflow run
agentflow status
```

---

## 7. 技术路线

### Phase 1: Agent 独立化
- [ ] Agent.md 解析器
- [ ] Agent 目录结构
- [ ] Agent 加载器

### Phase 2: 包管理器
- [ ] URL 下载安装
- [ ] Git 仓库安装
- [ ] npm 包安装
- [ ] 版本管理

### Phase 3: 工作流引擎
- [ ] YAML 解析
- [ ] 执行引擎
- [ ] 条件分支

### Phase 4: GUI 完善
- [ ] Agent 可视化编辑
- [ ] 技能市场
- [ ] 工作流设计器

---

## 8. 设计原则

1. **文件即配置** — 可版本控制
2. **约定优于配置** — 合理默认值
3. **渐进式复杂度** — 简单用法简单
4. **可组合性** — 自由组合
5. **开源友好** — 标准格式
