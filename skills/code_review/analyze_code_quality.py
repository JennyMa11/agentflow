#!/usr/bin/env python3
"""Analyze code quality: complexity, duplication, style violations."""

import ast
import json
import os
import re
import sys
from pathlib import Path


def analyze_complexity(code: str) -> dict:
    """Analyze code complexity using simple heuristics."""
    lines = code.split('\n')
    
    # Count various complexity indicators
    issues = []
    
    # Check for long functions
    in_function = False
    function_start = 0
    function_name = ""
    function_lines = 0
    
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        
        # Detect function definition
        if stripped.startswith('def '):
            if in_function and function_lines > 50:
                issues.append({
                    "type": "long_function",
                    "severity": "warning",
                    "message": f"Function '{function_name}' is {function_lines} lines long",
                    "line": function_start
                })
            
            match = re.match(r'def\s+(\w+)', stripped)
            if match:
                function_name = match.group(1)
                function_start = i
                function_lines = 0
                in_function = True
        
        if in_function:
            function_lines += 1
    
    # Check for nested loops
    loop_depth = 0
    max_loop_depth = 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(('for ', 'while ')):
            loop_depth += 1
            max_loop_depth = max(max_loop_depth, loop_depth)
        elif stripped in ('break', 'continue') or not stripped.startswith(' '):
            loop_depth = max(0, loop_depth - 1)
    
    if max_loop_depth > 2:
        issues.append({
            "type": "deep_nesting",
            "severity": "warning",
            "message": f"Deep loop nesting detected (depth: {max_loop_depth})",
            "line": 0
        })
    
    # Check for magic numbers
    magic_numbers = re.findall(r'(?<!\w)(\d{2,})(?!\w)', code)
    if len(magic_numbers) > 5:
        issues.append({
            "type": "magic_numbers",
            "severity": "info",
            "message": f"Found {len(magic_numbers)} potential magic numbers",
            "line": 0
        })
    
    # Calculate simple complexity score
    complexity_score = 100
    complexity_score -= len([i for i in issues if i["severity"] == "critical"]) * 20
    complexity_score -= len([i for i in issues if i["severity"] == "warning"]) * 10
    complexity_score -= len([i for i in issues if i["severity"] == "info"]) * 2
    complexity_score = max(0, min(100, complexity_score))
    
    return {
        "score": complexity_score,
        "issues": issues,
        "metrics": {
            "lines": len(lines),
            "functions": len(re.findall(r'def\s+\w+', code)),
            "classes": len(re.findall(r'class\s+\w+', code)),
            "max_loop_depth": max_loop_depth
        }
    }


def main():
    # Read arguments
    arguments = json.loads(os.environ.get("SKILL_ARGUMENTS", "{}"))
    workspace_path = os.environ.get("WORKSPACE_PATH", ".")
    
    file_path = arguments.get("file_path")
    if not file_path:
        print(json.dumps({"error": "file_path is required"}))
        sys.exit(1)
    
    # Resolve file path
    full_path = Path(workspace_path) / file_path
    if not full_path.exists():
        print(json.dumps({"error": f"File not found: {file_path}"}))
        sys.exit(1)
    
    # Read and analyze file
    try:
        code = full_path.read_text(encoding="utf-8")
    except Exception as e:
        print(json.dumps({"error": f"Failed to read file: {e}"}))
        sys.exit(1)
    
    # Run analysis
    result = analyze_complexity(code)
    result["file"] = file_path
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
