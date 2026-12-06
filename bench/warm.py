"""Warm the package, language-server and model caches at image build time.

Runs against a throwaway project in /tmp, never against /app, so the corpus the agent
sees is exactly the pinned commit. Uses the same commands as the plugin's MCP config.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path("/opt/lcn")
WARM = Path("/tmp/lcn-warm")


def serena_pin() -> str:
    config = json.loads((PLUGIN / ".mcp.claude.json").read_text())
    args = config["mcpServers"]["serena"]["args"]
    return args[args.index("--from") + 1]


def warm_serena() -> None:
    subprocess.run(
        ["uvx", "--python", "3.12", "--from", serena_pin(), "serena", "project", "index", str(WARM)],
        check=True,
    )


def warm_semble() -> None:
    cmd = ["uv", "run", "--python", "3.12", "--script", str(PLUGIN / "scripts" / "start_semble.py")]
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "lcn-warm", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {"name": "search", "arguments": {"query": "add two numbers", "repo": str(WARM)}}},
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert proc.stdin and proc.stdout
    for request in requests:
        proc.stdin.write(json.dumps(request) + "\n")
    proc.stdin.flush()
    # Keep stdin open until the search answers: the server exits on EOF.
    for line in proc.stdout:
        try:
            reply = json.loads(line)
        except ValueError:
            continue
        if reply.get("id") == 2:
            if "error" in reply:
                sys.exit(f"semble warm-up search failed: {reply['error']}")
            break
    proc.stdin.close()
    proc.wait(timeout=60)


def main() -> None:
    WARM.mkdir(parents=True, exist_ok=True)
    (WARM / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    warm_serena()
    warm_semble()
    shutil.rmtree(WARM)
    # Drop the throwaway project's Semble index; the model stays in HF_HOME.
    for child in Path("/opt/lcn-data/semble-cache").glob("*"):
        if child.name != ".locks":
            shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink()


if __name__ == "__main__":
    main()
