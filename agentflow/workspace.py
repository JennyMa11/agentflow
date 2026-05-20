"""Workspace file operations for agents."""

import fnmatch
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any


class Workspace:
    """Manages file operations within a workspace directory.

    All paths are relative to the workspace root. Security checks prevent
    path traversal attacks.
    """

    def __init__(self, root_path: str):
        self.root_path = Path(root_path).resolve()
        self.root_path.mkdir(parents=True, exist_ok=True)

    def _validate_path(self, rel_path: str) -> Path:
        """Resolve and validate that a path stays within workspace root."""
        # Normalize and resolve
        target = (self.root_path / rel_path).resolve()
        # Check containment
        if not (target == self.root_path or str(target).startswith(str(self.root_path) + os.sep)):
            raise ValueError(f"Path traversal denied: {rel_path}")
        return target

    def read_file(self, rel_path: str) -> str:
        """Read a file's content. Path is relative to workspace root."""
        path = self._validate_path(rel_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {rel_path}")
        if not path.is_file():
            raise IsADirectoryError(f"Not a file: {rel_path}")
        return path.read_text(encoding="utf-8")

    def write_file(self, rel_path: str, content: str) -> dict:
        """Write content to a file. Creates parent dirs as needed."""
        path = self._validate_path(rel_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {"path": rel_path, "size": len(content)}

    def edit_file(self, rel_path: str, old_string: str, new_string: str) -> dict:
        """Find and replace in a file. Returns info about the edit."""
        path = self._validate_path(rel_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {rel_path}")
        content = path.read_text(encoding="utf-8")
        count = content.count(old_string)
        if count == 0:
            raise ValueError(f"String not found in {rel_path}")
        if count > 1:
            raise ValueError(f"Multiple matches ({count}) found in {rel_path}. Be more specific.")
        new_content = content.replace(old_string, new_string, 1)
        path.write_text(new_content, encoding="utf-8")
        return {"path": rel_path, "replacements": 1}

    def list_files(self, pattern: str = "*") -> list[dict]:
        """List files matching a glob pattern. Returns file info dicts."""
        results = []
        for f in sorted(self.root_path.rglob(pattern)):
            # Skip hidden dirs and common ignore patterns
            parts = f.relative_to(self.root_path).parts
            if any(p.startswith(".") for p in parts):
                continue
            if any(p in ("__pycache__", "node_modules", ".venv", ".git") for p in parts):
                continue
            rel = str(f.relative_to(self.root_path))
            results.append({
                "path": rel,
                "type": "dir" if f.is_dir() else "file",
                "size": f.stat().st_size if f.is_file() else 0,
            })
            if len(results) >= 500:
                break
        return results

    def search_files(self, pattern: str, file_glob: str = "*") -> list[dict]:
        """Search for a regex pattern in files. Returns matches with context."""
        results = []
        regex = re.compile(pattern, re.IGNORECASE)
        for f in sorted(self.root_path.rglob(file_glob)):
            if not f.is_file():
                continue
            rel = str(f.relative_to(self.root_path))
            parts = f.relative_to(self.root_path).parts
            if any(p.startswith(".") for p in parts):
                continue
            if any(p in ("__pycache__", "node_modules", ".venv", ".git") for p in parts):
                continue
            # Skip binary files
            try:
                lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
            for i, line in enumerate(lines):
                if regex.search(line):
                    ctx_before = lines[max(0, i - 1):i]
                    ctx_after = lines[i + 1:i + 2]
                    results.append({
                        "file": rel,
                        "line": i + 1,
                        "match": line.rstrip(),
                        "context_before": [l.rstrip() for l in ctx_before],
                        "context_after": [l.rstrip() for l in ctx_after],
                    })
                    if len(results) >= 200:
                        return results
        return results

    def run_command(self, cmd: str, timeout: int = 30) -> dict:
        """Run a shell command in the workspace directory.

        Returns dict with stdout, stderr, and returncode.
        """
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(self.root_path),
            )
            return {
                "stdout": result.stdout[-10000:] if result.stdout else "",
                "stderr": result.stderr[-5000:] if result.stderr else "",
                "returncode": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {"stdout": "", "stderr": f"Command timed out after {timeout}s", "returncode": -1}
        except Exception as e:
            return {"stdout": "", "stderr": str(e), "returncode": -1}
