# grep vs Serena vs Semble

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.svg">
  <img alt="grep vs Serena vs Semble: which one helps a coding agent find the right code?" src="docs/hero-light.svg">
</picture>

Does a coding agent find the right code better with plain grep, with
[Serena](https://github.com/oraios/serena) (symbols and references), with
[Semble](https://github.com/MinishLab/semble) (search by meaning), or with both? This repo
measures it, and ships the plugin that started the question: **Local Code Navigator**, which
adds both servers to Claude Code and Codex with a short rule for when to use them.

The plugin is mine. The question I care about: does it help an agent find the right code in a
big project, and is the pair better than each tool alone? I measured it on two codebases,
and the short answer is no. With grep alone the agent found the right code almost every
time. Serena found as much, but gave every line number one too low. Semble found less. And
when the agent could choose, it almost never picked them.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/ts-dark.svg">
  <img alt="TypeScript set, right code found of 45: grep only 44, Serena 45, Serena full 44, Semble 27, Serena + Semble 45, my plugin with free choice 43." src="docs/ts-light.svg">
</picture>

## What I measured

**A hard TypeScript set.** 15 questions about [Outline](https://github.com/outline/outline)
(2,494 TypeScript files), built so a careful grep is likely to get them wrong: calls of one
method among many methods with the same name, uses through renamed imports and re-exports,
indirect subclasses, overrides. The answers come from the TypeScript compiler itself.

**An easier Python set.** 18 questions about [Saleor](https://github.com/saleor/saleor)
(4,378 Python files): code described in words that are not in it, every real caller, call
chains, and what must change when a function changes.

3 runs per question. In the "no grep" setups the agent has no Bash, Grep or Glob, so it has
to find code through the MCP tools.

| setup | TypeScript, found of 45 | exact | Python, found of 54 | exact |
|---|---:|---:|---:|---:|
| grep only | 44 | 43 | 54 | 54 |
| Serena, symbol tools, no grep | 45 | 22 | 54 | 42 |
| Serena with its own search, no grep | 44 | 27 | | |
| Semble, no grep | 27 | 27 | 44 | 44 |
| Serena + Semble, no grep | 45 | 21 | 51 | 40 |
| my plugin, free choice | 43 | 41 | 54 | 54 |

"Found" counts a site when its line number is off by 1. "Exact" needs every line exact. A
script checks every answer against a verified answer and look-alike decoys. Questions the
model could answer with no tools were dropped first.

What the failed runs show:

- **Serena finds the right code, with the wrong line numbers.** It counts lines from 0, and
  the agent copies the numbers. All 35 runs of Serena with symbol tools that missed the exact
  line (12 Python, 23 TypeScript) named the right sites, each one line early. Serena with its
  own search also missed one site once. If you use it, add 1.
- **Semble finds similar code, not every use.** It missed real call sites, uses through
  renamed imports, and overriding methods. On TypeScript it took 26 s and about 256,000
  input tokens per run, against 8 s and 54,000 for grep.
- **Grep missed once.** One TypeScript run left out one call site, out of 45.
- **The agent does not choose them.** With the tools next to grep it called them in 1 of 45
  TypeScript runs and 0 of 216 Python runs. With every tool schema loaded up front instead
  of on demand: 4 of 45 and 7 of 216, at about 2.2 to 2.4x the input tokens.

### Fixing Serena's line numbers

The benchmark found the problem, so I used it to fix it. The plugin's guidance already said
"Serena locations are 0-based, add 1", but the agent mostly ignored it. A hook that repeats
that sentence right after every Serena call fixed it:

| exact line, questions with line numbers | Serena, no guidance | + plugin guidance | + reminder after each Serena call |
|---|---:|---:|---:|
| Python (Saleor) | 0 of 12 | 9 of 12 | 12 of 12 |
| TypeScript (Outline) | 1 of 24 | 5 of 24 | 23 of 24 |
| TypeScript, held-out set, run once | 2 of 24 | 15 of 24 | 24 of 24 |

The held-out set was 8 new questions written before the fix and not looked at while tuning
it. Version 2.1.0 of the plugin ships the reminder.

### On a weaker model

The same TypeScript set with `claude-haiku-5-5` instead of `claude-sonnet-5-5`, to see whether
the tools help when the model is weaker. Right code found, of 45: grep only 44, Serena without
grep (with the fix) 43, Semble without grep 22, my plugin with free choice 44. Grep was still
at the ceiling. The one difference: with free choice, haiku called the tools in 17 of 45 runs,
where sonnet called them in 1, and its Serena answers had exact lines in 13 of 13.

The questions were written with the help of AI agents, checked against the compiler, the
corpus and with scripts, and reviewed by me, with every expected answer and 15 transcripts read. Full transcripts of every run on the public codebases:
[navigation-traces-2026-12.tar.gz](https://github.com/vkuprin/grep-vs-serena-vs-semble/releases/download/v2.1.0/navigation-traces-2026-12.tar.gz).
Full protocol, results, intervals and limits: [BENCHMARKS.md](BENCHMARKS.md).

## Should you install it

Not to find more code: grep found almost everything. If you do use Serena, the plugin now
makes the agent report its line numbers correctly. Measure it on your own code first, the
harness is below.

## Install

You need [`uv`](https://docs.astral.sh/uv/getting-started/installation/) on your `PATH`.
The first start downloads the pinned packages and a 32 MB embedding model.

Claude Code:

```bash
claude plugin marketplace add vkuprin/grep-vs-serena-vs-semble
claude plugin install local-code-navigator@vkuprin-tools --scope user
```

Then run `/reload-plugins`, and check it with `/mcp`.

Codex:

```bash
codex plugin marketplace add vkuprin/grep-vs-serena-vs-semble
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
