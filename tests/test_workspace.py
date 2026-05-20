"""Tests for agentflow.workspace — file operations and shell commands."""

import json
from pathlib import Path

import pytest

from agentflow.workspace import Workspace


class TestWorkspace:
    def test_init(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        assert Path(ws.root_path) == sample_workspace

    def test_read_file(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        content = ws.read_file("main.py")
        assert "def hello" in content
        assert "return" in content

    def test_read_file_nonexistent(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        with pytest.raises(FileNotFoundError):
            ws.read_file("nonexistent.py")

    def test_write_file(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        ws.write_file("new_file.py", "print('hello')")

        content = (sample_workspace / "new_file.py").read_text(encoding="utf-8")
        assert "print('hello')" in content

    def test_write_file_creates_directories(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        ws.write_file("deep/nested/file.py", "x = 1")

        content = (sample_workspace / "deep" / "nested" / "file.py").read_text(encoding="utf-8")
        assert "x = 1" in content

    def test_edit_file(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        ws.edit_file("main.py", 'return "world"', 'return "universe"')

        content = (sample_workspace / "main.py").read_text(encoding="utf-8")
        assert "universe" in content
        assert "world" not in content

    def test_list_files(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        result = ws.list_files("*")
        assert result  # non-empty

    def test_list_files_with_glob(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        result = ws.list_files("*.py")
        assert result  # should find main.py

    def test_search_files(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        result = ws.search_files("def hello")
        assert result  # should find it in main.py

    def test_run_command_echo(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        result = ws.run_command("echo hello")
        assert result is not None

    def test_run_command_with_timeout(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        result = ws.run_command("echo ok", timeout=5)
        assert result is not None

    def test_path_traversal_blocked(self, sample_workspace):
        """Reading files outside workspace should raise ValueError."""
        ws = Workspace(str(sample_workspace))
        with pytest.raises(ValueError, match="traversal"):
            ws.read_file("../../etc/passwd")


class TestWorkspaceIntegration:
    def test_write_then_read(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        ws.write_file("test.txt", "Hello, AgentFlow!")
        content = ws.read_file("test.txt")
        assert "Hello, AgentFlow!" in content

    def test_edit_unique_string(self, sample_workspace):
        ws = Workspace(str(sample_workspace))
        # Use a unique string that appears only once
        ws.edit_file("main.py", 'def hello', 'def greet')
        modified = ws.read_file("main.py")
        assert "def greet" in modified
