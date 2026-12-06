# Local Code Navigator

A plugin for Claude Code and Codex. It adds two MCP servers for code navigation:
[Serena](https://github.com/oraios/serena) for symbols and references, and
[Semble](https://github.com/MinishLab/semble) for search by meaning. It also adds a short
rule that tells the agent when to use them, and when not to.

It is my plugin. The question I care about: does it help an agent find the right code in a
big project, and is the pair better than each tool alone? I measured it. In my setup the
answer is no, and the reason is simple: the agent does not use the tools.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/nav-dark.svg">
  <img alt="Correct answers per setup on 18 hard navigation questions, 54 runs each: my plugin 54, both 54, Serena only 54, Semble only 54, none 54. No run used Serena or Semble." src="docs/nav-light.svg">
</picture>

## What I measured

5 setups answered the same 18 questions about [Saleor](https://github.com/saleor/saleor),
a public Python codebase with 4,378 files, 3 times each:

| setup | MCP servers |
|---|---|
| my plugin | Serena + Semble, with the plugin's routing rule |
| both | Serena + Semble, no rule |
| Serena only | Serena |
| Semble only | Semble |
| none | Claude Code's own tools |

The questions are the hard kind: code described in words that are not in it, every real
caller of a function with look-alikes around, a call chain across several files, and what
breaks if a function changes. Every question has one checked answer, and a script checks
each answer against it and against look-alike decoys. Questions the model could answer with
no tools at all were dropped before the runs, 3 of 21.

- Every setup got 54 of 54 right.
- No run called Serena or Semble. The agent never even loaded their tool schemas, also in
  the setup whose rule tells it to use Semble for exactly these questions.
- A typical run was 2 or 3 grep commands and about 7 seconds, in every setup.

So with Claude Code 2.1.337 and `claude-sonnet-5-5`, these tools did not change what the
agent found, because it never reached for them. Full protocol, results and limits:
[BENCHMARKS.md](BENCHMARKS.md).

## Should you install it

Not to make the agent find code better: in my runs it found everything without the plugin,
and ignored the plugin when it was there. It can still make sense if you want to call Serena
or Semble yourself, or if your agent and model behave differently from mine. Measure it on
your own code first, the harness is below.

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
