#!/usr/bin/env python3
"""Scan for OWASP Top 10 vulnerabilities."""

import json
import os
import re
import sys
from pathlib import Path


# OWASP Top 10 vulnerability patterns
OWASP_PATTERNS = {
    "injection": {
        "name": "Injection",
        "description": "SQL, NoSQL, OS, LDAP injection vulnerabilities",
        "patterns": [
            r'(?i)(execute|cursor\.execute)\s*\(\s*["\'].*%',
            r'(?i)(execute|cursor\.execute)\s*\(\s*f["\']',
            r'(?i)os\.system\s*\(',
            r'(?i)subprocess\.call\s*\(\s*["\']',
            r'(?i)eval\s*\(',
            r'(?i)exec\s*\(',
        ]
    },
    "broken_auth": {
        "name": "Broken Authentication",
        "description": "Weak password storage, session management issues",
        "patterns": [
            r'(?i)(password|passwd|pwd)\s*=\s*["\'][^"\']+["\']',
            r'(?i)md5\s*\(',
            r'(?i)sha1\s*\(',
            r'(?i)session\[.*\]\s*=',
        ]
    },
    "sensitive_data": {
        "name": "Sensitive Data Exposure",
        "description": "Hardcoded secrets, insecure storage",
        "patterns": [
            r'(?i)(api_key|apikey|secret|token)\s*=\s*["\'][^"\']+["\']',
            r'(?i)-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----',
            r'(?i)(aws_access_key_id|aws_secret_access_key)\s*=\s*["\']',
        ]
    },
    "xxe": {
        "name": "XML External Entities",
        "description": "XML parsing vulnerabilities",
        "patterns": [
            r'(?i)xml\.etree\.ElementTree\.parse',
            r'(?i)lxml\.etree\.parse',
            r'(?i)xml\.dom\.minidom\.parse',
        ]
    },
    "broken_access": {
        "name": "Broken Access Control",
        "description": "Missing authorization checks",
        "patterns": [
            r'(?i)@app\.route.*methods.*POST',
            r'(?i)def\s+\w*admin\w*',
            r'(?i)if\s+.*role\s*==\s*["\']admin["\']',
        ]
    },
    "misconfig": {
        "name": "Security Misconfiguration",
        "description": "Debug mode, default credentials",
        "patterns": [
            r'(?i)DEBUG\s*=\s*True',
            r'(?i)SECRET_KEY\s*=\s*["\']dev["\']',
            r'(?i)ALLOWED_HOSTS\s*=\s*\[.*\*.*\]',
        ]
    },
    "xss": {
        "name": "Cross-Site Scripting",
        "description": "XSS vulnerabilities",
        "patterns": [
            r'(?i)innerHTML\s*=',
            r'(?i)document\.write\s*\(',
            r'(?i)\|\s*safe',
            r'(?i)mark_safe\s*\(',
        ]
    },
    "deserialization": {
        "name": "Insecure Deserialization",
        "description": "Unsafe deserialization",
        "patterns": [
            r'(?i)pickle\.loads?\s*\(',
            r'(?i)yaml\.load\s*\([^)]*\)',
            r'(?i)marshal\.loads?\s*\(',
        ]
    },
    "logging": {
        "name": "Insufficient Logging",
        "description": "Missing security event logging",
        "patterns": [
            r'(?i)except.*:\s*$',
            r'(?i)except.*:\s*pass',
        ]
    }
}


def scan_owasp(file_path: str, code: str) -> list:
    """Scan code for OWASP Top 10 vulnerabilities."""
    issues = []
    lines = code.split('\n')
    
    for vuln_id, config in OWASP_PATTERNS.items():
        for pattern in config["patterns"]:
            for i, line in enumerate(lines, 1):
                if re.search(pattern, line):
                    issues.append({
                        "owasp_category": vuln_id,
                        "name": config["name"],
                        "description": config["description"],
                        "file": file_path,
                        "line": i,
                        "code": line.strip()[:100],
                        "severity": "high" if vuln_id in ["injection", "sensitive_data", "xxe"] else "medium"
                    })
    
    return issues


def main():
    # Read arguments
    arguments = json.loads(os.environ.get("SKILL_ARGUMENTS", "{}"))
    workspace_path = os.environ.get("WORKSPACE_PATH", ".")
    
    target_path = arguments.get("target_path", ".")
    scan_type = arguments.get("scan_type", "full")
    
    # Resolve path
    full_path = Path(workspace_path) / target_path
    
    if not full_path.exists():
        print(json.dumps({"error": f"Path not found: {target_path}"}))
        sys.exit(1)
    
    # Scan files
    all_issues = []
    files_scanned = 0
    
    if full_path.is_file():
        files_to_scan = [full_path]
    else:
        files_to_scan = list(full_path.rglob("*.py"))
    
    for file_path in files_to_scan:
        try:
            code = file_path.read_text(encoding="utf-8")
            rel_path = str(file_path.relative_to(workspace_path))
            issues = scan_owasp(rel_path, code)
            all_issues.extend(issues)
            files_scanned += 1
        except Exception:
            continue
    
    # Categorize issues
    categories = {}
    for issue in all_issues:
        cat = issue["owasp_category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(issue)
    
    result = {
        "files_scanned": files_scanned,
        "total_issues": len(all_issues),
        "categories": {cat: len(issues) for cat, issues in categories.items()},
        "issues": all_issues[:50],  # Limit output
        "safe": len(all_issues) == 0
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
