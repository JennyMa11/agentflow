#!/usr/bin/env python3
"""Validate code best practices: naming, error handling, documentation."""

import json
import os
import re
import sys
from pathlib import Path


def validate_naming(code: str) -> list:
    """Check naming conventions."""
    issues = []
    lines = code.split('\n')
    
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        
        # Check function names (should be snake_case)
        func_match = re.match(r'def\s+([A-Z]\w*)\s*\(', stripped)
        if func_match:
            issues.append({
                "type": "naming",
                "severity": "warning",
                "message": f"Function '{func_match.group(1)}' should use snake_case",
                "line": i
            })
        
        # Check variable names (avoid single letter except loop vars)
        var_match = re.match(r'^(\s*)([a-z])\s*=\s*', line)
        if var_match and stripped not in ('i', 'j', 'k', 'x', 'y', 'z'):
            issues.append({
                "type": "naming",
                "severity": "info",
                "message": f"Consider more descriptive variable name",
                "line": i
            })
    
    return issues


def validate_error_handling(code: str) -> list:
    """Check for proper error handling."""
    issues = []
    lines = code.split('\n')
    
    # Check for bare except
    for i, line in enumerate(lines, 1):
        if re.search(r'except\s*:', line):
            issues.append({
                "type": "error_handling",
                "severity": "warning",
                "message": "Bare except clause - specify exception type",
                "line": i
            })
        
        # Check for pass in except
        if re.search(r'except.*:\s*$', line):
            next_line = lines[i].strip() if i < len(lines) else ""
            if next_line == "pass":
                issues.append({
                    "type": "error_handling",
                    "severity": "warning",
                    "message": "Empty except block - consider logging or handling",
                    "line": i
                })
    
    return issues


def validate_documentation(code: str) -> list:
    """Check for documentation."""
    issues = []
    lines = code.split('\n')
    
    in_function = False
    function_line = 0
    has_docstring = False
    
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        
        if stripped.startswith('def '):
            # Check previous function
            if in_function and not has_docstring:
                issues.append({
                    "type": "documentation",
                    "severity": "info",
                    "message": "Function missing docstring",
                    "line": function_line
                })
            
            in_function = True
            function_line = i
            has_docstring = False
        
        if in_function and stripped.startswith('"""') or stripped.startswith("'''"):
            has_docstring = True
    
    return issues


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
    
    # Read file
    try:
        code = full_path.read_text(encoding="utf-8")
    except Exception as e:
        print(json.dumps({"error": f"Failed to read file: {e}"}))
        sys.exit(1)
    
    # Run validations
    all_issues = []
    all_issues.extend(validate_naming(code))
    all_issues.extend(validate_error_handling(code))
    all_issues.extend(validate_documentation(code))
    
    # Calculate score
    score = 100
    for issue in all_issues:
        if issue["severity"] == "critical":
            score -= 15
        elif issue["severity"] == "warning":
            score -= 10
        elif issue["severity"] == "info":
            score -= 2
    score = max(0, min(100, score))
    
    result = {
        "file": file_path,
        "score": score,
        "total_issues": len(all_issues),
        "issues": all_issues,
        "categories": {
            "naming": len([i for i in all_issues if i["type"] == "naming"]),
            "error_handling": len([i for i in all_issues if i["type"] == "error_handling"]),
            "documentation": len([i for i in all_issues if i["type"] == "documentation"])
        }
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
