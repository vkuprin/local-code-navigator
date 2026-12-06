# Local Code Navigator

A plugin for Claude Code and Codex. It adds two MCP servers for code navigation:
[Serena](https://github.com/oraios/serena) for symbols and references, and
[Semble](https://github.com/MinishLab/semble) for search by meaning. It also adds a short
rule that tells the agent when to use them, and when not to.

It is my plugin, and I measured it. In my setup it does not pay off.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/eval-dark.svg">
  <img alt="Input tokens per run. August: my plugin 59,967, Serena defaults 45,120, no MCP 11,827. December: my plugin 51,046, Serena defaults 45,269, no MCP 43,413." src="docs/eval-light.svg">
</picture>

## What I measured

3 setups answered the same 6 questions about a real Python codebase, 3 times each: my
plugin, Serena with its own guidance, and Claude Code with no MCP servers.

- In August my plugin used 5.1x the input tokens of no MCP. In December it used 1.18x.
- The plugin did not change. Claude Code did. It now loads MCP tool schemas only when a
  tool is about to be used. And my August baseline ran with `--bare`, which made
  everything else look expensive.
- In December all 3 setups got 18 of 18 right. The plugin made no answer better.
- The agent called the plugin's tools in 4 of 18 runs. Most of the time it found the code
  with grep and read a few lines around it.
- Semantic search tied plain grep on the 2 questions where it should help.

How it was run, what the agent did in each run, and what was wrong with my August method:
[BENCHMARKS.md](BENCHMARKS.md).

## Should you install it

If you want fewer steps or better answers, probably not. On a strong model and real code
it costs about 1.2x the input tokens, and it is not more correct.

It can make sense if you want symbol lookups and search by meaning at hand anyway, and you
are fine with the extra tokens.

## Install

You need [`uv`](https://docs.astral.sh/uv/getting-started/installation/) on your `PATH`.
The first start downloads the pinned packages and a 32 MB embedding model.

Claude Code:

```bash
claude plugin marketplace add vkuprin/local-code-navigator
claude plugin install local-code-navigator@vkuprin-tools --scope user
```

Then run `/reload-plugins`, and check it with `/mcp`.

Codex:

```bash
codex plugin marketplace add vkuprin/local-code-navigator
codex plugin add local-code-navigator@vkuprin-tools
```

Then start a new thread.

If you already added Serena or Semble by hand, remove them first, so the tools are not
loaded twice: `claude mcp remove serena`, `claude mcp remove semble`, or the same with
`codex mcp remove`.

<details>
<summary>Update, uninstall, and moving from 1.0.x</summary>

Update:

```bash
claude plugin marketplace update vkuprin-tools
claude plugin update local-code-navigator@vkuprin-tools --scope user

codex plugin marketplace upgrade vkuprin-tools
codex plugin add local-code-navigator@vkuprin-tools
```

Uninstall:

```bash
claude plugin uninstall local-code-navigator@vkuprin-tools --scope user
codex plugin remove local-code-navigator@vkuprin-tools
```

Claude Code deletes the plugin's data folder on uninstall, unless you pass `--keep-data`.
Codex and Semble can leave package, model and index caches in the usual cache folders.

Version 1.1.0 renamed the plugin from `serena-semble`. Remove the old one first:

```bash
claude plugin uninstall serena-semble@vkuprin-tools --scope user
claude plugin marketplace update vkuprin-tools
claude plugin install local-code-navigator@vkuprin-tools --scope user
```

</details>

## What it adds

| Question | First tool to use |
|---|---|
| Where is behaviour like this implemented? | Semble |
| What is this symbol, and who calls it? | Serena |
| Where does this exact string occur? | built-in search |
| What does this file do? | built-in file reading |

A hook reminds the agent of this table once per session. It never blocks by default. Set
`LCN_ROUTING_HOOK=off` to silence it, or `LCN_ROUTING_HOOK=block` to enforce it. In block
mode, put `MCP_FALLBACK=1` in front of a shell command to let it through.

## Measure your own setup

The benchmark is the more useful part of this repo. It runs the same questions 3 ways:
with your MCP setup, with the tool's own defaults, and with no MCP. Then it compares input
tokens, correct answers, tool calls and cost.

The middle setup is the one people skip, and the one that matters. Beating "no tools" is
easy. Beating the tool's own defaults is the real claim.

- [`bench/`](bench/): the December version. It runs on
  [Harbor](https://github.com/harbor-framework/harbor), one Docker container per run.
  Commands are in "Reproducing v2" in [BENCHMARKS.md](BENCHMARKS.md).
- [`tests/routing_eval.py`](tests/routing_eval.py): the August version, with
  `claude -p --bare`. How it works, and the mistakes it made: [evals/README.md](evals/README.md).

## Versions and data

| Server | Pinned | Reports itself as |
|---|---|---|
| Serena | `serena-agent==2.1.0`, started with `--agent-interface tools` | `2.1.0` |
| Semble | `semble[mcp]==0.9.0` | `0.9.0` |

- Both servers run locally on Python 3.12. No credentials are bundled.
- Claude Code keeps the model and the index in the plugin's data folder. Codex uses the
  usual cache folders.
- Each session starts its own Serena process and language server. On a large TypeScript
  repo that once took about 856 MB.
- The Semble launcher locks index writes through a private Semble API. That API has
  changed twice, so the pin matters, and CI checks it every week.
- What is tested, and what is only expected to work: [COMPATIBILITY.md](COMPATIBILITY.md).

## Tests

None of these need credentials.

```bash
uv run --python 3.12 --script tests/parse_config.py
uv run --python 3.12 --script tests/semble_api_contract.py
python3 tests/mcp_contract.py            # add --skip-search to skip the index build
python3 tests/hook_contract.py
python3 tests/concurrent_index.py --procs 4 --trials 1
claude plugin validate plugins/local-code-navigator --strict
claude plugin validate . --strict
```

CI runs them on Ubuntu and macOS, and once a week, because upstream releases are what
break the pins.

## License

[MIT](LICENSE). Serena and Semble have their own licenses.
