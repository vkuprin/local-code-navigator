"""Build Semble's index for /app at image build time, so no run pays for it.

The index lives in SEMBLE_CACHE_LOCATION, outside /app, so setups without Semble see the
exact corpus. Uses the plugin's own launcher, like the agent does.
"""

from __future__ import annotations

import json
import subprocess
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else "/app"
cmd = ["uv", "run", "--python", "3.12", "--script", "/opt/lcn/scripts/start_semble.py"]
requests = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize",
     "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "lcn-warm-index", "version": "0"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
     "params": {"name": "search", "arguments": {"query": "checkout payment", "repo": REPO}}},
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
assert proc.stdin and proc.stdout
for request in requests:
    proc.stdin.write(json.dumps(request) + "\n")
proc.stdin.flush()
for line in proc.stdout:
    try:
        reply = json.loads(line)
    except ValueError:
        continue
    if reply.get("id") == 2:
        if "error" in reply or reply.get("result", {}).get("isError"):
            sys.exit(f"semble index build failed: {json.dumps(reply)[:500]}")
        print("semble index built for", REPO)
        break
proc.stdin.close()
proc.wait(timeout=120)
