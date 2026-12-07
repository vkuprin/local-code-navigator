# Roadmap

## Why this exists

Finding code is not one problem. Sometimes you know what the code does but not its name.
Sometimes you need every real caller of a function. Sometimes you need one exact string.
Each needs a different tool.

So the plugin ships the tools together with a short rule for picking one:

- Semble finds code by meaning, when you do not know the names.
- Serena finds symbols, callers and implementations, and edits whole symbols.
- The client's own tools stay the right choice for exact strings and for reading a file you
  can already name.

Installing the plugin adds the tools and the rule. Removing it removes both. Nobody pays
for instructions about tools they do not have.

## Principles

- Match the tool to the question. No tool should be the default for everything.
- Measure before writing a rule. A rule needs a question it fixes, not a feeling.
- Count tokens and correctness separately. Fewer calls only help if the answer is still right.
- Keep the guidance small. Add a sentence only for a failure that keeps coming back.
- Stay local and easy to inspect. Say what gets downloaded, cached and started.
- Keep Claude Code and Codex on the same rule, even with different manifests.

## What the measurements say

On 18 hard navigation questions about Saleor, grep alone was right every time. Made to work
through the tools, the agent found the right code in 54 of 54 runs with Serena (symbol tools
only), but with every caller line number one too low; 44 with Semble; 51 with both. Left free
to choose, it called them 0 times in 216 runs. Details in [BENCHMARKS.md](BENCHMARKS.md).

So the routing claim the plugin was built on does not hold today: the agent does not need the
tools on these questions, and does not reach for them.

## What this repo is for now

The benchmark is the more useful part. It runs the same questions with and without each
tool, with built-in search removed or left in, and scores every answer with a script.
`bench/` does it on Harbor, one Docker container per run.

## Next

- Questions where grep fails, to see where the tools help. The current set can only show
  where they hurt.
- Longer tasks than a single question, such as a refactor across many files.

Closed, not planned for now: a clean install check on a fresh machine
([#5](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/5)), memory and cache metrics
([#6](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/6)), and a Semble locking contract
([#2](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/2)).

Done: [a public test codebase and harness](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/1),
[CI for both plugin formats and MCP startup](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/4),
[a tested compatibility table](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/3), and
[routing regression cases](https://github.com/vkuprin/grep-vs-serena-vs-semble/issues/7).

## Not goals

- Replacing normal file reading or exact-string search with MCP calls.
- Claiming that semantic or symbol tools are cheaper or more accurate for every task.
- Building a general framework for coding agents.
- Hiding downloads, memory use, caches or version limits.
