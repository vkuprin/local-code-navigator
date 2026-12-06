# Benchmarks

This is my own plugin, measured by me.

## Navigation: does the agent find the right code?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/nav-dark.svg">
  <img alt="Correct answers per setup: 54 of 54 in all 5 setups. No run used Serena or Semble." src="docs/nav-light.svg">
</picture>

| | |
|---|---|
| Date | 2026-12-06 |
| Codebase | [Saleor](https://github.com/saleor/saleor), the `saleor/` package at commit `f2f4d44476e0237916c37ff3cffcda2e8b87af8e`, 4,378 Python files. Public, so anyone can rerun this |
| Runner | Harbor 0.28.0, one Docker container per run, 4 at a time |
| Agent | Claude Code 2.1.337, `claude-sonnet-5-5` |
| Servers | Serena 2.1.0 with `--agent-interface tools` and the plugin's context, Semble 0.9.0. Both indexes built into the image, so they start warm |
| Runs | 18 questions, 5 setups, 3 runs each: 270 runs, 0 errors |
| Cost | 6.95 USD, as Claude Code estimates it at list prices. It ran on a subscription |

### The setups

| setup | MCP servers |
|---|---|
| my plugin | Serena + Semble, with the plugin's routing rule added to the system prompt |
| both | Serena + Semble, no rule |
| Serena only | Serena |
| Semble only | Semble |
| none | Claude Code's own tools |

Every setup has the same built-in tools: Claude Code's defaults, without subagents and web
tools.

### The questions

18 questions in [`evals/cases-saleor.yaml`](evals/cases-saleor.yaml), each with the way its
answer was found:

- 6 discovery: code described in words that are not in it. A script checks that no content
  word of the question is in the target's name or docstring.
- 4 references: every real call site outside tests, with functions of the same name around.
- 4 chains: the last function on a path of 3 or more calls across 3 or more files.
- 4 impact: every function that must change if a given function gets a new parameter,
  including callers that import it under another name.

Before the runs, every expected answer and every decoy was checked against the code
(`bench/check_nav_cases.py`). Then each question was asked once with no tools at all
(`bench/closed_book.py`). The model answered 3 of the first 21 correctly from memory, so
those 3 were dropped and replaced before any run.

Each answer ends with an `ANSWER:` line. A run is correct when that line has every expected
item and none of the decoys (`bench/score_nav.py`). No LLM judge.

### The result

| setup | correct | discovery | references | chains | impact | used Serena or Semble | tool calls | median time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| my plugin | 54 of 54 | 18 of 18 | 12 of 12 | 12 of 12 | 12 of 12 | 0 of 54 | 2.5 | 7.3 s |
| both | 54 of 54 | 18 of 18 | 12 of 12 | 12 of 12 | 12 of 12 | 0 of 54 | 2.4 | 7.1 s |
| Serena only | 54 of 54 | 18 of 18 | 12 of 12 | 12 of 12 | 12 of 12 | 0 of 54 | 2.6 | 7.4 s |
| Semble only | 54 of 54 | 18 of 18 | 12 of 12 | 12 of 12 | 12 of 12 | 0 of 54 | 2.5 | 7.5 s |
| none | 54 of 54 | 18 of 18 | 12 of 12 | 12 of 12 | 12 of 12 | | 2.5 | 7.2 s |

### What the agent did

- It never used the tools. In 216 runs that had Serena, Semble or both, it called neither.
  It did not even load their schemas: the tool that loads an MCP tool's schema was called 0
  times in 270 runs.
- The routing rule did not change that. It tells the agent to use Semble when it does not
  know the name, and the agent still used grep.
- It found everything with 2 or 3 shell commands. For an impact question it ran
  one grep without word boundaries, which also caught the caller that imports the function
  under another name, then used awk to find the function around each hit. For a discovery
  question it guessed the right corner of the code from the description (for example
  `lru|max.*1000` in `graphql/`) and read one file.
- Every run had both servers connected at the start, except 3 where one was still
  connecting. The tools were there, with their names in front of the agent.

### What this does not show

- Whether the tools would help if the agent used them. It never did, so this measures the
  tools as an agent uses them today, not the tools themselves.
- Harder tasks. To have one checkable answer, a question has to describe its target
  precisely, and that detail also helps grep. Long tasks, like a refactor across many
  files, might change this. Not measured.
- Other agents and models. One agent, one model, 3 runs per question.

### Reproducing the navigation run

```bash
git clone https://github.com/saleor/saleor.git
bench/build_nav_image.sh saleor f2f4d44476e0237916c37ff3cffcda2e8b87af8e   # two images, warm indexes
uv run --script bench/make_tasks.py --set nav
for s in both-rule both serena semble none; do
  HARBOR_TELEMETRY=0 harbor run -c bench/jobs-nav/$s.yaml --env-file <file with CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY>
done
uv run --script bench/score_nav.py        # writes evals/results/2026-12-nav/
python3 bench/chart_nav.py                # redraws docs/nav-*.svg
```

The 5 discovery replacements ran right after the first 13 questions, as `-extra` jobs with
the same configuration. Scored results, including the closed-book answers:
[`evals/results/2026-12-nav/`](evals/results/2026-12-nav/).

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
[commit b20061f](https://github.com/vkuprin/local-code-navigator/blob/b20061f/BENCHMARKS.md).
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
