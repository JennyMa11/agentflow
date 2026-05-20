"""Tests for agentflow.agent_loader — Agent.md parsing."""

from pathlib import Path

from agentflow.agent_loader import AgentLoader


class TestAgentLoader:
    def test_list_agents(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        agents = loader.list_agents()
        assert "brain" in agents
        assert "coder" in agents
        assert len(agents) == 2

    def test_load_agent_identity(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        config = loader.load("brain")

        assert config is not None
        assert config.id == "brain"
        assert config.identity.name == "大脑"
        assert config.icon == "🧠"
        assert config.identity.role == "orchestrator"

    def test_load_agent_model(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        config = loader.load("brain")

        assert config is not None
        assert config.model.provider == "openai"
        assert config.model.model == "gpt-4"
        assert config.model.temperature == 0.7

    def test_load_agent_system_prompt(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        config = loader.load("brain")

        assert config is not None
        assert "Brain" in config.system_prompt
        assert "orchestrator" in config.system_prompt

    def test_load_agent_skills(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        config = loader.load("brain")

        assert config is not None
        assert "code_review" in config.skills
        assert "tdd" in config.skills

    def test_load_agent_collaboration(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        config = loader.load("brain")

        assert config is not None
        can_call = [c["agent"] for c in config.collaboration.can_call]
        assert "coder" in can_call
        assert "tester" in can_call

        can_be_called = [c["agent"] for c in config.collaboration.can_be_called_by]
        assert "user" in can_be_called

    def test_load_nonexistent_agent(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        assert loader.load("nonexistent") is None

    def test_load_all(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        all_agents = loader.load_all()
        assert "brain" in all_agents
        assert "coder" in all_agents

    def test_load_all_returns_configs(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        all_agents = loader.load_all()
        for agent_id, config in all_agents.items():
            assert config.id == agent_id
            assert config.identity.name
            assert config.model.model

    def test_create_agent(self, sample_agents_dir):
        loader = AgentLoader(str(sample_agents_dir))
        path_str = loader.create_agent("writer", "Writer", "worker", "✍️")
        path = Path(path_str)

        assert path.exists()
        agent_md = path / "Agent.md"
        assert agent_md.exists()

        content = agent_md.read_text(encoding="utf-8")
        assert "writer" in content
        assert "Writer" in content

    def test_empty_agents_dir(self, tmp_dir):
        empty_dir = tmp_dir / "empty_agents"
        empty_dir.mkdir()
        loader = AgentLoader(str(empty_dir))
        assert loader.list_agents() == []

    def test_agent_with_minimal_md(self, tmp_dir):
        """Agent with minimal Agent.md should still load."""
        agents_dir = tmp_dir / "agents"
        agents_dir.mkdir()

        agent_dir = agents_dir / "minimal"
        agent_dir.mkdir()
        (agent_dir / "Agent.md").write_text(
            "# Agent: Minimal\n\n## Identity\n- id: minimal\n",
            encoding="utf-8",
        )

        loader = AgentLoader(str(agents_dir))
        config = loader.load("minimal")
        assert config is not None
        assert config.id == "minimal"
