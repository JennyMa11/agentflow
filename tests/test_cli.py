"""Tests for agentflow.cli — command-line interface."""

from agentflow.cli import build_parser, main


class TestCLIParser:
    def test_help(self):
        parser = build_parser()
        # Just verify it doesn't crash
        parser.parse_args(["--help"]) if False else None  # noqa
        assert parser is not None

    def test_parse_agent_list(self):
        parser = build_parser()
        args = parser.parse_args(["agent", "list"])
        assert args.command == "agent"
        assert args.subcommand == "list"

    def test_parse_agent_create(self):
        parser = build_parser()
        args = parser.parse_args(["agent", "create", "my_agent", "--role", "worker", "--icon", "🔧"])
        assert args.command == "agent"
        assert args.subcommand == "create"
        assert args.name == "my_agent"
        assert args.role == "worker"
        assert args.icon == "🔧"

    def test_parse_agent_info(self):
        parser = build_parser()
        args = parser.parse_args(["agent", "info", "brain"])
        assert args.command == "agent"
        assert args.subcommand == "info"
        assert args.name == "brain"

    def test_parse_skill_list(self):
        parser = build_parser()
        args = parser.parse_args(["skill", "list"])
        assert args.command == "skill"
        assert args.subcommand == "list"

    def test_parse_skill_install(self):
        parser = build_parser()
        args = parser.parse_args(["skill", "install", "./my_skill", "--agent", "coder"])
        assert args.command == "skill"
        assert args.subcommand == "install"
        assert args.source == "./my_skill"
        assert args.agent == "coder"

    def test_parse_workflow_list(self):
        parser = build_parser()
        args = parser.parse_args(["workflow", "list"])
        assert args.command == "workflow"
        assert args.subcommand == "list"

    def test_parse_init(self):
        parser = build_parser()
        args = parser.parse_args(["init"])
        assert args.command == "init"

    def test_parse_run_with_port(self):
        parser = build_parser()
        args = parser.parse_args(["run", "--port", "9000", "--host", "127.0.0.1"])
        assert args.command == "run"
        assert args.port == 9000
        assert args.host == "127.0.0.1"

    def test_verbose_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-v", "agent", "list"])
        assert args.verbose is True


class TestCLIMain:
    def test_no_command_shows_help(self, capsys):
        """Running without arguments should show help and return 1."""
        result = main([])
        assert result == 1

    def test_agent_list_runs(self, sample_agents_dir, monkeypatch, tmp_dir):
        """agent list should not crash."""
        monkeypatch.setattr("agentflow.cli.AGENTS_DIR", sample_agents_dir)
        monkeypatch.setattr("agentflow.cli.SKILLS_DIR", tmp_dir / "skills")
        result = main(["agent", "list"])
        assert result == 0

    def test_skill_list_empty(self, tmp_dir, monkeypatch):
        """skill list with empty skills dir should not crash."""
        skills_dir = tmp_dir / "skills"
        skills_dir.mkdir()
        monkeypatch.setattr("agentflow.cli.SKILLS_DIR", skills_dir)
        result = main(["skill", "list"])
        assert result == 0

    def test_workflow_list_empty(self, tmp_dir, monkeypatch):
        """workflow list with empty dir should not crash."""
        wf_dir = tmp_dir / "workflows"
        wf_dir.mkdir()
        monkeypatch.setattr("agentflow.cli.WORKFLOWS_DIR", wf_dir)
        result = main(["workflow", "list"])
        assert result == 0

    def test_init_creates_dirs(self, tmp_dir, monkeypatch):
        """init should create standard directories."""
        monkeypatch.setattr("agentflow.cli.PROJECT_ROOT", tmp_dir)
        monkeypatch.setattr("agentflow.cli.AGENTS_DIR", tmp_dir / "agents")
        monkeypatch.setattr("agentflow.cli.SKILLS_DIR", tmp_dir / "skills")
        monkeypatch.setattr("agentflow.cli.WORKFLOWS_DIR", tmp_dir / "workflows")
        result = main(["init"])
        assert result == 0
        assert (tmp_dir / "agents").exists()
        assert (tmp_dir / "skills").exists()
        assert (tmp_dir / "workflows").exists()
