#!/usr/bin/env python3
"""Backward-compatible entry point — delegates to agentflow.cli.main()."""

import sys
from pathlib import Path

# Ensure project root is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agentflow.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
