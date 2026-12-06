# Benchmarks

This is my own plugin, measured by me. I ran it twice: in August 2026, and again in
December with current versions. December is the one to trust.

## December 2026

| | |
|---|---|
| Date | 2026-12-06 |
| Runner | [Harbor](https://github.com/harbor-framework/harbor) 0.28.0, one Docker container per run |
| Agent | Claude Code 2.1.337, model `claude-sonnet-5-5` |
| Servers | Serena 2.1.0 with `--agent-interface tools`, Semble 0.9.0 |
| Codebase | a real Python codebase of my own, 331 files, pinned at commit `668744234`. It is private: the harness, the questions and the scored results are public, the code is not |
| Runs | 9 questions, 3 runs each per setup, 72 runs, 0 errors |
| Cost | 1.28 USD, as Claude Code estimates it at list prices. It ran on a subscription |

### The result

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

### Why the gap closed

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

### What the agent actually did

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

### Semantic search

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

### What was left out, and why

- `semble-price-collapse`: left out before the run, as in August. It has 3 correct answers.
- `semble-circuit-breaker`: left out after the run, see above. Its 6 runs stay in
  `runs.jsonl`, marked `"excluded": true`.
- One run with Serena defaults started before Serena finished connecting. I kept it:
  Claude Code does not wait for MCP servers in normal use either.
- No LLM judge. I labeled the 9 answers of the reference question by hand, in `labels.csv`.
  All 9 name line 926, and name the look-alikes only to rule them out.

Scored results: [`evals/results/2026-12-v2/`](evals/results/2026-12-v2/). The transcripts
are not published, because they quote the private code.

### Reproducing v2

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

## August 2026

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

### What was wrong with the August method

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
