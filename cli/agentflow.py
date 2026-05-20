#!/usr/bin/env python3
"""AgentFlow CLI — 统一命令行入口

Usage:
    agentflow agent list                # 列出所有 Agent
    agentflow agent create <name>       # 创建新 Agent
    agentflow agent info <name>         # 查看 Agent 详情
    agentflow agent link <from> <to>    # 建立 Agent 联动
    
    agentflow skill list                # 列出已安装技能
    agentflow skill install <source>    # 安装技能
    agentflow skill uninstall <name>    # 卸载技能
    agentflow skill create <name>       # 创建技能模板
    agentflow skill run <id> <tool>     # 运行技能工具
    
    agentflow workflow list             # 列出工作流
    agentflow workflow run <name>       # 运行工作流
    
    agentflow run                       # 启动 Web 服务器
    agentflow init                      # 初始化项目
"""

import argparse
import json
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agentflow.agent_loader import AgentLoader
from agentflow.package_manager import PackageManager
from agentflow.skill_manager import SkillManager


# 默认路径
BASE_DIR = Path(__file__).parent.parent
AGENTS_DIR = BASE_DIR / "agents"
SKILLS_DIR = BASE_DIR / "skills"
WORKFLOWS_DIR = BASE_DIR / "workflows"


# ════════════════════════════════════════════════════════════════
# Agent 命令
# ════════════════════════════════════════════════════════════════

def agent_list(args):
    """列出所有 Agent"""
    loader = AgentLoader(str(AGENTS_DIR))
    agents = loader.list_agents()

    if not agents:
        print("No agents found. Create one with: agentflow agent create <name>")
        return

    print(f"Agents ({len(agents)}):")
    print("-" * 50)

    for agent_id in agents:
        config = loader.load(agent_id)
        if config:
            skills = loader.get_installed_skills(agent_id)
            print(f"  {config.icon} {config.identity.name:15} ({agent_id})")
            print(f"     Role: {config.identity.role}")
            print(f"     Skills: {len(skills)}")
            print(f"     Model: {config.model.model}")
            print()


def agent_info(args):
    """查看 Agent 详情"""
    loader = AgentLoader(str(AGENTS_DIR))
    config = loader.load(args.name)

    if not config:
        print(f"Agent '{args.name}' not found")
        sys.exit(1)

    print(f"Agent: {config.identity.name}")
    print("=" * 50)
    print(f"  ID: {config.id}")
    print(f"  Name: {config.identity.name}")
    print(f"  Icon: {config.icon}")
    print(f"  Role: {config.identity.role}")
    print(f"  Version: {config.identity.version}")
    print(f"  Path: {config.path}")
    print()
    print(f"Model:")
    print(f"  Provider: {config.model.provider}")
    print(f"  Model: {config.model.model}")
    print(f"  Temperature: {config.model.temperature}")
    print()
    print(f"Skills ({len(config.skills)}):")
    for skill in config.skills:
        print(f"  - {skill}")
    print()
    print(f"Collaboration:")
    if config.collaboration.can_call:
        print(f"  Can Call:")
        for target in config.collaboration.can_call:
            print(f"    → {target['agent']}: {target['description']}")
    if config.collaboration.can_be_called_by:
        print(f"  Can Be Called By:")
        for source in config.collaboration.can_be_called_by:
            print(f"    ← {source['agent']}: {source['description']}")


def agent_create(args):
    """创建新 Agent"""
    loader = AgentLoader(str(AGENTS_DIR))

    # 检查是否已存在
    if args.name in loader.list_agents():
        print(f"Agent '{args.name}' already exists")
        sys.exit(1)

    name = args.display_name or args.name.replace('_', ' ').title()
    path = loader.create_agent(args.name, name, args.role, args.icon)

    print(f"✓ Agent created: {args.name}")
    print(f"  Path: {path}")
    print(f"  Edit: {path}/Agent.md")


def agent_link(args):
    """建立 Agent 联动关系"""
    loader = AgentLoader(str(AGENTS_DIR))

    # 验证两个 Agent 都存在
    if args.from_agent not in loader.list_agents():
        print(f"Agent '{args.from_agent}' not found")
        sys.exit(1)
    if args.to_agent not in loader.list_agents():
        print(f"Agent '{args.to_agent}' not found")
        sys.exit(1)

    # 读取并修改 Agent.md
    agent_md = AGENTS_DIR / args.from_agent / "Agent.md"
    content = agent_md.read_text(encoding="utf-8")

    # 添加联动
    if "### Can Call" in content:
        # 在 Can Call 部分添加
        lines = content.split('\n')
        new_lines = []
        in_can_call = False

        for line in lines:
            new_lines.append(line)
            if "### Can Call" in line:
                in_can_call = True
            elif in_can_call and line.strip() == '':
                # 空行，添加新的联动
                new_lines.insert(-1, f"- {args.to_agent}: \"{args.description or '协作'}\"")
                in_can_call = False

        content = '\n'.join(new_lines)

    agent_md.write_text(content, encoding="utf-8")

    print(f"✓ Linked {args.from_agent} → {args.to_agent}")


# ════════════════════════════════════════════════════════════════
# Skill 命令
# ════════════════════════════════════════════════════════════════

def skill_list(args):
    """列出已安装技能"""
    manager = PackageManager(str(SKILLS_DIR))
    skills = manager.list_installed()

    if not skills:
        print("No skills installed.")
        print("\nInstall a skill:")
        print("  agentflow skill install ./my_skill/")
        print("  agentflow skill install https://example.com/skill.zip")
        return

    print(f"Installed Skills ({len(skills)}):")
    print("-" * 50)

    for skill in skills:
        icon = skill.get("icon", "🔧")
        name = skill.get("name", skill.get("id"))
        version = skill.get("version", "")
        tools_count = len(skill.get("tools", []))
        print(f"  {icon} {skill['id']}@{version}")
        print(f"     {name}")
        print(f"     Tools: {tools_count}")
        print()


def skill_install(args):
    """安装技能"""
    manager = PackageManager(str(SKILLS_DIR))
    agent_loader = AgentLoader(str(AGENTS_DIR))

    print(f"Installing skill from: {args.source}")
    if args.agent:
        print(f"  Target agent: {args.agent}")

    result = manager.install(args.source, args.agent, args.version, args.force)

    if result["success"]:
        print(f"\n✓ Skill installed: {result['skill_id']}")
        print(f"  Path: {result['path']}")
        if result.get("agent_id"):
            print(f"  Agent: {result['agent_id']}")
    else:
        print(f"\n✗ Install failed: {result['error']}")
        sys.exit(1)


def skill_uninstall(args):
    """卸载技能"""
    manager = PackageManager(str(SKILLS_DIR))

    if not args.yes:
        response = input(f"Uninstall skill '{args.name}'? (y/N): ").strip().lower()
        if response != 'y':
            print("Cancelled.")
            return

    result = manager.uninstall(args.name)

    if result["success"]:
        print(f"✓ Skill uninstalled: {args.name}")
    else:
        print(f"✗ Uninstall failed: {result['error']}")
        sys.exit(1)


def skill_create(args):
    """创建技能模板"""
    manager = SkillManager()
    result = manager.create_skill_template(args.name, args.display_name or args.name,
                                           args.description or "")

    if result["success"]:
        print(f"✓ Skill template created: {args.name}")
        print(f"  Path: {result['path']}")
        print(f"\nNext steps:")
        print(f"  1. Edit {result['path']}/skill.json")
        print(f"  2. Add tool scripts to {result['path']}/tools/")
        print(f"  3. Install to agent: agentflow skill install {result['path']} --agent <agent_id>")
    else:
        print(f"✗ Creation failed: {result['error']}")
        sys.exit(1)


def skill_run(args):
    """运行技能工具"""
    manager = PackageManager(str(SKILLS_DIR))

    # 解析参数
    arguments = {}
    if args.args:
        try:
            arguments = json.loads(args.args)
        except json.JSONDecodeError:
            for arg in args.args.split(","):
                if "=" in arg:
                    key, value = arg.split("=", 1)
                    arguments[key.strip()] = value.strip()

    # 获取工作空间路径
    workspace_path = args.workspace or str(Path.cwd())

    print(f"Running: {args.skill_id}/{args.tool}")
    print(f"Arguments: {json.dumps(arguments, indent=2)}")
    print("-" * 50)

    # 使用 SkillManager 执行
    skill_manager = SkillManager()
    result = skill_manager.execute_skill_tool(args.skill_id, args.tool,
                                               arguments, workspace_path)

    if "error" in result:
        print(f"\n✗ Error: {result['error']}")
        sys.exit(1)

    if result.get("success"):
        print(f"\n✓ Tool executed successfully!")
        print(json.dumps(result.get("output", {}), indent=2, ensure_ascii=False))
    else:
        print(f"\n✗ Tool execution failed")
        if result.get("stderr"):
            print(result["stderr"])
        sys.exit(1)


# ════════════════════════════════════════════════════════════════
# Workflow 命令
# ════════════════════════════════════════════════════════════════

def workflow_list(args):
    """列出工作流"""
    workflows = []
    if WORKFLOWS_DIR.exists():
        for f in sorted(WORKFLOWS_DIR.glob("*.yaml")):
            workflows.append(f)
        for f in sorted(WORKFLOWS_DIR.glob("*.yml")):
            workflows.append(f)

    if not workflows:
        print("No workflows found.")
        return

    print(f"Workflows ({len(workflows)}):")
    print("-" * 50)

    for wf_path in workflows:
        print(f"  📋 {wf_path.stem}")
        print(f"     Path: {wf_path}")


def workflow_run(args):
    """运行工作流"""
    from agentflow.workflow_engine import WorkflowEngine
    from agentflow.models import AgentConfig
    from agentflow.workspace import Workspace

    # 加载工作流
    wf_path = WORKFLOWS_DIR / f"{args.name}.yaml"
    if not wf_path.exists():
        wf_path = WORKFLOWS_DIR / f"{args.name}.yml"
    if not wf_path.exists():
        print(f"Workflow '{args.name}' not found")
        sys.exit(1)

    # 加载 Agents
    loader = AgentLoader(str(AGENTS_DIR))
    agents = loader.load_all()

    # 转换为 AgentConfig 格式
    agent_configs = {}
    for agent_id, config in agents.items():
        agent_config = AgentConfig(
            id=config.id,
            name=config.identity.name,
            role=config.identity.role,
            icon=config.icon,
            model=config.model.model,
            provider=config.model.provider,
            base_url=config.model.base_url,
            api_key=config.model.api_key,
            temperature=config.model.temperature,
            max_tokens=config.model.max_tokens,
            system_prompt=config.system_prompt,
            skills=config.skills,
        )
        agent_configs[agent_id] = agent_config

    # 创建工作空间和引擎
    workspace = Workspace(args.workspace or str(Path.cwd()))
    engine = WorkflowEngine(agent_configs, workspace)

    # 加载并执行工作流
    workflow = engine.load(str(wf_path))

    print(f"Running workflow: {workflow.name}")
    print(f"Description: {workflow.description}")
    print("=" * 50)

    for event in engine.run(workflow, args.description or ""):
        event_type = event.get("type", "")
        message = event.get("message", "")

        if event_type == "workflow_start":
            print(f"\n{message}")
        elif event_type == "step_start":
            print(f"\n▶ {message}")
        elif event_type == "agent_delta":
            print(message, end="", flush=True)
        elif event_type == "step_done":
            print(f"\n✅ {message}")
        elif event_type == "step_error":
            print(f"\n❌ {message}")
        elif event_type == "workflow_done":
            print(f"\n{message}")


# ════════════════════════════════════════════════════════════════
# 项目命令
# ════════════════════════════════════════════════════════════════

def cmd_init(args):
    """初始化项目"""
    # 创建目录结构
    dirs = ["agents", "skills", "workflows", "packages/cache", "workspace"]
    for d in dirs:
        (BASE_DIR / d).mkdir(parents=True, exist_ok=True)

    print("✓ Project initialized!")
    print(f"  Agents:    {AGENTS_DIR}")
    print(f"  Skills:    {SKILLS_DIR}")
    print(f"  Workflows: {WORKFLOWS_DIR}")


def cmd_run(args):
    """启动 Web 服务器"""
    import subprocess
    server_script = BASE_DIR / "web" / "server.py"
    subprocess.run([sys.executable, str(server_script)])


# ════════════════════════════════════════════════════════════════
# 主入口
# ════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="AgentFlow — Multi-Agent Coding Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # ── Agent 子命令 ──
    agent_parser = subparsers.add_parser("agent", help="Agent management")
    agent_sub = agent_parser.add_subparsers(dest="subcommand")

    # agent list
    agent_sub.add_parser("list", help="List all agents")

    # agent info
    info_parser = agent_sub.add_parser("info", help="Show agent details")
    info_parser.add_argument("name", help="Agent ID")

    # agent create
    create_parser = agent_sub.add_parser("create", help="Create new agent")
    create_parser.add_argument("name", help="Agent ID")
    create_parser.add_argument("--display-name", "-n", help="Display name")
    create_parser.add_argument("--role", "-r", default="worker", help="Role (orchestrator/worker)")
    create_parser.add_argument("--icon", "-i", default="🤖", help="Icon emoji")

    # agent link
    link_parser = agent_sub.add_parser("link", help="Link agents")
    link_parser.add_argument("from_agent", help="Source agent ID")
    link_parser.add_argument("to_agent", help="Target agent ID")
    link_parser.add_argument("--description", "-d", help="Link description")

    # ── Skill 子命令 ──
    skill_parser = subparsers.add_parser("skill", help="Skill management")
    skill_sub = skill_parser.add_subparsers(dest="subcommand")

    # skill list
    skill_sub.add_parser("list", help="List installed skills")

    # skill install
    install_parser = skill_sub.add_parser("install", help="Install skill")
    install_parser.add_argument("source", help="Source (path/URL/Git/npm)")
    install_parser.add_argument("--agent", "-a", help="Install to agent")
    install_parser.add_argument("--version", "-v", help="Version")
    install_parser.add_argument("--force", "-f", action="store_true", help="Force overwrite")

    # skill uninstall
    uninstall_parser = skill_sub.add_parser("uninstall", help="Uninstall skill")
    uninstall_parser.add_argument("name", help="Skill ID")
    uninstall_parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation")

    # skill create
    create_skill_parser = skill_sub.add_parser("create", help="Create skill template")
    create_skill_parser.add_argument("name", help="Skill ID")
    create_skill_parser.add_argument("--display-name", "-n", help="Display name")
    create_skill_parser.add_argument("--description", "-d", help="Description")

    # skill run
    run_parser = skill_sub.add_parser("run", help="Run skill tool")
    run_parser.add_argument("skill_id", help="Skill ID")
    run_parser.add_argument("tool", help="Tool name")
    run_parser.add_argument("--args", "-a", help="Arguments (JSON or key=value)")
    run_parser.add_argument("--workspace", "-w", help="Workspace path")

    # ── Workflow 子命令 ──
    wf_parser = subparsers.add_parser("workflow", help="Workflow management")
    wf_sub = wf_parser.add_subparsers(dest="subcommand")

    # workflow list
    wf_sub.add_parser("list", help="List workflows")

    # workflow run
    wf_run_parser = wf_sub.add_parser("run", help="Run workflow")
    wf_run_parser.add_argument("name", help="Workflow name")
    wf_run_parser.add_argument("--description", "-d", help="Task description")
    wf_run_parser.add_argument("--workspace", "-w", help="Workspace path")

    # ── 其他命令 ──
    subparsers.add_parser("init", help="Initialize project")
    subparsers.add_parser("run", help="Start web server")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # 路由到对应的处理函数
    if args.command == "agent":
        if args.subcommand == "list":
            agent_list(args)
        elif args.subcommand == "info":
            agent_info(args)
        elif args.subcommand == "create":
            agent_create(args)
        elif args.subcommand == "link":
            agent_link(args)
        else:
            agent_parser.print_help()

    elif args.command == "skill":
        if args.subcommand == "list":
            skill_list(args)
        elif args.subcommand == "install":
            skill_install(args)
        elif args.subcommand == "uninstall":
            skill_uninstall(args)
        elif args.subcommand == "create":
            skill_create(args)
        elif args.subcommand == "run":
            skill_run(args)
        else:
            skill_parser.print_help()

    elif args.command == "workflow":
        if args.subcommand == "list":
            workflow_list(args)
        elif args.subcommand == "run":
            workflow_run(args)
        else:
            wf_parser.print_help()

    elif args.command == "init":
        cmd_init(args)
    elif args.command == "run":
        cmd_run(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
