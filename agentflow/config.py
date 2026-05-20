"""Configuration system for AgentFlow.

Loads configuration from multiple sources with clear priority:
  1. Environment variables (highest priority)
  2. Project-level config: ./agentflow.yaml
  3. User-level config: ~/.agentflow/config.yaml
  4. Built-in defaults (lowest priority)

Usage:
    from agentflow.config import get_config, AgentFlowConfig

    cfg = get_config()
    print(cfg.server.port)        # 8765
    print(cfg.agents_dir)         # ./agents
    print(cfg.default_provider)   # "openai"
"""

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("agentflow.config")

# ── Paths ──
PROJECT_ROOT = Path.cwd()
USER_CONFIG_DIR = Path.home() / ".agentflow"
USER_CONFIG_FILE = USER_CONFIG_DIR / "config.yaml"
PROJECT_CONFIG_FILE = PROJECT_ROOT / "agentflow.yaml"


@dataclass
class ServerConfig:
    """Web server configuration."""
    host: str = "0.0.0.0"
    port: int = 8765


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    format: str = "%(asctime)s [%(name)s] %(levelname)s: %(message)s"


@dataclass
class AgentFlowConfig:
    """Top-level AgentFlow configuration."""

    # ── Directories ──
    agents_dir: str = str(PROJECT_ROOT / "agents")
    skills_dir: str = str(PROJECT_ROOT / "skills")
    workflows_dir: str = str(PROJECT_ROOT / "workflows")
    workspace_dir: str = str(PROJECT_ROOT / "workspace")
    cache_dir: str = str(PROJECT_ROOT / "packages" / "cache")

    # ── Defaults ──
    default_provider: str = "openai"
    default_model: str = "gpt-4"
    default_temperature: float = 0.7
    default_max_tokens: int = 4096

    # ── Sub-configs ──
    server: ServerConfig = field(default_factory=ServerConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    # ── API keys (loaded from env or config) ──
    api_keys: dict[str, str] = field(default_factory=dict)

    def get_api_key(self, provider: str) -> str:
        """Get API key for a provider. Checks env vars first, then config."""
        # Env var pattern: AGENTFLOW_API_KEY_<PROVIDER> or OPENAI_API_KEY
        env_key = os.environ.get(f"AGENTFLOW_API_KEY_{provider.upper()}")
        if env_key:
            return env_key
        env_key = os.environ.get(f"{provider.upper()}_API_KEY")
        if env_key:
            return env_key
        return self.api_keys.get(provider, "")


def _parse_yaml_simple(content: str) -> dict[str, Any]:
    """Minimal YAML parser for config files (no external dependency).

    Handles flat key-value pairs and one level of nesting.
    For complex configs, users should install PyYAML.
    """
    result: dict[str, Any] = {}
    current_section: Optional[str] = None
    current_dict = result

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip())

        if indent == 0 and ":" in stripped:
            key, value = stripped.split(":", 1)
            key = key.strip()
            value = value.strip()

            if value:
                value = value.strip('"').strip("'")
                # Type coercion
                if value.lower() in ("true", "yes"):
                    value = True
                elif value.lower() in ("false", "no"):
                    value = False
                elif value.isdigit():
                    value = int(value)
                elif value.replace(".", "", 1).isdigit():
                    value = float(value)
                current_dict[key] = value
            else:
                new_dict: dict[str, Any] = {}
                current_dict[key] = new_dict
                current_section = key
                current_dict = new_dict
        elif indent >= 2 and ":" in stripped and current_section:
            key, value = stripped.split(":", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if value.lower() in ("true", "yes"):
                value = True
            elif value.lower() in ("false", "no"):
                value = False
            elif value.isdigit():
                value = int(value)
            current_dict[key] = value
        elif stripped.startswith("- ") and current_section:
            # List item
            if not isinstance(current_dict.get("_list"), list):
                current_dict["_list"] = []
            current_dict["_list"].append(stripped[2:].strip())

    return result


def _load_yaml_file(path: Path) -> dict[str, Any]:
    """Load a YAML config file. Tries PyYAML first, falls back to simple parser."""
    content = path.read_text(encoding="utf-8")
    try:
        import yaml
        return yaml.safe_load(content) or {}
    except ImportError:
        return _parse_yaml_simple(content)


def _apply_config(raw: dict[str, Any], target: AgentFlowConfig) -> None:
    """Apply raw config dict to an AgentFlowConfig instance."""
    if "agents_dir" in raw:
        target.agents_dir = raw["agents_dir"]
    if "skills_dir" in raw:
        target.skills_dir = raw["skills_dir"]
    if "workflows_dir" in raw:
        target.workflows_dir = raw["workflows_dir"]
    if "workspace_dir" in raw:
        target.workspace_dir = raw["workspace_dir"]
    if "cache_dir" in raw:
        target.cache_dir = raw["cache_dir"]

    if "default_provider" in raw:
        target.default_provider = raw["default_provider"]
    if "default_model" in raw:
        target.default_model = raw["default_model"]
    if "default_temperature" in raw:
        target.default_temperature = float(raw["default_temperature"])
    if "default_max_tokens" in raw:
        target.default_max_tokens = int(raw["default_max_tokens"])

    if "server" in raw and isinstance(raw["server"], dict):
        srv = raw["server"]
        if "host" in srv:
            target.server.host = srv["host"]
        if "port" in srv:
            target.server.port = int(srv["port"])

    if "logging" in raw and isinstance(raw["logging"], dict):
        log = raw["logging"]
        if "level" in log:
            target.logging.level = log["level"]

    if "api_keys" in raw and isinstance(raw["api_keys"], dict):
        target.api_keys.update(raw["api_keys"])


def _apply_env_overrides(cfg: AgentFlowConfig) -> None:
    """Apply environment variable overrides."""
    env_map = {
        "AGENTFLOW_AGENTS_DIR": "agents_dir",
        "AGENTFLOW_SKILLS_DIR": "skills_dir",
        "AGENTFLOW_WORKFLOWS_DIR": "workflows_dir",
        "AGENTFLOW_WORKSPACE_DIR": "workspace_dir",
        "AGENTFLOW_DEFAULT_PROVIDER": "default_provider",
        "AGENTFLOW_DEFAULT_MODEL": "default_model",
        "AGENTFLOW_LOG_LEVEL": ("logging", "level"),
        "AGENTFLOW_HOST": ("server", "host"),
        "AGENTFLOW_PORT": ("server", "port"),
    }

    for env_var, attr in env_map.items():
        value = os.environ.get(env_var)
        if value is not None:
            if isinstance(attr, tuple):
                sub = getattr(cfg, attr[0])
                current = getattr(sub, attr[1])
                if isinstance(current, int):
                    setattr(sub, attr[1], int(value))
                else:
                    setattr(sub, attr[1], value)
            else:
                current = getattr(cfg, attr)
                if isinstance(current, int):
                    setattr(cfg, attr, int(value))
                elif isinstance(current, float):
                    setattr(cfg, attr, float(value))
                else:
                    setattr(cfg, attr, value)


# ── Singleton ──
_config: Optional[AgentFlowConfig] = None


def load_config(
    project_config: Optional[Path] = None,
    user_config: Optional[Path] = None,
) -> AgentFlowConfig:
    """Load configuration from files and environment.

    Priority: env vars > project config > user config > defaults.
    """
    cfg = AgentFlowConfig()

    # 1. User-level config
    uc = user_config or USER_CONFIG_FILE
    if uc.exists():
        try:
            raw = _load_yaml_file(uc)
            _apply_config(raw, cfg)
            logger.debug("Loaded user config from %s", uc)
        except Exception as e:
            logger.warning("Failed to load user config %s: %s", uc, e)

    # 2. Project-level config
    pc = project_config or PROJECT_CONFIG_FILE
    if pc.exists():
        try:
            raw = _load_yaml_file(pc)
            _apply_config(raw, cfg)
            logger.debug("Loaded project config from %s", pc)
        except Exception as e:
            logger.warning("Failed to load project config %s: %s", pc, e)

    # 3. Environment overrides
    _apply_env_overrides(cfg)

    return cfg


def get_config() -> AgentFlowConfig:
    """Get the global config singleton. Loads on first call."""
    global _config
    if _config is None:
        _config = load_config()
    return _config


def reset_config() -> None:
    """Reset the global config singleton (useful for testing)."""
    global _config
    _config = None
