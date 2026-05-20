#!/usr/bin/env python3
"""AgentFlow Skill CLI — Import, manage, and execute skills.

Usage:
    python skill_cli.py list                    List installed skills
    python skill_cli.py import <path>           Import a skill
    python skill_cli.py import <path> --agent <id>  Import and assign to agent
    python skill_cli.py uninstall <skill_id>    Uninstall a skill
    python skill_cli.py create <id> <name>      Create skill template
    python skill_cli.py info <skill_id>         Show skill details
    python skill_cli.py run <skill_id> <tool>   Run a skill tool
"""

import argparse
import json
import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from agentflow.skill_manager import SkillManager


def cmd_list(args):
    """List installed skills."""
    manager = SkillManager()
    skills = manager.list_installed_skills()
    
    if not skills:
        print("No skills installed.")
        print("\nTo import a skill:")
        print("  python skill_cli.py import /path/to/skill")
        return
    
    print(f"Installed Skills ({len(skills)}):")
    print("-" * 60)
    
    for skill in skills:
        icon = skill.get("icon", "🔧")
        name = skill.get("name", skill.get("id"))
        desc = skill.get("description", "")[:50]
        tools_count = len(skill.get("tools", []))
        agents = skill.get("agents", [])
        
        print(f"  {icon} {skill['id']}")
        print(f"     Name: {name}")
        print(f"     Desc: {desc}")
        print(f"     Tools: {tools_count}")
        if agents:
            print(f"     Agents: {', '.join(agents)}")
        print()


def cmd_import(args):
    """Import a skill."""
    manager = SkillManager()
    
    print(f"Importing skill from: {args.path}")
    if args.agent:
        print(f"Assigning to agent: {args.agent}")
    
    result = manager.import_skill(
        source_path=args.path,
        agent_id=args.agent,
        overwrite=args.overwrite
    )
    
    if result["success"]:
        print(f"\n✓ Skill imported successfully!")
        print(f"  Skill ID: {result['skill_id']}")
        print(f"  Path: {result['path']}")
        if result.get("agent_id"):
            print(f"  Agent: {result['agent_id']}")
    else:
        print(f"\n✗ Import failed: {result['error']}")
        sys.exit(1)


def cmd_uninstall(args):
    """Uninstall a skill."""
    manager = SkillManager()
    
    skill_id = args.skill_id
    print(f"Uninstalling skill: {skill_id}")
    
    # Confirm
    if not args.yes:
        response = input("Are you sure? (y/N): ").strip().lower()
        if response != 'y':
            print("Cancelled.")
            return
    
    result = manager.uninstall_skill(skill_id)
    
    if result["success"]:
        print(f"\n✓ Skill '{skill_id}' uninstalled successfully!")
    else:
        print(f"\n✗ Uninstall failed: {result['error']}")
        sys.exit(1)


def cmd_create(args):
    """Create a skill template."""
    manager = SkillManager()
    
    skill_id = args.skill_id
    name = args.name
    description = args.description or ""
    
    print(f"Creating skill template: {skill_id}")
    
    result = manager.create_skill_template(skill_id, name, description)
    
    if result["success"]:
        print(f"\n✓ Skill template created!")
        print(f"  Skill ID: {result['skill_id']}")
        print(f"  Path: {result['path']}")
        print(f"\nNext steps:")
        print(f"  1. Edit {result['path']}/skill.json")
        print(f"  2. Add tool scripts to {result['path']}/")
        print(f"  3. Import to agent: python skill_cli.py import {result['path']} --agent <agent_id>")
    else:
        print(f"\n✗ Creation failed: {result['error']}")
        sys.exit(1)


def cmd_info(args):
    """Show skill details."""
    manager = SkillManager()
    
    skill_id = args.skill_id
    skill_path = manager.get_skill_path(skill_id)
    
    if not skill_path:
        print(f"✗ Skill '{skill_id}' not found")
        sys.exit(1)
    
    # Load skill config
    with open(skill_path / "skill.json", "r", encoding="utf-8") as f:
        config = json.load(f)
    
    print(f"Skill: {config.get('name', skill_id)}")
    print("=" * 60)
    print(f"  ID: {config.get('id')}")
    print(f"  Name: {config.get('name')}")
    print(f"  Description: {config.get('description')}")
    print(f"  Category: {config.get('category')}")
    print(f"  Version: {config.get('version', 'N/A')}")
    print(f"  Author: {config.get('author', 'N/A')}")
    print(f"  Path: {skill_path}")
    
    # Tools
    tools = config.get("tools", [])
    print(f"\nTools ({len(tools)}):")
    for tool in tools:
        print(f"  - {tool.get('name')}: {tool.get('description', '')[:60]}")
        if tool.get("script"):
            print(f"    Script: {tool['script']}")
    
    # Files
    print(f"\nFiles:")
    for f in sorted(skill_path.iterdir()):
        if f.name == "__pycache__":
            continue
        size = f.stat().st_size if f.is_file() else "-"
        print(f"  {f.name} ({size})")


def cmd_run(args):
    """Run a skill tool."""
    manager = SkillManager()
    
    skill_id = args.skill_id
    tool_name = args.tool
    
    # Parse arguments
    arguments = {}
    if args.args:
        try:
            arguments = json.loads(args.args)
        except json.JSONDecodeError:
            # Try parsing as key=value pairs
            for arg in args.args.split(","):
                if "=" in arg:
                    key, value = arg.split("=", 1)
                    arguments[key.strip()] = value.strip()
    
    # Get workspace path
    workspace_path = args.workspace or str(Path.cwd())
    
    print(f"Running tool: {skill_id}/{tool_name}")
    print(f"Arguments: {json.dumps(arguments, indent=2)}")
    print(f"Workspace: {workspace_path}")
    print("-" * 60)
    
    result = manager.execute_skill_tool(skill_id, tool_name, arguments, workspace_path)
    
    if "error" in result:
        print(f"\n✗ Error: {result['error']}")
        sys.exit(1)
    
    if result.get("success"):
        print(f"\n✓ Tool executed successfully!")
        print(f"\nOutput:")
        print(json.dumps(result.get("output", {}), indent=2, ensure_ascii=False))
    else:
        print(f"\n✗ Tool execution failed")
        if result.get("stderr"):
            print(f"\nStderr:")
            print(result["stderr"])
        sys.exit(1)


def cmd_export(args):
    """Export a skill to a zip file."""
    manager = SkillManager()
    
    skill_id = args.skill_id
    skill_path = manager.get_skill_path(skill_id)
    
    if not skill_path:
        print(f"✗ Skill '{skill_id}' not found")
        sys.exit(1)
    
    output = args.output or f"{skill_id}.zip"
    
    print(f"Exporting skill: {skill_id}")
    print(f"Output: {output}")
    
    import zipfile
    
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file_path in skill_path.rglob("*"):
            if file_path.is_file():
                arcname = file_path.relative_to(skill_path.parent)
                zf.write(file_path, arcname)
    
    print(f"\n✓ Skill exported to: {output}")


def main():
    parser = argparse.ArgumentParser(
        description="AgentFlow Skill Manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # list
    subparsers.add_parser("list", help="List installed skills")
    
    # import
    import_parser = subparsers.add_parser("import", help="Import a skill")
    import_parser.add_argument("path", help="Path to skill directory or zip file")
    import_parser.add_argument("--agent", help="Assign skill to agent ID")
    import_parser.add_argument("--overwrite", action="store_true",
                               help="Overwrite existing skill")
    
    # uninstall
    uninstall_parser = subparsers.add_parser("uninstall", help="Uninstall a skill")
    uninstall_parser.add_argument("skill_id", help="Skill ID to uninstall")
    uninstall_parser.add_argument("-y", "--yes", action="store_true",
                                  help="Skip confirmation")
    
    # create
    create_parser = subparsers.add_parser("create", help="Create skill template")
    create_parser.add_argument("skill_id", help="Skill ID")
    create_parser.add_argument("name", help="Skill name")
    create_parser.add_argument("--description", "-d", help="Skill description")
    
    # info
    info_parser = subparsers.add_parser("info", help="Show skill details")
    info_parser.add_argument("skill_id", help="Skill ID")
    
    # run
    run_parser = subparsers.add_parser("run", help="Run a skill tool")
    run_parser.add_argument("skill_id", help="Skill ID")
    run_parser.add_argument("tool", help="Tool name")
    run_parser.add_argument("--args", "-a", help="Tool arguments (JSON or key=value)")
    run_parser.add_argument("--workspace", "-w", help="Workspace path")
    
    # export
    export_parser = subparsers.add_parser("export", help="Export skill to zip")
    export_parser.add_argument("skill_id", help="Skill ID")
    export_parser.add_argument("--output", "-o", help="Output file path")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    commands = {
        "list": cmd_list,
        "import": cmd_import,
        "uninstall": cmd_uninstall,
        "create": cmd_create,
        "info": cmd_info,
        "run": cmd_run,
        "export": cmd_export,
    }
    
    cmd_func = commands.get(args.command)
    if cmd_func:
        cmd_func(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
