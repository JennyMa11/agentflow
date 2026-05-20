#!/usr/bin/env python3
"""Audit project dependencies for known vulnerabilities."""

import json
import os
import re
import sys
from pathlib import Path


# Common vulnerable packages (simplified - in production, use a real CVE database)
VULNERABLE_PACKAGES = {
    "requests": {
        "versions": ["<2.20.0"],
        "cve": "CVE-2018-18074",
        "description": "Requests mishandles unintended 301 redirects"
    },
    "flask": {
        "versions": ["<1.0"],
        "cve": "CVE-2018-1000656",
        "description": "Denial of Service via crafted JSON"
    },
    "django": {
        "versions": ["<2.0.8"],
        "cve": "CVE-2018-14574",
        "description": "Open redirect possibility"
    },
    "pyyaml": {
        "versions": ["<5.1"],
        "cve": "CVE-2019-20477",
        "description": "Arbitrary code execution via yaml.load"
    },
    "jinja2": {
        "versions": ["<2.10.1"],
        "cve": "CVE-2019-8341",
        "description": "Server-Side Template Injection"
    },
    "paramiko": {
        "versions": ["<2.4.1"],
        "cve": "CVE-2018-1000805",
        "description": "Authentication bypass"
    }
}


def parse_requirements(content: str) -> list:
    """Parse requirements.txt content."""
    packages = []
    
    for line in content.split('\n'):
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('-'):
            continue
        
        # Parse package==version or package>=version
        match = re.match(r'^([a-zA-Z0-9_-]+)\s*([><=!~]+)\s*(.+)$', line)
        if match:
            packages.append({
                "name": match.group(1).lower(),
                "operator": match.group(2),
                "version": match.group(3)
            })
        else:
            # Just package name
            packages.append({
                "name": line.lower(),
                "operator": None,
                "version": None
            })
    
    return packages


def parse_package_json(content: str) -> list:
    """Parse package.json content."""
    packages = []
    
    try:
        data = json.loads(content)
        deps = data.get("dependencies", {})
        dev_deps = data.get("devDependencies", {})
        
        for name, version in {**deps, **dev_deps}.items():
            packages.append({
                "name": name.lower(),
                "operator": None,
                "version": version
            })
    except json.JSONDecodeError:
        pass
    
    return packages


def check_vulnerabilities(packages: list, severity: str) -> list:
    """Check packages against known vulnerabilities."""
    issues = []
    
    severity_levels = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    min_severity = severity_levels.get(severity, 1)
    
    for pkg in packages:
        pkg_name = pkg["name"]
        
        if pkg_name in VULNERABLE_PACKAGES:
            vuln = VULNERABLE_PACKAGES[pkg_name]
            
            issues.append({
                "package": pkg_name,
                "installed_version": pkg.get("version", "unknown"),
                "vulnerable_versions": vuln["versions"],
                "cve": vuln["cve"],
                "description": vuln["description"],
                "severity": "high",
                "recommendation": f"Upgrade {pkg_name} to a patched version"
            })
    
    return issues


def main():
    # Read arguments
    arguments = json.loads(os.environ.get("SKILL_ARGUMENTS", "{}"))
    workspace_path = os.environ.get("WORKSPACE_PATH", ".")
    
    manifest_path = arguments.get("manifest_path", "requirements.txt")
    severity = arguments.get("severity", "medium")
    
    # Resolve path
    full_path = Path(workspace_path) / manifest_path
    
    if not full_path.exists():
        print(json.dumps({"error": f"Manifest file not found: {manifest_path}"}))
        sys.exit(1)
    
    # Read and parse manifest
    try:
        content = full_path.read_text(encoding="utf-8")
    except Exception as e:
        print(json.dumps({"error": f"Failed to read manifest: {e}"}))
        sys.exit(1)
    
    # Detect file type and parse
    if manifest_path.endswith("requirements.txt"):
        packages = parse_requirements(content)
    elif manifest_path.endswith("package.json"):
        packages = parse_package_json(content)
    else:
        print(json.dumps({"error": f"Unsupported manifest type: {manifest_path}"}))
        sys.exit(1)
    
    # Check for vulnerabilities
    issues = check_vulnerabilities(packages, severity)
    
    result = {
        "manifest": manifest_path,
        "packages_found": len(packages),
        "vulnerabilities": len(issues),
        "issues": issues,
        "safe": len(issues) == 0
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
