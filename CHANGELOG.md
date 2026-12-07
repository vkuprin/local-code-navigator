# Changelog

## Unreleased

- Restyle the charts and add a README banner in the look of my slide decks: Space Grotesk
  headings and Inter text (OFL, subset and embedded, `docs/fonts/`), a grainy canvas with a
  gold glow, frosted cards, status dots (all, at least half, less than half), and a footer
  with vkuprin.com and the repository. Charts now lead with the finding as the title. The
  official Serena and Semble logos are used as icons (resized copies with their sources and
  licenses in `docs/logos/NOTICE.md`); grep, which has no logo, gets a tile with a
  magnifying glass. Shared look in `bench/style.py`, rows in `bench/chart_table.py`, banner
  from `bench/hero.py`. Series colours (or, azure, gules) pass the colour-blind check on both
  canvases.
- Rename the repository to `grep-vs-serena-vs-semble`: it is mostly the benchmark now. The
  plugin keeps its name and install ID, `local-code-navigator@vkuprin-tools`, and GitHub
  redirects the old URLs.
- Benchmark: the TypeScript set on `claude-haiku-5-5` (180 runs). Grep still found 44 of 45;
  Serena with the fix 43, Semble 22, the plugin with free choice 44. Haiku used the tools in
  17 of 45 free-choice runs, sonnet in 1. Results in `evals/results/2026-12-ts-haiku/`.

## 2.1.0 - 2026-12-07

- Add a PostToolUse hook, `hooks/serena_line_reminder.py`, that tells the agent after every
  Serena call that Serena's lines are 0-based. In the benchmark, exact line answers with Serena
  went from 2 of 24 to 24 of 24 on a held-out set (15 of 24 with the guidance alone).
- Benchmark: Wilson 95% intervals in every summary and chart; the rule and reminder setups; a
  held-out set (`evals/cases-outline-holdout.yaml`); full transcripts as a release asset.

- Add the TypeScript benchmark: 15 questions about Outline built to trip up grep, ground truth
  from the TypeScript compiler (`bench/tsrefs/`), 7 setups, 315 runs. Found of 45: grep 44,
  Serena 45 (every line one too low), Serena with its own search 44, Semble 27. Results in
  `evals/results/2026-12-ts/`, chart in the README.
- Rerun the Python free-choice setups with every MCP schema loaded up front
  (`ENABLE_TOOL_SEARCH=false`): tools called in 7 of 216 runs instead of 0.

## 2.0.0 - 2026-12-06

Major version: Serena moves to 2.x with a different default interface, and the project is now
a benchmark first. Update with `claude plugin marketplace update vkuprin-tools` and
`claude plugin update local-code-navigator@vkuprin-tools --scope user`.

Benchmark:

- Add the navigation benchmark: 18 hard questions about Saleor (public, 4,378 Python files),
  9 setups, 486 runs. With Bash, Grep and Glob removed, the right code was found in 54 of 54
  runs with Serena (symbol tools only), 44 with Semble, 51 with both, 54 with the plugin and its
  hook, and 54 with grep alone. Serena's caller answers had every line number one too low (0 of
  12 exact). With the tools next to grep, the agent called them 0 times in 216 runs. Questions are checked against the code
  and filtered for answers the model knows from memory before any run
  (`bench/check_nav_cases.py`, `bench/closed_book.py`), and scored by script
  (`bench/score_nav.py`). Results in `evals/results/2026-12-nav/`, chart in the README.
- Add `bench/`: the benchmark on Harbor 0.28.0, one Docker container per run. Claude Code,
  the model, Serena, Semble and the codebase commit are all pinned, every run keeps its
  full transcript, and a script does the scoring. The image build checks every expected
  answer first.
- Rerun the benchmark in December. The plugin used 1.18x the input tokens of no MCP, not
  5.1x, and every setup got 18 of 18. Results in `evals/results/2026-12-v2/`, details and 4
  corrections to the August run in `BENCHMARKS.md`.
- Add charts drawn from the result files: `bench/chart_nav.py` (README) and `bench/chart.py` (token runs, in BENCHMARKS.md).
- Rewrite the docs: shorter, in plain words.
- Earlier: run the questions on a real 330-file codebase with `sonnet` (August result:
  5.1x the input tokens, 1 of 3 right on the reference question), measure my guidance
  against Serena's own, and record tokens, time and cost for every run.
- Earlier: add `evals/`, a 9-file test codebase anyone can use, with questions and a runner
  that scores route, evidence, claims and call budget (issues #1, #7).

Plugin:

- Fix the hook's block mode: it printed its message to stdout, and Claude Code shows the
  model only stderr when a hook blocks, so the agent never saw where to go.
- Upgrade Serena to 2.1.0 and start it with `--agent-interface tools`. Serena 2.x defaults
  to one `serena_repl` tool, which would quietly change what the plugin ships. The Claude
  context still has 21 tools.
- Upgrade Semble to 0.9.0. It dropped the `ref` parameter from the private method the
  launcher overrides, so the override and its test follow. Index writes are still not
  atomic, so the lock stays.
- Quote the plugin path in the hook command, so a path with a space still works.
- Add a `PreToolUse` hook that reminds the agent of the routing rule once per session and
  never blocks by default. `LCN_ROUTING_HOOK=block` enforces it.
- Add `contexts/codex-balanced.yml`, so Codex and Claude Code leave out the same 6 tools.
- Lock Semble index writes across processes, and keep going if the lock times out instead
  of failing after 15 minutes (issue #2).

Tests and docs:

- Add tests that need no credentials: config parsing, the private Semble API, a real MCP
  start with a search, the hook, and a race of several index builders.
- Add CI for both plugin manifests, both Serena contexts and the Semble launcher, plus a
  weekly run for upstream changes.
- Add `COMPATIBILITY.md`, which says what is tested in CI, checked by hand, or only
  expected to work (issue #3).
- Drop routing claims that came from a private benchmark nobody could rerun.
- Ignore `.serena/`, which Serena writes into every project it opens.

## 1.1.0 - 2026-08-24

- Rename the plugin to `Local Code Navigator` / `local-code-navigator`.
- Add a Codex marketplace and plugin manifest next to Claude Code.
- Move project-specific benchmark examples out of the skill and the README.
- Move the measurement history to `BENCHMARKS.md`.
- Align Serena's Claude Code context with the measured routing rule.
- Upgrade Semble to 0.5.5 and lock index writes.
- Document reloads, removing duplicate servers, and the pinned shared Serena command.

## 1.0.1 - 2026-08-24

- Use the neutral `Local Code Navigator` display name.

## 1.0.0 - 2026-08-24

- Package Serena 1.7.0 and Semble 0.5.2 as Claude Code MCP servers.
- Add the `navigate-code` skill with the routing rule.
- Store Semble models and indexes in Claude Code's plugin data folder.
