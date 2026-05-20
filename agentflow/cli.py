"""CLI entrypoint for AgentFlow — starts the web server."""

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentflow",
        description="AgentFlow — Multi-agent coding platform",
    )
    parser.add_argument("--port", type=int, default=8765, help="Server port (default: 8765)")
    parser.add_argument("--host", default="0.0.0.0", help="Server host (default: 0.0.0.0)")

    args = parser.parse_args(argv)

    # Import and run the web server
    import importlib.util
    from pathlib import Path

    server_path = Path(__file__).parent.parent / "web" / "server.py"
    if not server_path.exists():
        print(f"Error: web/server.py not found at {server_path}", file=sys.stderr)
        return 1

    spec = importlib.util.spec_from_file_location("web_server", str(server_path))
    module = importlib.util.module_from_spec(spec)

    # Pass args to the server module
    module.HOST = args.host  # type: ignore
    module.PORT = args.port  # type: ignore
    spec.loader.exec_module(module)
    module.main()

    return 0


if __name__ == "__main__":
    sys.exit(main())
