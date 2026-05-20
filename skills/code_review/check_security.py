#!/usr/bin/env python3
"""Scan code for security vulnerabilities: SQL injection, XSS, hardcoded secrets."""

import json
import os
import re
import sys
from pathlib import Path


# Security patterns to detect
SECURITY_PATTERNS = {
    "sql_injection": {
        "severity": "critical",
        "patterns": [
            r'(?i)(execute|cursor\.execute)\s*\(\s*["\'].*%s',
            r'(?i)(execute|cursor\.execute)\s*\(\s*f["\']',
            r'(?i)(execute|cursor\.execute)\s*\(\s*["\'].*\+',
            r'(?i)(execute|cursor\.execute)\s*\(\s*["\'].*\.format',
        ],
        "message": "Potential SQL injection vulnerability"
    },
    "xss": {
        "severity": "high",
        "patterns": [
            r'(?i)innerHTML\s*=',
            r'(?i)document\.write\s*\(',
            r'(?i)eval\s*\(',
            r'(?i)\.html\s*\(',
        ],
        "message": "Potential XSS vulnerability"
    },
    "hardcoded_secrets": {
        "severity": "critical",
        "patterns": [
            r'(?i)(password|passwd|pwd)\s*=\s*["\'][^"\']+["\']',
            r'(?i)(secret|api_key|apikey|token)\s*=\s*["\'][^"\']+["\']',
            r'(?i)(aws_access_key_id|aws_secret_access_key)\s*=\s*["\']',
            r'(?i)-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----',
        ],
        "message": "Hardcoded secret detected"
    },
    "unsafe_functions": {
        "severity": "high",
        "patterns": [
            r'\beval\s*\(',
            r'\bexec\s*\(',
            r'\b__import__\s*\(',
            r'\bsubprocess\.call\s*\(\s*["\']',
            r'\bos\.system\s*\(',
        ],
        "message": "Unsafe function usage"
    },
    "path_traversal": {
        "severity": "high",
        "patterns": [
            r'(?i)open\s*\(\s*.*\+.*["\']\.\.["\']',
            r'(?i)Path\s*\(\s*.*\+.*["\']\.\.["\']',
        ],
        "message": "Potential path traversal vulnerability"
    }
}


def scan_file(file_path: str, code: str, severity_threshold: str = "medium") -> list:
    """Scan a file for security issues."""
    issues = []
    lines = code.split('\n')
    
    severity_levels = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    min_severity = severity_levels.get(severity_threshold, 1)
    
    for vuln_type, config in SECURITY_PATTERNS.items():
        if severity_levels.get(config["severity"], 0) < min_severity:
            continue
        
        for pattern in config["patterns"]:
            for i, line in enumerate(lines, 1):
                if re.search(pattern, line):
                    issues.append({
                        "type": vuln_type,
                        "severity": config["severity"],
                        "message": config["message"],
                        "file": file_path,
                        "line": i,
                        "code": line.strip()[:100]
                    })
    
    return issues


def main():
    # Read arguments
    arguments = json.loads(os.environ.get("SKILL_ARGUMENTS", "{}"))
    workspace_path = os.environ.get("WORKSPACE_PATH", ".")
    
    file_path = arguments.get("file_path")
    if not file_path:
        print(json.dumps({"error": "file_path is required"}))
        sys.exit(1)
    
    severity_threshold = arguments.get("severity_threshold", "medium")
    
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
    
    # Scan for issues
    issues = scan_file(file_path, code, severity_threshold)
    
    # Categorize by severity
    critical_count = len([i for i in issues if i["severity"] == "critical"])
    high_count = len([i for i in issues if i["severity"] == "high"])
    medium_count = len([i for i in issues if i["severity"] == "medium"])
    
    result = {
        "file": file_path,
        "total_issues": len(issues),
        "critical": critical_count,
        "high": high_count,
        "medium": medium_count,
        "issues": issues,
        "safe": len(issues) == 0
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
