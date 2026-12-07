# Benchmarks

This is my own plugin, measured by me. Two codebases: a TypeScript set built to trip up grep,
and a Python set where grep turned out to be enough.

## TypeScript on a weaker model

The sets above sit at the grep ceiling with `claude-sonnet-5-5`. Same 15 TypeScript questions,
same images and scoring, with `claude-haiku-5-5` (what Claude Code 2.1.337 resolves `haiku`
to). 180 runs, 0 errors, 1.38 USD estimated. Results: `evals/results/2026-12-ts-haiku/`; transcripts:
[navigation-traces-haiku-2026-12.tar.gz](https://github.com/vkuprin/grep-vs-serena-vs-semble/releases/download/v2.1.0/navigation-traces-haiku-2026-12.tar.gz).

| setup | found | exact | MCP calls per run | tool calls | median | input tokens |
|---|---:|---:|---:|---:|---:|---:|
| grep only | 44 of 45 (88–100%) | 44 | 0 | 2.9 | 10 s | 69,842 |
| Serena, no grep, with the line fix | 43 of 45 (85–99%) | 42 | | 8.9 | 22 s | 146,189 |
| Semble, no grep | 22 of 45 (35–63%) | 22 | | 17.9 | 26 s | 297,502 |
| my plugin, free choice | 44 of 45 (88–100%) | 44 | | 3.3 | 10 s | 81,391 |

- A weaker model did not move grep off the ceiling, so this still cannot show where the tools
  help. Serena was within the interval of grep; Semble was well below.
- With free choice, haiku called a tool in 17 of 45 runs (sonnet: 1 of 45). When it used
  Serena on a question with line numbers, all 13 answers had exact lines: haiku followed the
  guidance's "add 1", which sonnet mostly did not.
- Serena forced with the fix: 42 of 43 found answers had exact lines on haiku too.

## Fixing Serena's line numbers with the benchmark

Every benchmark here found the same failure: Serena reports 0-based lines, and the agent
copies them, so an answer naming the right call site is one line off. The plugin's guidance
already says so in one line (`skills/navigate-code/SKILL.md`). Three steps, all with Bash,
Grep and Glob removed so the agent has to use Serena:

| exact line, questions with line numbers | Serena, no guidance | A: + plugin guidance | B: + reminder after each Serena call |
|---|---:|---:|---:|
| Python (Saleor), 4 questions x 3 | 0 of 12 | 9 of 12 | 12 of 12 |
| TypeScript (Outline), 8 questions x 3 | 1 of 24 | 5 of 24 | 23 of 24 |
| TypeScript held-out set, 8 new questions x 3, run once | 2 of 24 (2–26%) | 15 of 24 (43–79%) | 24 of 24 (86–100%) |

- A adds the plugin's guidance to the system prompt. It helped on Python and barely on
  TypeScript: in the traces the agent copied Serena's numbers without adjusting them.
- B adds a PostToolUse hook that returns one sentence after every Serena call: "Serena counts
  line numbers from 0. Add 1 to every line number in this result before you use or report it."
  It was tuned on the first two rows only.
- The held-out set was written before B, checked with the same filters (corpus check,
  closed-book: 0 of 8 answered from memory), not looked at while tuning, and run once with the
  final B. Grep alone got 24 of 24 on it too. Every setup found the right sites in 24 of 24.
- Plugin 2.1.0 ships B as `hooks/serena_line_reminder.py`.

Numbers in brackets are 95% Wilson intervals. Results: `evals/results/2026-12-nav/`,
`2026-12-ts/` (setups `serena-forced`, `serena-forced-rule`, `serena-forced-remind`) and
`2026-12-ts-holdout/`.

## How the question changed

This measurement was refined in public view, and every step is in the history:

1. Token cost of the plugin on 8 easy questions (August, rerun in December).
2. Navigation on Saleor with free choice: the agent never called the tools.
3. Forced use: built-in search removed, so the agent has to use them.
4. Rubric v2: "found the right code" scored apart from "exact line", after a review showed the
   Serena failures were line numbers, not search.
5. A TypeScript set built to trip up grep, with answers from the compiler.
6. Eager schemas: is deferred tool loading the reason? No.
7. The fix above, with a held-out set.

The questions were written with the help of AI agents, checked against the code by the
TypeScript compiler, `bench/check_*_cases.py` and the closed-book filter, and reviewed by me:
all 33 expected answers and 15 transcripts, with no disagreement. Full transcripts of
every run on Saleor and Outline:
[navigation-traces-2026-12.tar.gz](https://github.com/vkuprin/grep-vs-serena-vs-semble/releases/download/v2.1.0/navigation-traces-2026-12.tar.gz).

## TypeScript: a set built to trip up grep

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/ts-dark.svg">
  <img alt="TypeScript set, right code found of 45: grep only 44, Serena 45, Serena full 44, Semble 27, Serena + Semble 45, my plugin with free choice 43." src="docs/ts-light.svg">
</picture>

The Python set below hit a ceiling: grep was right on every question. This set was built so a
careful grep is likely to get the answer wrong, on a codebase where a language server has full
type information.

| | |
|---|---|
| Date | 2026-12-06 and 07 |
| Codebase | [Outline](https://github.com/outline/outline) at commit `410f9d2ce2b192a2d84970ffff596357eb70f064`: `app/`, `server/`, `shared/`, `plugins/`, 2,494 TypeScript files, path aliases `@server/*`, `@shared/*`, `~/*`. Public |
| Ground truth | the TypeScript compiler 5.9.3 (`findReferences`, `getImplementationAtPosition`, through [`bench/tsrefs/`](bench/tsrefs/)), checked by reading and grep |
| Questions | 15 in [`evals/cases-outline.yaml`](evals/cases-outline.yaml): 5 callers of one method among many same-named methods, 3 uses through renamed imports and re-exports, 3 all direct and indirect subclasses, 2 overriding methods, 2 discovery. The closed-book filter dropped 1 of 16 |
| Runs | 7 setups x 15 questions x 3 runs = 315, 0 errors in the counted runs. 17.03 USD estimated |

| setup | found | exact | discovery | callers | aliases | subclasses | overrides | MCP calls per run | median | input tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| grep only | 44 of 45 | 43 | 6 of 6 | 14 of 15 | 9 of 9 | 9 of 9 | 6 of 6 | 0 | 8 s | 53,940 |
| Serena, symbol tools, no grep | 45 of 45 | 22 | 6 of 6 | 15 of 15 | 9 of 9 | 9 of 9 | 6 of 6 | 2.4 | 14 s | 81,666 |
| Serena with its own search, no grep | 44 of 45 | 27 | 6 of 6 | 15 of 15 | 8 of 9 | 9 of 9 | 6 of 6 | 2.4 | 12 s | 74,774 |
| Semble, no grep | 27 of 45 | 27 | 6 of 6 | 5 of 15 | 4 of 9 | 9 of 9 | 3 of 6 | 5.5 | 26 s | 255,626 |
| Serena + Semble, no grep | 45 of 45 | 21 | 6 of 6 | 15 of 15 | 9 of 9 | 9 of 9 | 6 of 6 | 2.3 | 14 s | 74,329 |
| my plugin, free choice | 43 of 45 | 41 | 6 of 6 | 15 of 15 | 8 of 9 | 9 of 9 | 5 of 6 | 0.0 | 8 s | 55,733 |
| my plugin, free choice, schemas up front | 45 of 45 | 45 | 6 of 6 | 15 of 15 | 9 of 9 | 9 of 9 | 6 of 6 | 0.1 | 8 s | 132,896 |

"Serena with its own search" runs Serena with a benchmark context
([`bench/contexts/serena-full.yml`](bench/contexts/serena-full.yml)) that keeps its text
search, file search and listing, and removes only its shell and file creation.

### Why

Every failed run was classified by script against its expected answer.

- **Serena: the right sites, every line one too low.** All 23 runs of Serena with symbol tools
  and all 24 of Serena + Semble that missed the exact line named the right sites one line
  early. Serena with its own search: 17 the same way, and 1 run that missed a site.
- **Semble missed things.** 18 failures: real call sites, uses through renamed imports, and
  overriding methods, all left out of the answer.
- **Grep missed once.** One run left out one call of `ProsemirrorHelper.toPlainText`, which a
  same-named app class makes easy to confuse. Another run got a line number wrong by 1.
- **The agent rarely chooses the tools.** Free choice: 1 of 45 runs called one (Serena, and
  that answer came back one line early). With every schema loaded up front: 4 of 45 runs,
  all answers right, at 2.4x the input tokens.

### What this does not show

- Where tools beat grep by much. Even on questions built against it, grep found the right
  code in 44 of 45 runs. Serena with symbol tools found it in 45 of 45: one run apart.
- 3 runs per question, one model, one agent. The free-choice runs with schemas up front were
  rerun after a rate limit on my subscription stopped 36 of the first 45 (kept aside, not
  counted).
- The ground truth comes from the compiler without `node_modules`, so library types are
  unresolved. Questions where that dropped real uses were left out when the cases were written.

### Reproducing the TypeScript run

```bash
git clone https://github.com/outline/outline.git
docker build -t lcn-tsrefs:5.9.3 bench/tsrefs                 # ground-truth helper
bench/build_ts_image.sh outline 410f9d2ce2b192a2d84970ffff596357eb70f064
uv run --script bench/make_tasks.py --set ts
for s in none serena-forced serena-full-forced semble-forced both-forced both-rule both-rule-eager; do
  HARBOR_TELEMETRY=0 harbor run -c bench/jobs-ts/$s.yaml --env-file <credential file>
done
uv run --script bench/score_nav.py --prefix lcn-ts- --cases evals/cases-outline.yaml --out evals/results/2026-12-ts
python3 bench/chart_ts.py
```

## Python: Saleor

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/nav-dark.svg">
  <img alt="Correct answers of 54: grep only 54, Serena only 42, Semble only 44, Serena + Semble 40, my plugin with its hook 51." src="docs/nav-light.svg">
</picture>

| | |
|---|---|
| Date | 2026-12-06 |
| Codebase | [Saleor](https://github.com/saleor/saleor), the `saleor/` package at commit `f2f4d44476e0237916c37ff3cffcda2e8b87af8e`, 4,378 Python files. Public, so anyone can rerun this |
| Runner | Harbor 0.28.0, one Docker container per run, 4 at a time |
| Agent | Claude Code 2.1.337, `claude-sonnet-5-5` |
| Servers | Serena 2.1.0 with `--agent-interface tools` and the plugin's context, Semble 0.9.0. Both indexes built into the image, so they start warm |
| Runs | 18 questions, 9 setups, 3 runs each: 486 runs, 0 errors |
| Cost | 18.32 USD, as Claude Code estimates it at list prices. It ran on a subscription |

### The main result: the agent has to use the tools

In 3 setups the agent has no Bash, Grep or Glob, only Read and the MCP tools, so it has to
find code through Serena, Semble or both. A fourth runs the plugin as shipped with its hook
in block mode, which refuses grep, rg, find and fd and points the agent to Serena and Semble.

Grep alone was right on all 18 questions, and every setup got every discovery and chain
question right. So this set can show where the tools hurt, not where they help.

Two checks, both binary (rubric v2, see below): **right code found**, where a call site
also counts when its line number is off by 1, and **exact line**, where every line number on
a caller question must be exact.

| setup | right code found | discovery | callers | callers, exact line | chains | impact | MCP calls per run | tool calls | median time | input tokens per run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| grep only | 54 of 54 | 18 of 18 | 12 of 12 | 12 of 12 | 12 of 12 | 12 of 12 | 0 | 2.5 | 7 s | 56,635 |
| Serena, symbol tools only | 54 of 54 | 18 of 18 | 12 of 12 | 0 of 12 | 12 of 12 | 12 of 12 | 2.4 | 3.5 | 12 s | 93,494 |
| Semble | 44 of 54 | 18 of 18 | 8 of 12 | 8 of 12 | 12 of 12 | 6 of 12 | 2.9 | 6.8 | 12 s | 148,330 |
| Serena + Semble | 51 of 54 | 18 of 18 | 12 of 12 | 1 of 12 | 12 of 12 | 9 of 12 | 1.8 | 2.8 | 12 s | 83,696 |
| my plugin + hook | 54 of 54 | 18 of 18 | 12 of 12 | 9 of 12 | 12 of 12 | 12 of 12 | 1.1 | 3.4 | 11 s | 96,149 |

With every line exact, the totals are 54, 42, 44, 40 and 51.

"Serena, symbol tools only" means Serena with the plugin's context, which leaves out
Serena's own text search and file listing because Claude Code normally has them. With
grep removed, that leaves Serena its symbol tools. Stock Serena with its text search was
not measured in this setup.

### Why

Every failed run was checked by script against its expected answer.

- **Serena counts lines from 0.** All 12 Serena caller answers, 11 of the 12 caller answers
  in Serena + Semble, and the 3 plugin + hook answers that missed the exact line named the
  right call sites, each one line early. `find_referencing_symbols` reports 0-based lines,
  and the agent copied them. Serena found the real callers every time.
- **Semble finds similar code, not every caller.** On "what must change" questions it missed
  the callers in `random_data.py` that import the function as `base_generate_fake_address`,
  and the one direct call of `trigger_webhooks_async` among 75 calls of a same-named wrapper
  method. On 4 caller runs it missed call sites entirely. All 3 misses of Serena + Semble
  were the same aliased-import question, in runs that called both tools.
- **The hook is easy to get past.** It blocked a command in all 54 runs and tells the agent
  about `MCP_FALLBACK=1`. The agent used that escape in 25 of 54 runs.
- **The tools cost more.** Semble used 2.6x the input tokens of grep only and 2.7x the tool
  calls. Every forced setup took longer.

### When the agent may choose

4 more setups had the tools next to Claude Code's own: the plugin with its rule, both
servers, Serena only, Semble only, 54 runs each. All 216 runs were correct, and the agent
called Serena or Semble 0 times. It never even loaded their schemas, also when the plugin's
rule told it to use Semble. A typical run was 2 or 3 grep commands and about 7 seconds.

Is that because Claude Code loads MCP tool schemas only on demand? The same 4 setups were run
again with `ENABLE_TOOL_SEARCH=false`, so every schema is in the prompt from the start. 216
runs, all correct. The agent called a tool in 7 of them, all Semble, Serena never, and runs
cost about 2.2x the input tokens (129,000 against 59,000 on average). So deferred loading is
not why it picks grep.

### The questions

18 questions in [`evals/cases-saleor.yaml`](evals/cases-saleor.yaml), each with the way its
answer was found:

- 6 discovery: code described in words that are not in it. A script checks that no content
  word of the question is in the target's name or docstring.
- 4 callers: every real call site outside tests, with functions of the same name around.
- 4 chains: the last function on a path of 3 or more calls across 3 or more files.
- 4 impact: every function that must change if a given function gets a new parameter,
  including callers that import it under another name.

Before any run, every expected answer and decoy was checked against the code
(`bench/check_nav_cases.py`), and each question was asked once with no tools
(`bench/closed_book.py`). The model answered 3 of the first 21 correctly from memory, so
those 3 were dropped and replaced. Each answer ends with an `ANSWER:` line, and a run is
correct when that line has every expected item and none of the decoys
(`bench/score_nav.py`). No LLM judge.

### What this does not show

- Where the tools help. Grep was right on all 18 questions; a set where grep fails is needed
  for that.
- Rubric v2 ("right code found", line off by 1 allowed) was added after seeing the failures,
  to separate finding a site from reporting its line. The v1 totals with exact lines are in
  the table note and in `summary.json` (`correct`).
- One agent, one model, 3 runs per question. Longer tasks, like a refactor across many files,
  might change the picture. Not measured.
- The forced setups keep Read. Without it the agent could not open a file at all.
- The plugin's context leaves out Serena's own text search and file listing, because the
  client normally has them. In the forced setups that leaves Serena with its symbol tools only.

### Reproducing the navigation run

```bash
git clone https://github.com/saleor/saleor.git
bench/build_nav_image.sh saleor f2f4d44476e0237916c37ff3cffcda2e8b87af8e   # two images, warm indexes
uv run --script bench/make_tasks.py --set nav
for s in none serena-forced semble-forced both-forced both-hook both-rule both serena semble; do
  HARBOR_TELEMETRY=0 harbor run -c bench/jobs-nav/$s.yaml --env-file <file with CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY>
done
uv run --script bench/score_nav.py        # writes evals/results/2026-12-nav/
python3 bench/chart_nav.py                # redraws docs/nav-*.svg
```

The 5 discovery replacements ran right after the first 13 questions in the free-choice
setups, as `-extra` jobs with the same configuration. Scored results, including the
closed-book answers: [`evals/results/2026-12-nav/`](evals/results/2026-12-nav/).

## Earlier: token cost on easy questions

Before the navigation run I measured something narrower: how many input tokens the plugin
adds, on 8 easy questions about a 331-file codebase of my own. Every setup found everything,
so these runs say nothing about navigation quality. They are kept for the record.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/eval-dark.svg">
  <img alt="Input tokens per run. August: my plugin 59,967, Serena defaults 45,120, no MCP 11,827. December: my plugin 51,046, Serena defaults 45,269, no MCP 43,413." src="docs/eval-light.svg">
</picture>

### December 2026

| | |
|---|---|
| Date | 2026-12-06 |
| Runner | [Harbor](https://github.com/harbor-framework/harbor) 0.28.0, one Docker container per run |
| Agent | Claude Code 2.1.337, model `claude-sonnet-5-5` |
| Servers | Serena 2.1.0 with `--agent-interface tools`, Semble 0.9.0 |
| Codebase | a real Python codebase of my own, 331 files, pinned at commit `668744234`. It is private: the harness, the questions and the scored results are public, the code is not |
| Runs | 9 questions, 3 runs each per setup, 72 runs, 0 errors |
| Cost | 1.28 USD, as Claude Code estimates it at list prices. It ran on a subscription |

#### The result

6 questions about the codebase, 3 runs each:

| setup | correct | input tokens per run | vs no MCP | first request | tool calls | cost per run |
|---|---:|---:|---:|---:|---:|---:|
| my plugin | 18 of 18 | 51,046 | 1.18x | 16,241 | 1.9 | $0.0143 |
| Serena defaults | 18 of 18 | 45,269 | 1.04x | 15,446 | 1.8 | $0.0134 |
| no MCP | 18 of 18 | 43,413 | | 14,877 | 1.8 | $0.0117 |

Input tokens are input plus cache reads plus cache writes, added up over every model
request in a run. It is the same formula as in August. "vs no MCP" compares the totals of
the 18 runs. Per question, my plugin cost between 1.09x and 1.50x of no MCP.

So the plugin was more expensive on every question, and more correct on none. In August
it cost 5.1x.

#### Why the gap closed

One question shows it best: "which file contains this exact string?". Every setup answers
it with one shell command and never calls an MCP tool. So the whole difference is overhead.

| that question, input tokens | August | December |
|---|---:|---:|
| my plugin | 28,475 | 32,536 |
| no MCP | 4,098 | 29,810 |
| ratio | 6.9x | 1.09x |

The plugin did not change. 2 things around it did.

- **Claude Code now loads MCP tool schemas only when they are needed.** In December the
  agent loads a tool's schema right before its first MCP call. The plugin's fixed cost is
  1,364 tokens on the first request (16,241 against 14,877). For Serena defaults it is 569.
  In August no run ever did this, and the plugin paid about 24,000 extra tokens on a
  question where it used no MCP tool.
- **The baseline got heavier.** In August I ran `claude -p --bare`, which starts from a tiny
  system prompt. Normal Claude Code starts at 14,877 tokens on the first request. So the
  average run without MCP went from 11,827 to 43,413 input tokens.

I cannot tell these 2 apart. `--bare` may itself have turned off the loading on demand.
What I can say: with Claude Code 2.1.337, run the normal way, the plugin adds about 1,400
tokens per request.

#### What the agent actually did

This part comes from reading the transcripts.

- It rarely used the plugin. MCP tools were called in 4 of 18 runs with my plugin and in 1
  of 18 with Serena defaults. Serena was called in 2 of 72 runs.
- Serena's default guidance says it is CRITICAL to load Serena's tools first. That text is
  in the system prompt. The agent followed it in 0 of 18 runs.
- For the rename question, all 9 runs used one `sed -i` with word boundaries. That avoids
  the trap in the question, a different function with the same prefix. Serena's rename
  tool was never called.
- One question asks about a 10-line function in a 1,276-line file. All 9 runs found it with
  grep and read 40 lines around it. Nobody read the whole file, so symbol tools had nothing
  to save.
- Serena 2.1.0 still counts lines from 0, so the call on line 926 comes back as 925. In
  August that gave 2 wrong answers. In December both runs that used Serena added 1
  correctly.

#### Semantic search

2 valid questions, 3 runs each: my plugin 6 of 6, no MCP 6 of 6, and my plugin used 1.09x
the input tokens. It called Semble in 3 of 6 runs.

The question that carried the August result asks where read-only requests are kept out of
a daily allowance. In August grep found the answer 1 time in 3. In December, 3 times in 3.

I took one question out after the run, `semble-circuit-breaker`. A second function,
`claim_watch_quality_intervention`, also fits it, and my scoring accepted only one answer.
Its transcripts still show something. Both runs that failed it started with a Semble
search, and both searches already contained the words "circuit breaker". Semble ranked a
different file first, and both runs answered from there. All 4 runs that passed grepped for
"circuit" instead.

#### What was left out, and why

- `semble-price-collapse`: left out before the run, as in August. It has 3 correct answers.
- `semble-circuit-breaker`: left out after the run, see above. Its 6 runs stay in
  `runs.jsonl`, marked `"excluded": true`.
- One run with Serena defaults started before Serena finished connecting. I kept it:
  Claude Code does not wait for MCP servers in normal use either.
- No LLM judge. I labeled the 9 answers of the reference question by hand, in `labels.csv`.
  All 9 name line 926, and name the look-alikes only to rule them out.

Scored results: [`evals/results/2026-12-v2/`](evals/results/2026-12-v2/). The transcripts
are not published, because they quote the private code.

#### Reproducing v2

You need access to the codebase, or questions rewritten for your own. Everything else is
in this repo.

```bash
bench/build_image.sh <site-spy checkout> 668744234   # checks every expected answer first
uv run --script bench/make_tasks.py                  # Harbor tasks and one job per setup
for arm in plugin stock baseline; do
  HARBOR_TELEMETRY=0 harbor run -c bench/jobs/$arm.yaml --env-file <file with CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY>
done
uv run --script bench/score.py                       # writes evals/results/2026-12-v2/
python3 bench/chart.py                               # redraws docs/eval-*.svg
```

### August 2026

The full August text is kept as it was, at
[commit b20061f](https://github.com/vkuprin/grep-vs-serena-vs-semble/blob/b20061f/BENCHMARKS.md).
This is the short version.

On the same codebase, with `claude -p --bare`, model alias `sonnet`, 54 runs, $1.14:

| setup | correct | tool calls | input tokens, 18 runs | cost per run |
|---|---:|---:|---:|---:|
| my plugin | 16 of 18 | 3.4 | 1,079,404 | $0.0257 |
| Serena defaults | 18 of 18 | 3.0 | 812,169 | $0.0214 |
| no MCP | 18 of 18 | 3.2 | 212,886 | $0.0162 |

- My plugin cost 5.1x the input tokens of no MCP, and 3.1x to 8.4x per question.
- The 2 wrong answers had one cause. Serena counts lines from 0. The agent added 1 for the
  definition but not for the call, in the same answer, and reported 925 instead of 926.
- On a 9-file test codebase with `haiku`, the plugin did help: 1.9 tool calls against 5.2,
  same correctness. With `sonnet` on the same files it was 3.8 against 5.3. On the real
  codebase it was 3.4 against 3.2.
- My routing guidance against Serena's own, on the 9-file codebase with `haiku`: first tool right 93%
  against 60%, 2.4 tool calls against 3.5.
- Rename was the one place symbol tools won: 6.3 tool calls against 18.3 on the 9-file
  codebase. On the real codebase, 4.0 against 5.3.
- Semantic search: 9 of 9 with Semble against 7 of 9 without, in 3.6 against 7.0 tool calls.

#### What was wrong with the August method

I found 4 problems when I reran it in December.

- The setup without MCP did not use Read, Grep and Glob, as I wrote. `--allowed-tools`
  only skips the permission prompt, and `--bare` runs a simple mode. Grep and Glob were
  never called. Every setup searched with shell commands and Read.
- I called the token number "context". It was total input tokens, added up over every
  request. That is how much the model read, not how full its context was.
- The codebase was a working copy with uncommitted changes, closest to commit
  `668744234`. The model was the alias `sonnet`, and its full ID was not saved.
- I wrote that nothing in `_dynamic_daily_limit` uses the words of the semantic-search
  question. Its docstring does: "reading data", "daily", "quota", "mutating requests". So
  that question did not test semantic search the way I said.
