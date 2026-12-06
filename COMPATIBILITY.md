# Compatibility

What was actually tested, and what was not. A row says "tested" only if a check ran and
was written down.

- **CI**: checked on every pull request by [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
- **Verified**: checked by hand, once, on the version shown
- **Expected**: no reason to think it fails, but never run
- **Unsupported**: not tested and not maintained

## Plugin 2.0.0

### Coding clients

| Client | Version | Install | MCP servers start | Tools checked | Status |
|---|---|---|---|---|---|
| Claude Code | 2.1.241 | manifest validated | yes | 21 tools | CI + Verified |
| Claude Code | 2.1.337 | MCP config written by Harbor 0.28.0, in Docker on linux/arm64 | both connected at start in 44 of 45 benchmark runs; in 1, Serena was still connecting | 21 Serena + 2 Semble tools | Verified 2026-12-06 |
| Codex CLI | 0.149.0 | from a local marketplace | yes | 23 tools | Verified |

CI runs `claude plugin validate --strict` on the plugin and the marketplace, and
`tests/mcp_contract.py` starts both servers for both contexts.

**Not checked yet:** installing in Claude Code from the public marketplace, on a machine
with no Serena or Semble added by hand. Until then, `${CLAUDE_PLUGIN_DATA}` and the plugin's
log path are expected to work, not verified. Issue #5.

### MCP servers

| Server | Pinned | Reports itself as | Notes |
|---|---|---|---|
| Serena | `serena-agent==2.1.0` | `2.1.0` | Latest release on 2026-12-06. Started with `--agent-interface tools`, because 2.x defaults to one `serena_repl` tool |
| Semble | `semble[mcp]==0.9.0` | `0.9.0` | Latest on PyPI on 2026-12-06 |

The Semble pin matters. `scripts/start_semble.py` overrides `_IndexCache._build_index`, a
private Semble API that has changed twice: 0.5.2 called it `_build_and_cache_index`, and
0.9.0 dropped its `ref` parameter. With the wrong version the server still starts, and
only fails on the first search. `tests/semble_api_contract.py` checks the shape in CI, also
once a week, so an upstream change shows up before a user hits it. Issue #2.

### Platforms

| OS | Arch | Status | How |
|---|---|---|---|
| macOS 15.6.1 | arm64 | Verified | local runs, both clients |
| macOS (latest runner) | arm64 | CI | `tests/mcp_contract.py` |
| Ubuntu (latest runner) | x86_64 | CI | full suite |
| Linux (Debian 12 in Docker) | arm64 | Verified | 72 benchmark runs, 2026-12-06 |
| Linux, other distributions | x86_64 | Expected | |
| macOS | x86_64 | Expected | |
| Windows | any | Unsupported | no maintainer |

### Runtime

| Component | Version | Status |
|---|---|---|
| Python | 3.12 (`>=3.12,<3.13`) | CI |
| uv / uvx | 0.11.30 | Verified |
| `filelock` | 3.32.4 | CI |

`scripts/start_semble.py` needs Python 3.12. Serena starts with `uvx --python 3.12`, so the
plugin does not use whatever Python is on your `PATH`.

## Support

Only the latest plugin version is supported, same as in [`SECURITY.md`](SECURITY.md).
Security fixes in Serena or Semble come from those projects. This repo pins exact
versions, so a fix there needs a release here.

## Keeping this file right

Update it in the same change that moves a pin, a manifest or a supported client. Move a
row from Expected to CI or Verified only together with the check behind it.
