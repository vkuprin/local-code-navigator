# Local Code Navigator

A plugin for Claude Code and Codex. It adds two MCP servers for code navigation:
[Serena](https://github.com/oraios/serena) for symbols and references, and
[Semble](https://github.com/MinishLab/semble) for search by meaning. It also adds a short
rule that tells the agent when to use them, and when not to.

It is my plugin. The question I care about: does it help an agent find the right code in a
big project, and is the pair better than each tool alone? I measured it. In my setup the
answer is no. With grep the agent found everything. Made to work through Serena or Semble,
it found less.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/nav-dark.svg">
  <img alt="Correct answers of 54: grep only 54, Serena only 42, Semble only 44, Serena + Semble 40, my plugin with its hook 51." src="docs/nav-light.svg">
</picture>

## What I measured

18 hard questions about [Saleor](https://github.com/saleor/saleor), a public Python codebase
with 4,378 files, 3 runs each, so 54 runs per setup:

| setup | correct | what the agent has |
|---|---:|---|
| grep only | 54 of 54 | Claude Code's own tools |
| Serena only | 42 of 54 | Serena; Bash, Grep and Glob removed |
| Semble only | 44 of 54 | Semble; Bash, Grep and Glob removed |
| Serena + Semble | 40 of 54 | both; Bash, Grep and Glob removed |
| my plugin + hook | 51 of 54 | both, the routing rule, and the plugin's hook blocking grep and find |

The questions are the hard kind: code described in words that are not in it, every real
caller of a function with look-alikes around, a call chain across several files, and what
breaks if a function changes. A script checks every answer against a verified answer and
look-alike decoys. Questions the model could answer with no tools were dropped first.

Why the tools lost:

- **Serena counts lines from 0.** Every wrong Serena-only answer had the right call sites,
  each one line too early. Serena finds the real callers; the agent copies its line numbers.
- **Semble finds similar code, not every caller.** On "what must change" questions it missed
  the callers that import the function under another name, and the one direct call hidden
  among 75 calls of a same-named wrapper.
- **The hook is easy to get past.** It points the agent to `MCP_FALLBACK=1`, and the agent
  used it in 25 of 54 runs to run grep anyway.

And when the agent may choose, it does not choose them: in 216 more runs with the tools
available next to grep, it called Serena or Semble 0 times and got every answer right.

Full protocol, results and limits: [BENCHMARKS.md](BENCHMARKS.md).

## Should you install it

Not to make the agent find code better: grep alone did better in my runs. If you use
Serena, add 1 to every line number it gives you. Measure it on your own code first, the
harness is below.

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

- [`bench/`](bench/): the current version. It runs on
  [Harbor](https://github.com/harbor-framework/harbor), one Docker container per run, and
  scores every answer with a script. The navigation run is `make_tasks.py --set nav`;
  commands are in [BENCHMARKS.md](BENCHMARKS.md).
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
