"""Tests for agentflow.skill_loader — skill tool loading."""

import json
from pathlib import Path

import pytest

from agentflow.skill_loader import SkillLoader, load_skill_tools


@pytest.fixture
def skill_config_dir(tmp_dir, sample_skills_dir):
    """Create a config directory with skills.json pointing to sample skills."""
    config_dir = tmp_dir / "config"
    config_dir.mkdir()

    # Build skills.json from the sample skills directory
    skills = []
    for skill_dir in sample_skills_dir.iterdir():
        if skill_dir.is_dir():
            sj = skill_dir / "skill.json"
            if sj.exists():
                skill_data = json.loads(sj.read_text(encoding="utf-8"))
                skill_data["path"] = str(skill_dir)
                skills.append(skill_data)

    skills_json = {
        "skills": skills,
        "categories": [
            {"id": "quality", "name": "Quality", "icon": "🔍"},
        ],
    }
    (config_dir / "skills.json").write_text(
        json.dumps(skills_json, indent=2), encoding="utf-8"
    )
    return config_dir


class TestSkillLoader:
    def test_init_with_config_dir(self, skill_config_dir):
        loader = SkillLoader(str(skill_config_dir))
        assert loader.config_dir == skill_config_dir

    def test_get_skill_by_id(self, skill_config_dir):
        loader = SkillLoader(str(skill_config_dir))
        skill = loader.get_skill_by_id("code_review")
        assert skill is not None
        assert skill["name"] == "Code Review"
        assert skill["version"] == "1.0.0"

    def test_get_nonexistent_skill(self, skill_config_dir):
        loader = SkillLoader(str(skill_config_dir))
        skill = loader.get_skill_by_id("nonexistent")
        assert skill is None

    def test_get_tools_for_skill(self, skill_config_dir):
        loader = SkillLoader(str(skill_config_dir))
        tools = loader.get_tools_for_skill("code_review")
        assert len(tools) >= 1
        # Check first tool follows the expected format
        assert tools[0]["type"] == "function"
        assert "name" in tools[0]["function"]

    def test_get_tools_for_agent(self, skill_config_dir):
        loader = SkillLoader(str(skill_config_dir))
        tools = loader.get_tools_for_agent(["code_review"])
        assert len(tools) >= 1

    def test_get_tools_for_nonexistent_skill(self, skill_config_dir):
        loader = SkillLoader(str(skill_config_dir))
        tools = loader.get_tools_for_skill("nonexistent")
        assert tools == []

    def test_tool_format_matches_openai(self, skill_config_dir):
        """Skill tools should follow OpenAI function-calling format."""
        loader = SkillLoader(str(skill_config_dir))
        tools = loader.get_tools_for_skill("code_review")

        for tool in tools:
            assert "type" in tool
            assert tool["type"] == "function"
            assert "function" in tool
            fn = tool["function"]
            assert "name" in fn
            assert "description" in fn
            assert "parameters" in fn


class TestLoadSkillTools:
    def test_load_multiple_skills(self, skill_config_dir):
        tools = load_skill_tools(["code_review"], config_dir=str(skill_config_dir))
        assert isinstance(tools, list)
        assert len(tools) >= 1

    def test_load_empty_skills(self, skill_config_dir):
        tools = load_skill_tools([], config_dir=str(skill_config_dir))
        assert tools == []

    def test_load_nonexistent_skills(self, skill_config_dir):
        tools = load_skill_tools(["nonexistent_skill"], config_dir=str(skill_config_dir))
        assert tools == []
