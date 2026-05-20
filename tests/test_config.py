"""Tests for agentflow.config — configuration system."""

import os
from pathlib import Path

import pytest

from agentflow.config import (
    AgentFlowConfig,
    ServerConfig,
    get_config,
    load_config,
    reset_config,
)


class TestAgentFlowConfig:
    def test_defaults(self):
        cfg = AgentFlowConfig()
        assert cfg.default_provider == "openai"
        assert cfg.default_model == "gpt-4"
        assert cfg.default_temperature == 0.7
        assert cfg.default_max_tokens == 4096
        assert cfg.server.host == "0.0.0.0"
        assert cfg.server.port == 8765
        assert cfg.logging.level == "INFO"

    def test_get_api_key_from_config(self):
        cfg = AgentFlowConfig()
        cfg.api_keys = {"openai": "sk-test"}
        assert cfg.get_api_key("openai") == "sk-test"

    def test_get_api_key_from_env(self, monkeypatch):
        cfg = AgentFlowConfig()
        monkeypatch.setenv("OPENAI_API_KEY", "sk-env-key")
        assert cfg.get_api_key("openai") == "sk-env-key"

    def test_get_api_key_env_overrides_config(self, monkeypatch):
        cfg = AgentFlowConfig()
        cfg.api_keys = {"openai": "sk-config"}
        monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
        assert cfg.get_api_key("openai") == "sk-env"

    def test_get_api_key_agentflow_env(self, monkeypatch):
        cfg = AgentFlowConfig()
        monkeypatch.setenv("AGENTFLOW_API_KEY_XIAOMI", "mimo-key")
        assert cfg.get_api_key("xiaomi") == "mimo-key"

    def test_get_api_key_missing(self):
        cfg = AgentFlowConfig()
        assert cfg.get_api_key("nonexistent") == ""


class TestLoadConfig:
    def test_load_with_no_files(self, tmp_dir):
        """Should return defaults when no config files exist."""
        cfg = load_config(
            project_config=tmp_dir / "nonexistent.yaml",
            user_config=tmp_dir / "nonexistent2.yaml",
        )
        assert cfg.default_provider == "openai"
        assert cfg.server.port == 8765

    def test_load_project_config(self, tmp_dir):
        config_file = tmp_dir / "agentflow.yaml"
        config_file.write_text(
            "default_provider: xiaomi\ndefault_model: mimo-v2.5-pro\nserver:\n  port: 9000\n",
            encoding="utf-8",
        )
        cfg = load_config(project_config=config_file)
        assert cfg.default_provider == "xiaomi"
        assert cfg.default_model == "mimo-v2.5-pro"

    def test_env_overrides_config(self, tmp_dir, monkeypatch):
        config_file = tmp_dir / "agentflow.yaml"
        config_file.write_text("default_provider: openai\n", encoding="utf-8")
        monkeypatch.setenv("AGENTFLOW_DEFAULT_PROVIDER", "anthropic")
        cfg = load_config(project_config=config_file)
        assert cfg.default_provider == "anthropic"

    def test_env_port_override(self, tmp_dir, monkeypatch):
        monkeypatch.setenv("AGENTFLOW_PORT", "3000")
        cfg = load_config(
            project_config=tmp_dir / "no.yaml",
            user_config=tmp_dir / "no2.yaml",
        )
        assert cfg.server.port == 3000

    def test_env_log_level_override(self, tmp_dir, monkeypatch):
        monkeypatch.setenv("AGENTFLOW_LOG_LEVEL", "DEBUG")
        cfg = load_config(
            project_config=tmp_dir / "no.yaml",
            user_config=tmp_dir / "no2.yaml",
        )
        assert cfg.logging.level == "DEBUG"


class TestConfigSingleton:
    def setup_method(self):
        reset_config()

    def test_get_config_returns_same_instance(self):
        cfg1 = get_config()
        cfg2 = get_config()
        assert cfg1 is cfg2

    def test_reset_config(self):
        cfg1 = get_config()
        reset_config()
        cfg2 = get_config()
        assert cfg1 is not cfg2
