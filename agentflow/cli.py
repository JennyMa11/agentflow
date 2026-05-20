"""AgentFlow CLI — 统一命令行入口

Usage:
    agentflow run                          # 启动 Web 服务器
    agentflow init                         # 初始化项目

    agentflow agent list                   # 列出所有 Agent
    agentflow agent create <name>          # 创建新 Agent
    agentflow agent info <name>            # 查看 Agent 详情
    agentflow agent link <from> <to>       # 建立 Agent 联动

    agentflow skill list                   # 列出已安装技能
    agentflow skill install <source>       # 安装技能
    agentflow skill uninstall <name>       # 卸载技能
    agentflow skill create <name>          # 创建技能模板
    agentflow skill run <id> <tool>        # 运行技能工具

    agentflow workflow list                # 列出工作流
    agentflow workflow run <name>          # 运行工作流
"""

import argparse
import json
import logging
import sys
from pathlib import Path

logger = logging.getLogger("agentflow")

# ── Resolve paths relative to project root ──
PROJECT_ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = PROJECT_ROOT / "agents"
SKILLS_DIR = PROJECT_ROOT / "skills"
WORKFLOWS_DIR = PROJECT_ROOT / "workflows"


def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )


# ════════════════════════════════════════════════════════════════
# Agent commands
# ════════════════════════════════════════════════════════════════

def cmd_agent_list(args: argparse.Namespace) -> None:
    from agentflow.agent_loader import AgentLoader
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


def cmd_agent_info(args: argparse.Namespace) -> None:
    from agentflow.agent_loader import AgentLoader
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
    print("Model:")
    print(f"  Provider: {config.model.provider}")
    print(f"  Model: {config.model.model}")
    print(f"  Temperature: {config.model.temperature}")
    print()
    print(f"Skills ({len(config.skills)}):")
    for skill in config.skills:
        print(f"  - {skill}")
    print()
    print("Collaboration:")
    if config.collaboration.can_call:
        print("  Can Call:")
        for target in config.collaboration.can_call:
            print(f"    -> {target['agent']}: {target['description']}")
    if config.collaboration.can_be_called_by:
        print("  Can Be Called By:")
        for source in config.collaboration.can_be_called_by:
            print(f"    <- {source['agent']}: {source['description']}")


def cmd_agent_create(args: argparse.Namespace) -> None:
    from agentflow.agent_loader import AgentLoader
    loader = AgentLoader(str(AGENTS_DIR))

    if args.name in loader.list_agents():
        print(f"Agent '{args.name}' already exists")
        sys.exit(1)

    name = args.display_name or args.name.replace("_", " ").title()
    path = loader.create_agent(args.name, name, args.role, args.icon)

    print(f"Agent created: {args.name}")
    print(f"  Path: {path}")
    print(f"  Edit: {path}/Agent.md")


def cmd_agent_link(args: argparse.Namespace) -> None:
    from agentflow.agent_loader import AgentLoader
    loader = AgentLoader(str(AGENTS_DIR))

    if args.from_agent not in loader.list_agents():
        print(f"Agent '{args.from_agent}' not found")
        sys.exit(1)
    if args.to_agent not in loader.list_agents():
        print(f"Agent '{args.to_agent}' not found")
        sys.exit(1)

    agent_md = AGENTS_DIR / args.from_agent / "Agent.md"
    content = agent_md.read_text(encoding="utf-8")

    if "### Can Call" in content:
        lines = content.split("\n")
        new_lines = []
        in_can_call = False
        for line in lines:
            new_lines.append(line)
            if "### Can Call" in line:
                in_can_call = True
            elif in_can_call and line.strip() == "":
                new_lines.insert(-1, f'- {args.to_agent}: "{args.description or "协作"}"')
                in_can_call = False
        content = "\n".join(new_lines)

    agent_md.write_text(content, encoding="utf-8")
    print(f"Linked {args.from_agent} -> {args.to_agent}")


# ════════════════════════════════════════════════════════════════
# Skill commands
# ════════════════════════════════════════════════════════════════

def cmd_skill_list(args: argparse.Namespace) -> None:
    from agentflow.package_manager import PackageManager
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
        icon = skill.get("icon", "")
        name = skill.get("name", skill.get("id"))
        version = skill.get("version", "")
        tools_count = len(skill.get("tools", []))
        print(f"  {icon} {skill['id']}@{version}")
        print(f"     {name}")
        print(f"     Tools: {tools_count}")
        print()


def cmd_skill_install(args: argparse.Namespace) -> None:
    from agentflow.package_manager import PackageManager
    manager = PackageManager(str(SKILLS_DIR))

    print(f"Installing skill from: {args.source}")
    if args.agent:
        print(f"  Target agent: {args.agent}")

    result = manager.install(args.source, args.agent, args.version, args.force)

    if result["success"]:
        print(f"\nSkill installed: {result['skill_id']}")
        print(f"  Path: {result['path']}")
        if result.get("agent_id"):
            print(f"  Agent: {result['agent_id']}")
    else:
        print(f"\nInstall failed: {result['error']}")
        sys.exit(1)


def cmd_skill_uninstall(args: argparse.Namespace) -> None:
    from agentflow.package_manager import PackageManager
    manager = PackageManager(str(SKILLS_DIR))

    if not args.yes:
        response = input(f"Uninstall skill '{args.name}'? (y/N): ").strip().lower()
        if response != "y":
            print("Cancelled.")
            return

    result = manager.uninstall(args.name)
    if result["success"]:
        print(f"Skill uninstalled: {args.name}")
    else:
        print(f"Uninstall failed: {result['error']}")
        sys.exit(1)


def cmd_skill_create(args: argparse.Namespace) -> None:
    from agentflow.skill_manager import SkillManager
    manager = SkillManager()
    result = manager.create_skill_template(
        args.name, args.display_name or args.name, args.description or ""
    )

    if result["success"]:
        print(f"Skill template created: {args.name}")
        print(f"  Path: {result['path']}")
        print("\nNext steps:")
        print(f"  1. Edit {result['path']}/skill.json")
        print(f"  2. Add tool scripts to {result['path']}/tools/")
        print(f"  3. Install to agent: agentflow skill install {result['path']} --agent <agent_id>")
    else:
        print(f"Creation failed: {result['error']}")
        sys.exit(1)


def cmd_skill_run(args: argparse.Namespace) -> None:
    from agentflow.package_manager import PackageManager
    manager = PackageManager(str(SKILLS_DIR))

    arguments = {}
    if args.args:
        try:
            arguments = json.loads(args.args)
        except json.JSONDecodeError:
            for arg in args.args.split(","):
                if "=" in arg:
                    key, value = arg.split("=", 1)
                    arguments[key.strip()] = value.strip()

    workspace_path = args.workspace or str(Path.cwd())
    print(f"Running: {args.skill_id}/{args.tool}")
    print(f"Arguments: {json.dumps(arguments, indent=2)}")
    print("-" * 50)

    from agentflow.skill_manager import SkillManager
    skill_manager = SkillManager()
    result = skill_manager.execute_skill_tool(args.skill_id, args.tool, arguments, workspace_path)

    if "error" in result:
        print(f"\nError: {result['error']}")
        sys.exit(1)

    if result.get("success"):
        print("\nTool executed successfully!")
        print(json.dumps(result.get("output", {}), indent=2, ensure_ascii=False))
    else:
        print("\nTool execution failed")
        if result.get("stderr"):
            print(result["stderr"])
        sys.exit(1)


# ════════════════════════════════════════════════════════════════
# Workflow commands
# ════════════════════════════════════════════════════════════════

def cmd_workflow_list(args: argparse.Namespace) -> None:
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
        print(f"  {wf_path.stem}")
        print(f"     Path: {wf_path}")


def cmd_workflow_run(args: argparse.Namespace) -> None:
    from agentflow.workflow_engine import WorkflowEngine
    from agentflow.models import AgentConfig
    from agentflow.workspace import Workspace
    from agentflow.agent_loader import AgentLoader

    wf_path = WORKFLOWS_DIR / f"{args.name}.yaml"
    if not wf_path.exists():
        wf_path = WORKFLOWS_DIR / f"{args.name}.yml"
    if not wf_path.exists():
        print(f"Workflow '{args.name}' not found")
        sys.exit(1)

    loader = AgentLoader(str(AGENTS_DIR))
    agents = loader.load_all()

    agent_configs = {}
    for agent_id, config in agents.items():
        agent_configs[agent_id] = AgentConfig(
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

    workspace = Workspace(args.workspace or str(Path.cwd()))
    engine = WorkflowEngine(agent_configs, workspace)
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
            print(f"\n> {message}")
        elif event_type == "agent_delta":
            print(message, end="", flush=True)
        elif event_type == "step_done":
            print(f"\n  Done: {message}")
        elif event_type == "step_error":
            print(f"\n  Error: {message}")
        elif event_type == "workflow_done":
            print(f"\n{message}")


# ════════════════════════════════════════════════════════════════
# Project commands
# ════════════════════════════════════════════════════════════════

def cmd_init(args: argparse.Namespace) -> None:
    """Initialize an AgentFlow project."""
    dirs = ["agents", "skills", "workflows", "packages/cache", "workspace"]
    for d in dirs:
        (PROJECT_ROOT / d).mkdir(parents=True, exist_ok=True)
    print("Project initialized!")
    print(f"  Agents:    {AGENTS_DIR}")
    print(f"  Skills:    {SKILLS_DIR}")
    print(f"  Workflows: {WORKFLOWS_DIR}")


def cmd_run(args: argparse.Namespace) -> None:
    """Start the web server."""
    server_script = PROJECT_ROOT / "web" / "server.py"
    if not server_script.exists():
        print(f"Error: web/server.py not found at {server_script}", file=sys.stderr)
        sys.exit(1)

    # Import and run the web server module
    import importlib.util
    spec = importlib.util.spec_from_file_location("agentflow_web_server", str(server_script))
    module = importlib.util.module_from_spec(spec)
    module.HOST = args.host
    module.PORT = args.port
    spec.loader.exec_module(module)
    module.main(host=args.host, port=args.port)


# ════════════════════════════════════════════════════════════════
# Argument parser
# ════════════════════════════════════════════════════════════════

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentflow",
        description="AgentFlow -- Multi-Agent Coding Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # ── agent ──
    agent_parser = subparsers.add_parser("agent", help="Agent management")
    agent_sub = agent_parser.add_subparsers(dest="subcommand")

    agent_sub.add_parser("list", help="List all agents")

    info_p = agent_sub.add_parser("info", help="Show agent details")
    info_p.add_argument("name", help="Agent ID")

    create_p = agent_sub.add_parser("create", help="Create new agent")
    create_p.add_argument("name", help="Agent ID")
    create_p.add_argument("--display-name", "-n", help="Display name")
    create_p.add_argument("--role", "-r", default="worker", help="Role (orchestrator/worker)")
    create_p.add_argument("--icon", "-i", default="\U0001f916", help="Icon emoji")

    link_p = agent_sub.add_parser("link", help="Link agents for collaboration")
    link_p.add_argument("from_agent", help="Source agent ID")
    link_p.add_argument("to_agent", help="Target agent ID")
    link_p.add_argument("--description", "-d", help="Link description")

    # ── skill ──
    skill_parser = subparsers.add_parser("skill", help="Skill management")
    skill_sub = skill_parser.add_subparsers(dest="subcommand")

    skill_sub.add_parser("list", help="List installed skills")

    inst_p = skill_sub.add_parser("install", help="Install skill")
    inst_p.add_argument("source", help="Source (path/URL/Git/npm)")
    inst_p.add_argument("--agent", "-a", help="Install to agent")
    inst_p.add_argument("--version", "-V", help="Version")
    inst_p.add_argument("--force", "-f", action="store_true", help="Force overwrite")

    uninst_p = skill_sub.add_parser("uninstall", help="Uninstall skill")
    uninst_p.add_argument("name", help="Skill ID")
    uninst_p.add_argument("-y", "--yes", action="store_true", help="Skip confirmation")

    cr_p = skill_sub.add_parser("create", help="Create skill template")
    cr_p.add_argument("name", help="Skill ID")
    cr_p.add_argument("--display-name", "-n", help="Display name")
    cr_p.add_argument("--description", "-d", help="Description")

    run_p = skill_sub.add_parser("run", help="Run skill tool")
    run_p.add_argument("skill_id", help="Skill ID")
    run_p.add_argument("tool", help="Tool name")
    run_p.add_argument("--args", "-a", help="Arguments (JSON or key=value)")
    run_p.add_argument("--workspace", "-w", help="Workspace path")

    # ── workflow ──
    wf_parser = subparsers.add_parser("workflow", help="Workflow management")
    wf_sub = wf_parser.add_subparsers(dest="subcommand")

    wf_sub.add_parser("list", help="List workflows")

    wf_run_p = wf_sub.add_parser("run", help="Run workflow")
    wf_run_p.add_argument("name", help="Workflow name")
    wf_run_p.add_argument("--description", "-d", help="Task description")
    wf_run_p.add_argument("--workspace", "-w", help="Workspace path")

    # ── init / run ──
    subparsers.add_parser("init", help="Initialize project")

    run_parser = subparsers.add_parser("run", help="Start web server")
    run_parser.add_argument("--port", type=int, default=8765, help="Server port (default: 8765)")
    run_parser.add_argument("--host", default="0.0.0.0", help="Server host (default: 0.0.0.0)")

    return parser


# ════════════════════════════════════════════════════════════════
# Main entry
# ════════════════════════════════════════════════════════════════

def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    _setup_logging(args.verbose if hasattr(args, "verbose") else False)

    if not args.command:
        parser.print_help()
        return 1

    # Route to handler
    handlers = {
        ("agent", "list"): cmd_agent_list,
        ("agent", "info"): cmd_agent_info,
        ("agent", "create"): cmd_agent_create,
        ("agent", "link"): cmd_agent_link,
        ("skill", "list"): cmd_skill_list,
        ("skill", "install"): cmd_skill_install,
        ("skill", "uninstall"): cmd_skill_uninstall,
        ("skill", "create"): cmd_skill_create,
        ("skill", "run"): cmd_skill_run,
        ("workflow", "list"): cmd_workflow_list,
        ("workflow", "run"): cmd_workflow_run,
    }

    if args.command == "init":
        cmd_init(args)
    elif args.command == "run":
        cmd_run(args)
    else:
        key = (args.command, getattr(args, "subcommand", None))
        handler = handlers.get(key)
        if handler:
            handler(args)
        else:
            parser.print_help()
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
