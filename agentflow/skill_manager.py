"""Skill Manager — Import, export, and execute skills for agents."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional


class SkillManager:
    """Manages skill installation and execution for AgentFlow agents."""

    def __init__(self, base_dir: Optional[str] = None):
        """Initialize skill manager.
        
        Args:
            base_dir: Base directory for AgentFlow. Defaults to project root.
        """
        if base_dir is None:
            # Default to project root (parent of agentflow package)
            base_dir = str(Path(__file__).parent.parent)
        self.base_dir = Path(base_dir)
        self.skills_dir = self.base_dir / "skills"
        self.agents_config = self.base_dir / "web" / "config" / "agents.json"
        self.skills_config = self.base_dir / "web" / "config" / "skills.json"
        
        # Ensure skills directory exists
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def list_installed_skills(self) -> list[dict]:
        """List all installed skills."""
        skills = []
        if not self.skills_dir.exists():
            return skills
        
        for skill_dir in sorted(self.skills_dir.iterdir()):
            if not skill_dir.is_dir():
                continue
            
            skill_json = skill_dir / "skill.json"
            if skill_json.exists():
                try:
                    with open(skill_json, "r", encoding="utf-8") as f:
                        config = json.load(f)
                    config["path"] = str(skill_dir)
                    config["installed"] = True
                    skills.append(config)
                except (json.JSONDecodeError, IOError):
                    # Skip invalid skill directories
                    continue
        
        return skills

    def get_skill_path(self, skill_id: str) -> Optional[Path]:
        """Get the path to an installed skill."""
        skill_dir = self.skills_dir / skill_id
        if skill_dir.exists() and (skill_dir / "skill.json").exists():
            return skill_dir
        return None

    def import_skill(self, source_path: str, agent_id: Optional[str] = None,
                     overwrite: bool = False) -> dict:
        """Import a skill from a local path.
        
        Args:
            source_path: Path to skill directory or zip file
            agent_id: Optional agent ID to associate with
            overwrite: Whether to overwrite existing skill
            
        Returns:
            Dict with import result
        """
        source = Path(source_path).resolve()
        
        if not source.exists():
            return {"success": False, "error": f"Source not found: {source_path}"}
        
        # Handle zip files
        if source.suffix == ".zip":
            return self._import_from_zip(source, agent_id, overwrite)
        
        # Handle directories
        if source.is_dir():
            return self._import_from_directory(source, agent_id, overwrite)
        
        return {"success": False, "error": f"Unsupported source type: {source}"}

    def _import_from_directory(self, source: Path, agent_id: Optional[str],
                               overwrite: bool) -> dict:
        """Import skill from a directory."""
        # Validate skill structure
        skill_json = source / "skill.json"
        if not skill_json.exists():
            return {"success": False, "error": "Missing skill.json in source directory"}
        
        try:
            with open(skill_json, "r", encoding="utf-8") as f:
                config = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            return {"success": False, "error": f"Invalid skill.json: {e}"}
        
        skill_id = config.get("id")
        if not skill_id:
            return {"success": False, "error": "skill.json missing 'id' field"}
        
        # Check if already installed
        target_dir = self.skills_dir / skill_id
        if target_dir.exists() and not overwrite:
            return {
                "success": False,
                "error": f"Skill '{skill_id}' already installed. Use --overwrite to replace."
            }
        
        # Copy skill directory
        if target_dir.exists():
            shutil.rmtree(target_dir)
        shutil.copytree(source, target_dir)
        
        # Update agent config if agent_id specified
        if agent_id:
            self._assign_skill_to_agent(skill_id, agent_id)
        
        # Update skills.json
        self._update_skills_config(config)
        
        return {
            "success": True,
            "skill_id": skill_id,
            "path": str(target_dir),
            "agent_id": agent_id
        }

    def _import_from_zip(self, zip_path: Path, agent_id: Optional[str],
                         overwrite: bool) -> dict:
        """Import skill from a zip file."""
        import tempfile
        import zipfile
        
        if not zipfile.is_zipfile(zip_path):
            return {"success": False, "error": "Invalid zip file"}
        
        # Extract to temp directory
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            with zipfile.ZipFile(zip_path, 'r') as zf:
                zf.extractall(tmp_path)
            
            # Find the skill directory (may be nested)
            skill_json_files = list(tmp_path.rglob("skill.json"))
            if not skill_json_files:
                return {"success": False, "error": "No skill.json found in zip"}
            
            # Use the directory containing skill.json
            skill_dir = skill_json_files[0].parent
            return self._import_from_directory(skill_dir, agent_id, overwrite)

    def uninstall_skill(self, skill_id: str) -> dict:
        """Uninstall a skill."""
        skill_dir = self.skills_dir / skill_id
        if not skill_dir.exists():
            return {"success": False, "error": f"Skill '{skill_id}' not found"}
        
        # Remove from agents
        self._remove_skill_from_agents(skill_id)
        
        # Remove skill directory
        shutil.rmtree(skill_dir)
        
        # Update skills.json
        self._remove_from_skills_config(skill_id)
        
        return {"success": True, "skill_id": skill_id}

    def _assign_skill_to_agent(self, skill_id: str, agent_id: str) -> bool:
        """Assign a skill to an agent in agents.json."""
        if not self.agents_config.exists():
            return False
        
        try:
            with open(self.agents_config, "r", encoding="utf-8") as f:
                config = json.load(f)
            
            for agent in config.get("agents", []):
                if agent.get("id") == agent_id:
                    skills = agent.get("skills", [])
                    if skill_id not in skills:
                        skills.append(skill_id)
                        agent["skills"] = skills
                    
                    with open(self.agents_config, "w", encoding="utf-8") as f:
                        json.dump(config, f, indent=2, ensure_ascii=False)
                    return True
            
            return False
        except (json.JSONDecodeError, IOError):
            return False

    def _remove_skill_from_agents(self, skill_id: str) -> bool:
        """Remove a skill from all agents."""
        if not self.agents_config.exists():
            return False
        
        try:
            with open(self.agents_config, "r", encoding="utf-8") as f:
                config = json.load(f)
            
            modified = False
            for agent in config.get("agents", []):
                skills = agent.get("skills", [])
                if skill_id in skills:
                    skills.remove(skill_id)
                    agent["skills"] = skills
                    modified = True
            
            if modified:
                with open(self.agents_config, "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
            
            return modified
        except (json.JSONDecodeError, IOError):
            return False

    def _update_skills_config(self, skill_config: dict) -> bool:
        """Update skills.json with new skill."""
        try:
            if self.skills_config.exists():
                with open(self.skills_config, "r", encoding="utf-8") as f:
                    config = json.load(f)
            else:
                config = {"skills": [], "categories": []}
            
            # Update or add skill
            skills = config.get("skills", [])
            skill_id = skill_config.get("id")
            
            # Remove existing entry if present
            skills = [s for s in skills if s.get("id") != skill_id]
            
            # Add new entry
            skills.append({
                "id": skill_id,
                "name": skill_config.get("name", skill_id),
                "description": skill_config.get("description", ""),
                "category": skill_config.get("category", "custom"),
                "icon": skill_config.get("icon", "🔧"),
                "agents": skill_config.get("agents", []),
                "enabled": True,
                "source": "imported",
                "tools": skill_config.get("tools", [])
            })
            
            config["skills"] = skills
            
            with open(self.skills_config, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            return True
        except (json.JSONDecodeError, IOError):
            return False

    def _remove_from_skills_config(self, skill_id: str) -> bool:
        """Remove skill from skills.json."""
        if not self.skills_config.exists():
            return False
        
        try:
            with open(self.skills_config, "r", encoding="utf-8") as f:
                config = json.load(f)
            
            skills = config.get("skills", [])
            config["skills"] = [s for s in skills if s.get("id") != skill_id]
            
            with open(self.skills_config, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            return True
        except (json.JSONDecodeError, IOError):
            return False

    def execute_skill_tool(self, skill_id: str, tool_name: str,
                           arguments: dict, workspace_path: str) -> dict:
        """Execute a tool from an installed skill.
        
        Args:
            skill_id: The skill identifier
            tool_name: The tool function name
            arguments: Tool arguments
            workspace_path: Path to agent workspace
            
        Returns:
            Tool execution result
        """
        skill_dir = self.get_skill_path(skill_id)
        if not skill_dir:
            return {"error": f"Skill '{skill_id}' not found"}
        
        # Load skill config
        skill_json = skill_dir / "skill.json"
        try:
            with open(skill_json, "r", encoding="utf-8") as f:
                config = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            return {"error": f"Failed to load skill config: {e}"}
        
        # Find tool definition
        tools = config.get("tools", [])
        tool_def = None
        for tool in tools:
            if tool.get("name") == tool_name:
                tool_def = tool
                break
        
        if not tool_def:
            return {"error": f"Tool '{tool_name}' not found in skill '{skill_id}'"}
        
        # Find tool script
        script_file = tool_def.get("script")
        if not script_file:
            # Default to tool_name.py
            script_file = f"{tool_name}.py"
        
        script_path = skill_dir / script_file
        if not script_path.exists():
            return {"error": f"Tool script not found: {script_file}"}
        
        # Execute tool script
        return self._execute_script(script_path, arguments, workspace_path)

    def _execute_script(self, script_path: Path, arguments: dict,
                        workspace_path: str) -> dict:
        """Execute a Python script with arguments."""
        try:
            # Prepare environment
            env = {
                "SKILL_ARGUMENTS": json.dumps(arguments),
                "WORKSPACE_PATH": workspace_path,
                "PYTHONPATH": str(script_path.parent),
            }
            
            # Run script
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=workspace_path,
                env={**__import__('os').environ, **env}
            )
            
            # Parse output
            stdout = result.stdout.strip()
            stderr = result.stderr.strip()
            
            # Try to parse JSON output
            try:
                output = json.loads(stdout)
            except json.JSONDecodeError:
                output = {"raw_output": stdout}
            
            return {
                "success": result.returncode == 0,
                "output": output,
                "stderr": stderr,
                "returncode": result.returncode
            }
            
        except subprocess.TimeoutExpired:
            return {"error": "Tool execution timed out (60s)"}
        except Exception as e:
            return {"error": f"Execution failed: {e}"}

    def create_skill_template(self, skill_id: str, name: str,
                              description: str = "") -> dict:
        """Create a new skill template."""
        skill_dir = self.skills_dir / skill_id
        
        if skill_dir.exists():
            return {"success": False, "error": f"Skill '{skill_id}' already exists"}
        
        # Create directory
        skill_dir.mkdir(parents=True, exist_ok=True)
        
        # Create skill.json
        config = {
            "id": skill_id,
            "name": name,
            "description": description or f"Custom skill: {name}",
            "category": "custom",
            "icon": "🔧",
            "version": "1.0.0",
            "author": "user",
            "agents": [],
            "tools": []
        }
        
        with open(skill_dir / "skill.json", "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        # Create example tool script
        example_script = '''#!/usr/bin/env python3
"""Example tool script for skill."""

import json
import os
import sys


def main():
    # Read arguments from environment
    arguments = json.loads(os.environ.get("SKILL_ARGUMENTS", "{}"))
    workspace_path = os.environ.get("WORKSPACE_PATH", ".")
    
    # Your tool logic here
    result = {
        "message": f"Tool executed with arguments: {arguments}",
        "workspace": workspace_path
    }
    
    # Output JSON result
    print(json.dumps(result))


if __name__ == "__main__":
    main()
'''
        
        with open(skill_dir / "example_tool.py", "w", encoding="utf-8") as f:
            f.write(example_script)
        
        # Create README
        readme = f"""# {name}

{description}

## Tools

- `example_tool`: Example tool script

## Usage

This skill can be imported to AgentFlow:

```bash
python skill_cli.py import {skill_dir} --agent coder
```
"""
        
        with open(skill_dir / "README.md", "w", encoding="utf-8") as f:
            f.write(readme)
        
        return {
            "success": True,
            "skill_id": skill_id,
            "path": str(skill_dir)
        }
