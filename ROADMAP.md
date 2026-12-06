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

In December 2026, on a real codebase with Claude Code 2.1.337 and `claude-sonnet-5-5`, the
plugin used 1.18x the input tokens of no MCP and was not more correct: 18 of 18 in every
setup. The agent called its tools in 4 of 18 runs. In August the same plugin cost 5.1x.
The difference came from Claude Code, not from the plugin. Details in
[BENCHMARKS.md](BENCHMARKS.md).

So the routing claim the plugin was built on does not hold today. Rename was the one place
symbol tools won in August, and in December the agent did not use them for it.

## What this repo is for now

The benchmark is the more useful part. It runs the same questions with your MCP setup,
with the tool's own defaults, and with no MCP, and compares tokens, correctness, calls and
cost. `bench/` does it on Harbor, one Docker container per run.

The middle setup is the point. Beating "no tools" is easy. Beating the tool's own defaults
is the claim worth making.

## Open

1. [Check the Claude Code install from the public marketplace](https://github.com/vkuprin/local-code-navigator/issues/5).
2. [Add a Codex setup to the benchmark](https://github.com/vkuprin/local-code-navigator/issues/7).
3. [Measure process memory and cache state](https://github.com/vkuprin/local-code-navigator/issues/6).
4. [Report the non-atomic index write to Semble](https://github.com/vkuprin/local-code-navigator/issues/2).
5. Rerun the benchmark on longer tasks. The current questions take 1 or 2 tool calls in
   every setup, so they may be too easy to show where the tools help.

Done: [a public test codebase and harness](https://github.com/vkuprin/local-code-navigator/issues/1),
[CI for both plugin formats and MCP startup](https://github.com/vkuprin/local-code-navigator/issues/4),
and [a tested compatibility table](https://github.com/vkuprin/local-code-navigator/issues/3).

## Not goals

- Replacing normal file reading or exact-string search with MCP calls.
- Claiming that semantic or symbol tools are cheaper or more accurate for every task.
- Building a general framework for coding agents.
- Hiding downloads, memory use, caches or version limits.
