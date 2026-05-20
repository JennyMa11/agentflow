# Changelog

All notable changes to AgentFlow will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Unified CLI entry point (`agentflow/cli.py`) with all subcommands
- Comprehensive `pyproject.toml` with classifiers, optional dependencies, and tool configs
- `CONTRIBUTING.md` with development setup and PR guidelines
- `CHANGELOG.md` (this file)
- `CODE_OF_CONDUCT.md` and `SECURITY.md`
- GitHub Actions CI workflow (Python 3.10-3.13 matrix)
- GitHub issue and PR templates
- `tests/` directory with pytest configuration (78 tests)
- Ruff linter and mypy type-checker configuration
- Coverage reporting configuration
- `Dockerfile` and `docker-compose.yml` for containerized deployment
- `.dockerignore`
- Configuration system (`agentflow/config.py`) with multi-source loading
- `agentflow.yaml.example` config template
- `.pre-commit-config.yaml`
- Real `_execute_skill_tool` implementation (finds and runs skill scripts)
- Real `_evaluate_condition` implementation (supports has_issues, approved, contains)

### Changed
- Consolidated `cli/agentflow.py` into `agentflow/cli.py` (old file now delegates)
- Updated `.gitignore` with additional patterns
- README now includes bilingual content, Docker quickstart, and config docs
- `package_manager.py` uses logging instead of print for progress messages
- `web/server.py` has logging module integrated

## [0.1.0] - 2026-05-20

### Added
- Initial release
- Agent system with `Agent.md`-driven configuration
- 6 built-in agents: Brain, Coder, Tester, Reviewer, Debater, Researcher
- Skill system with `skill.json` metadata and tool scripts
- Skill package manager supporting local, URL, Git, and npm sources
- Workflow engine with YAML-based step definitions
- 4 built-in workflow patterns: pipeline, hierarchical, debate, reflection
- Pipeline engine for Brain -> Coder -> Tester orchestration
- Web GUI with dark theme (Claude Code aesthetic)
- Session management with JSON persistence
- SSE streaming for real-time agent output
- Workspace abstraction for file operations and shell commands
- OpenAI-compatible API integration

[unreleased]: https://github.com/your-username/agentflow/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/your-username/agentflow/releases/tag/v0.1.0
