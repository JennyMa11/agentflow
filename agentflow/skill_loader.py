"""Skill-to-Tool loader — converts skill definitions to OpenAI function-calling format."""

import json
from pathlib import Path
from typing import Any, Optional


# Skill tool templates — maps skill IDs to their tool definitions
# Each skill provides a set of tools that agents can use
SKILL_TOOL_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "code_review": [
        {
            "name": "analyze_code_quality",
            "description": "Analyze code quality: complexity, duplication, style violations. Returns issues with severity levels.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to analyze"},
                    "language": {"type": "string", "description": "Programming language (python, javascript, etc.)", "default": "auto"}
                },
                "required": ["file_path"]
            }
        },
        {
            "name": "check_security",
            "description": "Scan code for security vulnerabilities: SQL injection, XSS, hardcoded secrets, unsafe functions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to scan"},
                    "severity_threshold": {"type": "string", "enum": ["low", "medium", "high", "critical"], "default": "medium"}
                },
                "required": ["file_path"]
            }
        },
        {
            "name": "validate_best_practices",
            "description": "Check if code follows best practices: naming conventions, error handling, documentation, type hints.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to validate"},
                    "style_guide": {"type": "string", "description": "Style guide to follow (pep8, google, airbnb)", "default": "pep8"}
                },
                "required": ["file_path"]
            }
        }
    ],
    "tdd": [
        {
            "name": "write_unit_tests",
            "description": "Generate unit tests for a function or class. Covers happy path, edge cases, and error scenarios.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the source file"},
                    "function_name": {"type": "string", "description": "Specific function/class to test (optional, tests all if omitted)"},
                    "framework": {"type": "string", "enum": ["pytest", "unittest", "jest", "mocha"], "default": "pytest"}
                },
                "required": ["file_path"]
            }
        },
        {
            "name": "run_tests",
            "description": "Execute test suite and return results: pass/fail count, coverage, failed test details.",
            "parameters": {
                "type": "object",
                "properties": {
                    "test_path": {"type": "string", "description": "Path to test file or directory (optional, runs all if omitted)"},
                    "verbose": {"type": "boolean", "default": True}
                },
                "required": []
            }
        },
        {
            "name": "check_coverage",
            "description": "Analyze test coverage: line coverage, branch coverage, uncovered lines.",
            "parameters": {
                "type": "object",
                "properties": {
                    "source_path": {"type": "string", "description": "Path to source file/directory to check coverage for"},
                    "min_coverage": {"type": "number", "description": "Minimum coverage percentage threshold", "default": 80}
                },
                "required": ["source_path"]
            }
        }
    ],
    "refactor": [
        {
            "name": "identify_code_smells",
            "description": "Identify code smells: long methods, god classes, feature envy, dead code, magic numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to analyze"},
                    "smell_types": {"type": "array", "items": {"type": "string"}, "description": "Specific smell types to look for (optional)"}
                },
                "required": ["file_path"]
            }
        },
        {
            "name": "suggest_refactoring",
            "description": "Suggest refactoring techniques: extract method, inline, move method, replace conditional with polymorphism.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file"},
                    "target_function": {"type": "string", "description": "Specific function to refactor (optional)"}
                },
                "required": ["file_path"]
            }
        }
    ],
    "api_design": [
        {
            "name": "design_rest_api",
            "description": "Design RESTful API endpoints: routes, methods, request/response schemas, status codes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "resources": {"type": "array", "items": {"type": "string"}, "description": "List of resource names (e.g., ['users', 'posts', 'comments'])"},
                    "style": {"type": "string", "enum": ["restful", "graphql", "grpc"], "default": "restful"}
                },
                "required": ["resources"]
            }
        },
        {
            "name": "generate_openapi_spec",
            "description": "Generate OpenAPI/Swagger specification from API design or existing code.",
            "parameters": {
                "type": "object",
                "properties": {
                    "source": {"type": "string", "description": "Path to API code or design file"},
                    "format": {"type": "string", "enum": ["yaml", "json"], "default": "yaml"}
                },
                "required": ["source"]
            }
        }
    ],
    "security_scan": [
        {
            "name": "scan_owasp_top10",
            "description": "Scan for OWASP Top 10 vulnerabilities: injection, broken auth, sensitive data exposure, XXE, broken access control.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_path": {"type": "string", "description": "Path to scan (file or directory)"},
                    "scan_type": {"type": "string", "enum": ["full", "quick", " targeted"], "default": "full"}
                },
                "required": ["target_path"]
            }
        },
        {
            "name": "audit_dependencies",
            "description": "Audit project dependencies for known vulnerabilities using CVE database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "manifest_path": {"type": "string", "description": "Path to package manifest (requirements.txt, package.json, etc.)"},
                    "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"], "default": "medium"}
                },
                "required": ["manifest_path"]
            }
        }
    ],
    "tech_debate": [
        {
            "name": "analyze_from_perspective",
            "description": "Analyze a technical proposal from a specific perspective: performance, security, maintainability, scalability.",
            "parameters": {
                "type": "object",
                "properties": {
                    "proposal": {"type": "string", "description": "The technical proposal or solution to analyze"},
                    "perspective": {"type": "string", "enum": ["performance", "security", "maintainability", "scalability", "cost", "complexity"]}
                },
                "required": ["proposal", "perspective"]
            }
        },
        {
            "name": "compare_approaches",
            "description": "Compare multiple technical approaches: pros/cons, trade-offs, recommendation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "approaches": {"type": "array", "items": {"type": "string"}, "description": "List of approaches to compare"},
                    "criteria": {"type": "array", "items": {"type": "string"}, "description": "Evaluation criteria"}
                },
                "required": ["approaches"]
            }
        }
    ],
    "doc_gen": [
        {
            "name": "generate_readme",
            "description": "Generate README.md: project description, installation, usage, API reference, contributing guide.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {"type": "string", "description": "Path to project root"},
                    "sections": {"type": "array", "items": {"type": "string"}, "description": "Specific sections to include (optional)"}
                },
                "required": ["project_path"]
            }
        },
        {
            "name": "generate_api_docs",
            "description": "Generate API documentation from code comments and type hints.",
            "parameters": {
                "type": "object",
                "properties": {
                    "source_path": {"type": "string", "description": "Path to API source code"},
                    "format": {"type": "string", "enum": ["markdown", "html", "openapi"], "default": "markdown"}
                },
                "required": ["source_path"]
            }
        }
    ],
    "perf_analysis": [
        {
            "name": "profile_code",
            "description": "Profile code execution: time spent per function, memory allocation, I/O operations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to profile"},
                    "function_name": {"type": "string", "description": "Specific function to profile (optional)"},
                    "iterations": {"type": "integer", "description": "Number of iterations for benchmarking", "default": 100}
                },
                "required": ["file_path"]
            }
        },
        {
            "name": "identify_bottlenecks",
            "description": "Identify performance bottlenecks: O(n²) loops, N+1 queries, excessive I/O, memory leaks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to analyze"},
                    "focus_area": {"type": "string", "enum": ["cpu", "memory", "io", "all"], "default": "all"}
                },
                "required": ["file_path"]
            }
        },
        {
            "name": "suggest_optimization",
            "description": "Suggest performance optimizations: caching, lazy loading, indexing, algorithm improvements.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file"},
                    "bottleneck_type": {"type": "string", "description": "Type of bottleneck identified (optional)"}
                },
                "required": ["file_path"]
            }
        }
    ]
}


class SkillLoader:
    """Loads skill definitions and converts them to OpenAI function-calling format."""

    def __init__(self, config_dir: Optional[str] = None):
        """Initialize the skill loader.
        
        Args:
            config_dir: Path to config directory containing skills.json.
                       If None, uses default path.
        """
        if config_dir is None:
            # Default to web/config relative to this file
            config_dir = str(Path(__file__).parent.parent / "web" / "config")
        self.config_dir = Path(config_dir)
        self._skills_cache: Optional[dict] = None

    def _load_skills_config(self) -> dict:
        """Load skills.json configuration."""
        if self._skills_cache is not None:
            return self._skills_cache

        skills_file = self.config_dir / "skills.json"
        if not skills_file.exists():
            self._skills_cache = {"skills": [], "categories": []}
            return self._skills_cache

        with open(skills_file, "r", encoding="utf-8") as f:
            self._skills_cache = json.load(f)
        return self._skills_cache

    def get_skill_by_id(self, skill_id: str) -> Optional[dict]:
        """Get skill definition by ID."""
        config = self._load_skills_config()
        for skill in config.get("skills", []):
            if skill.get("id") == skill_id:
                return skill
        return None

    def get_tools_for_skill(self, skill_id: str) -> list[dict[str, Any]]:
        """Convert a skill to OpenAI function-calling format tools.
        
        Args:
            skill_id: The skill identifier
            
        Returns:
            List of tool definitions in OpenAI function-calling format
        """
        skill = self.get_skill_by_id(skill_id)
        if not skill:
            return []

        # Get tool templates for this skill
        tool_templates = SKILL_TOOL_TEMPLATES.get(skill_id, [])
        if not tool_templates:
            return []

        # Convert to OpenAI function-calling format
        tools = []
        for template in tool_templates:
            tool = {
                "type": "function",
                "function": {
                    "name": template["name"],
                    "description": template["description"],
                    "parameters": template["parameters"]
                }
            }
            tools.append(tool)

        return tools

    def get_tools_for_agent(self, skill_ids: list[str]) -> list[dict[str, Any]]:
        """Get all tools for an agent based on its skill IDs.
        
        Args:
            skill_ids: List of skill IDs assigned to the agent
            
        Returns:
            Combined list of all tool definitions
        """
        all_tools = []
        seen_names = set()

        for skill_id in skill_ids:
            tools = self.get_tools_for_skill(skill_id)
            for tool in tools:
                name = tool["function"]["name"]
                if name not in seen_names:
                    all_tools.append(tool)
                    seen_names.add(name)

        return all_tools

    def get_skill_description_for_prompt(self, skill_ids: list[str]) -> str:
        """Generate a description of available skills for system prompt.
        
        Args:
            skill_ids: List of skill IDs
            
        Returns:
            Formatted string describing available skills and their tools
        """
        if not skill_ids:
            return ""

        lines = ["You have access to the following specialized skills:"]
        lines.append("")

        for skill_id in skill_ids:
            skill = self.get_skill_by_id(skill_id)
            if not skill:
                continue

            tools = self.get_tools_for_skill(skill_id)
            if not tools:
                continue

            lines.append(f"## {skill.get('name', skill_id)}")
            lines.append(f"{skill.get('description', '')}")
            lines.append("")
            lines.append("Available tools:")
            for tool in tools:
                fn = tool["function"]
                lines.append(f"- {fn['name']}: {fn['description']}")
            lines.append("")

        return "\n".join(lines)


# Global instance for easy access
_default_loader: Optional[SkillLoader] = None


def get_skill_loader(config_dir: Optional[str] = None) -> SkillLoader:
    """Get or create the global skill loader instance."""
    global _default_loader
    if _default_loader is None or config_dir is not None:
        _default_loader = SkillLoader(config_dir)
    return _default_loader


def load_skill_tools(skill_ids: list[str], config_dir: Optional[str] = None) -> list[dict[str, Any]]:
    """Convenience function to load tools for given skill IDs.
    
    Args:
        skill_ids: List of skill IDs
        config_dir: Optional config directory path
        
    Returns:
        List of tool definitions in OpenAI function-calling format
    """
    loader = get_skill_loader(config_dir)
    return loader.get_tools_for_agent(skill_ids)
