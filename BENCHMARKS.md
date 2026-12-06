# Navigation benchmarks

## December rerun (v2): the 5.1x did not survive either

Rerun on 2026-12-06 with current versions and a standard runner. Same plugin, same
questions, same codebase. This is my own plugin, measured by me.

| | |
|---|---|
| Runner | [Harbor](https://github.com/harbor-framework/harbor) 0.28.0, one Docker container per run |
| Agent | Claude Code 2.1.337, model `claude-sonnet-5-5` (full ID, not an alias) |
| Servers | Serena 2.1.0 with `--agent-interface tools`, Semble 0.9.0 |
| Corpus | the same production codebase, pinned at commit `668744234`, 331 Python files. Private: the harness, cases and scored results are public, the code is not |
| Runs | 9 cases, 3 runs per case per arm, 72 runs, 0 errors |
| Cost | 1.28 USD as estimated by Claude Code at list prices; it ran on a subscription |

### Headline

| arm | correct | input tokens per run | vs baseline | first request | tool calls | cost per run |
|---|---:|---:|---:|---:|---:|---:|
| plugin | 18 of 18 | 51,046 | 1.18x | 16,241 | 1.9 | $0.0143 |
| stock | 18 of 18 | 45,269 | 1.04x | 15,446 | 1.8 | $0.0134 |
| baseline | 18 of 18 | 43,413 | | 14,877 | 1.8 | $0.0117 |

"Input tokens" is input plus cache-read plus cache-creation tokens, summed over every model
request in a run: the same formula as August, now named for what it is. "vs baseline" is
the ratio of totals over the 18 runs. Per case, plugin against baseline ranged from 1.09x
to 1.50x; stock from 1.03x to 1.07x.

In August the same plugin cost 5.1x. The plugin did not get cheaper. Two other things changed.

### Why the gap closed

The cleanest comparison is the literal-string question. Every arm answers it with one shell
command and never touches an MCP tool, so the whole difference is fixed cost.

| literal-string case, mean input tokens | August (v1) | December (v2) |
|---|---:|---:|
| plugin | 28,475 | 32,536 |
| baseline | 4,098 | 29,810 |
| ratio | 6.9x | 1.09x |

1. **MCP tool schemas are now loaded on demand.** In December the agent calls ToolSearch to
   load a tool's schema just before its first MCP call. The plugin's fixed cost is 1,364
   tokens on the first request (16,241 against 14,877), stock's is 569. In August no run
   called ToolSearch, and the plugin paid about 24,000 extra tokens on a question where it
   used no MCP tool.
2. **The baseline got heavier.** August ran `claude -p --bare`, which uses a minimal system
   prompt. December runs Claude Code as installed: the first request alone is 14,877 tokens.
   Baseline runs went from 11,827 to 43,413 input tokens on average.

I cannot separate these two: August's `--bare` may itself have turned deferred loading off.
The claim is only that, with Claude Code 2.1.337 run normally, the plugin's fixed overhead is
about 1,400 tokens per request.

### What the agent actually did

- It rarely used the plugin. MCP tools were called in 4 of 18 plugin runs and 1 of 18 stock
  runs. Serena was called in 2 of 72 runs.
- Serena's stock context tells the agent it is CRITICAL to load Serena's tools right away.
  It is in the system prompt (the 569 tokens) and was ignored in 18 of 18 stock runs.
- Rename: 9 of 9 runs, in every arm, used one `sed -i` with word boundaries, which avoids the
  same-prefix trap. `rename_symbol` was never called.
- Large file: 9 of 9 runs found the function with grep and read 40 lines around it. None
  read the 1276-line file whole, so symbolic navigation had nothing left to save.
- Serena 2.1.0 still reports 0-based lines: the call on line 926 comes back as `925`. Both
  runs that used it corrected this; one answer says so explicitly. The August error did not recur.

### Semantic search no longer held up

Two valid cases, 3 runs each: plugin 6 of 6, baseline 6 of 6, plugin 1.09x the input tokens. The plugin called Semble in 3 of 6 runs. On
`semble-readonly-quota`, the case that carried the August result, the baseline found
`_dynamic_daily_limit` 3 of 3 with plain grep; in August it managed 1 of 3.

A third case, `semble-circuit-breaker`, was excluded after the run: a second function,
`claim_watch_quality_intervention`, also fits the question and the rubric accepted only one
answer. Its traces still show something. Both plugin runs that failed it started with a
Semble search whose query already said "circuit breaker". Semble ranked
`watch_reliability.py` first, and both answered from that neighbourhood; one stopped after
reading a single function. All 4 passing runs, in both arms, grepped for "circuit" instead. In August a confident wrong answer was what
semantic search prevented. Here it caused it, twice, on one case.

### Excluded and changed

- `semble-price-collapse`: excluded before the run, as in August.
- `semble-circuit-breaker`: excluded after the run, reason above. Its 6 runs stay in
  `runs.jsonl` with `"excluded": true`.
- One stock run (`real-reference-ambiguous__pJEoZrk`) started before Serena finished
  connecting: its status at session start was `pending`. Kept: Claude Code does not wait
  for MCP servers in normal use either, and stock called Serena in none of its other 17 runs.
- No LLM judge. The 9 reference-case answers were labeled by hand (`labels.csv`): all 9 name
  line 926 and name the decoys only to exclude them.

Raw scored results: [`evals/results/2026-12-v2/`](evals/results/2026-12-v2/). Tool outputs
are not published, because they quote the private corpus.

### Reproducing v2

You need the corpus, which is private, so this reproduces only with access to it or with
the cases rewritten for another codebase. The rest is in this repository.

```bash
bench/build_image.sh <site-spy checkout> 668744234   # asserts every case's ground truth first
uv run --script bench/make_tasks.py                  # tasks and one job per arm, from evals/*.yaml
for arm in plugin stock baseline; do
  HARBOR_TELEMETRY=0 harbor run -c bench/jobs/$arm.yaml --env-file <file with CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY>
done
uv run --script bench/score.py                       # writes evals/results/2026-12-v2/
```

---

# August run (v1)

Everything below was measured in August 2026 with `tests/routing_eval.py`. It is kept
unedited, with three corrections found when it was reviewed in December:

- The "built-in" baseline did not use Read, Grep and Glob. `--allowed-tools` only
  auto-approves tools, and `--bare` runs a simple mode: Grep and Glob were never called, and
  every arm searched with shell commands plus Read.
- "Context" was the sum of input, cache-read and cache-creation tokens over every request in
  a run, totalled over 18 runs. It is total input processed, not context window size.
- The corpus was a working tree with uncommitted changes, closest to commit `668744234`. The
  model was the alias `sonnet`; its full ID was not recorded.
- The semantic-search section says nothing in `_dynamic_daily_limit` contains the words of the
  `semble-readonly-quota` question. Its docstring does: "reading data", "daily", "quota",
  "mutating requests", in August as in December. So that case did not isolate semantic search
  the way the section claims.


## Semantic search: the one thing that held up

Serena was removed on measurement. Semble was tested separately, because the earlier
discovery case had been solved by the baseline guessing a text query from words that
happened to sit in the target file's docstring — that case measured "is it greppable",
not "is semantic search useful".

Four questions phrased from the domain rather than from the source, `sonnet`, 3 runs
per arm. One turned out to be badly written and is excluded (see below), leaving three:

| arm | found the right code | mean calls | cost |
|---|---:|---:|---:|
| with Semble | **100%** | **3.6** | $0.0367 |
| built-in search only | 78% | 7.0 | $0.0452 |

The decisive case was `semble-readonly-quota`: *"requests that only read data are not
charged against a customer's daily allowance, while requests that change something
are — where is that distinction made?"* The answer is `_dynamic_daily_limit` in
`flask_app.py`. Nothing in that function contains the words a person would use to ask
the question.

- With Semble: correct 3 of 3, in 2 tool calls.
- Without: correct 1 of 3, after 7 and 12 calls. Both failures confidently named
  `api/ChatLimit.py` — a plausible-looking file about rate limits that is not the
  answer.

That is the shape of the failure semantic search prevents: not slowness, but a
confident wrong answer, because the right code cannot be reached from the words in the
question.

Two cases were solved by both arms — `watch_quality_circuit_open` (the name contains
"circuit", a guessable pattern name) and `has_expired`. So the advantage is real but
narrow: it appears when naming and vocabulary diverge, and disappears when the code
happens to be named after what it does.

### The excluded case, and why

`semble-price-collapse` asked where differently-formatted prices are folded into one
value. This codebase has at least three defensible answers — `_deduplicate_prices`,
`parse_currency`, and `query_price_availability` — and the rubric scored only the
first. The plugin arm was marked wrong twice for naming the other two, which are
correct code. The case is kept in `evals/cases-semble.yaml`, tagged `broken`, as a
reminder: a discovery case is only valid when exactly one answer fits the words used.

---

## Headline: the fixture result did not survive a real repository

Everything below the next heading was measured on a nine-file synthetic fixture with
`haiku`. It is kept because it is real, and because the gap between it and the numbers
here is the most useful thing in this file.

Frozen 330-file snapshot of a production codebase, `sonnet`, 6 cases x 3 arms x 3 runs,
54 runs, 0 errors, $1.14:

| arm | route | correctness | judged | mean calls | context | cost |
|---|---:|---:|---:|---:|---:|---:|
| plugin | 67% | 89% | 33% | 3.4 | 1,079,404 | $0.0257 |
| stock | 50% | 100% | 100% | 3.0 | 812,169 | $0.0214 |
| baseline | 33% | 100% | 100% | 3.2 | 212,886 | $0.0162 |

### Context cost, per case

The plugin is more expensive on every single case, including the one designed to be
its best.

| case | plugin | baseline | ratio |
|---|---:|---:|---:|
| reference check, 4 same-name decoys | 57,620 | 18,733 | 3.1x |
| behavior described, name unknown | 125,304 | 14,910 | 8.4x |
| reasoning about one known file | 37,337 | 7,227 | 5.2x |
| literal string search | 28,475 | 4,098 | 6.9x |
| 10-line symbol in a 1276-line file | 49,174 | 9,565 | 5.1x |
| rename with a same-prefix trap | 61,891 | 16,429 | 3.8x |

The large-file case was built specifically to favour symbolic navigation: a 10-line
function inside 18k tokens of source, where reading the file whole should lose badly.
It lost anyway. Tool schemas for 21 Serena tools and 2 Semble tools enter context every
turn, and that fixed overhead is larger than the variable saving.

### The correctness regression

The plugin arm answered the reference case correctly in 1 of 3 runs. The two failures
both reported line 925 where the answer is 926.

Serena reports 0-based lines and `SKILL.md` instructs the agent to add one. In the
failing runs the agent applied that correction to the definition and omitted it for the
reference **within the same answer** — one run even prints "(0-based 1190)" beside a
correct 1191 and then gives a raw 925 for the call site. A literal text search reports
1-based lines and cannot produce this class of error; both other arms scored 100%.

This reproduced across two independent runs on two different corpora. An earlier
retraction of this finding, on the grounds that it looked like variance, was wrong.

### Where the advantage went

| corpus | model | plugin | baseline | ratio |
|---|---|---:|---:|---:|
| 9-file fixture | haiku | 1.9 | 5.2 | 2.7x |
| 9-file fixture | sonnet | 3.8 | 5.3 | 1.4x |
| 330-file snapshot | sonnet | 3.4 | 3.2 | 0.9x |

Both variables matter. A stronger model narrows the gap on the same corpus, and a
realistic corpus closes it. Neither alone explains the result, which is why both were
measured separately.

### What survived

Symbolic renaming. On the fixture it took 6.3 calls against the baseline's 18.3 and
cost $0.038 against $0.089. On the real repository the same case narrowed to 4.0 calls
against 5.3, with the baseline still cheaper overall. This is the one place where the
symbolic route does something text tools handle badly, and it is a narrower claim than
the project was built on.

### Reproducing

```bash
export ANTHROPIC_API_KEY=...
# Snapshot first. Never point --repo at a working tree: an earlier attempt did, another
# session edited the file mid-run, the symbol moved from line 920 to 926, and the whole
# measurement had to be thrown away.
cp -R <path>/changedetectionio /tmp/lcn-corpus/changedetectionio
uv run --python 3.12 --script tests/routing_eval.py \
  --cases evals/cases-sitespy.yaml --repo /tmp/lcn-corpus/changedetectionio \
  --allow-mutating --arms plugin,stock,baseline --runs 3 --model sonnet
```

---

## What this plugin does and does not buy you

Measured on the fixture in [`evals/`](evals/), 3 trials per case per arm, 30 runs,
`claude -p --bare` with `haiku`, $0.44:

| | route | tool used | evidence | claims | judged | budget | mean calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| plugin | 93% | 100% | 100% | 100% | 100% | 100% | **1.9** |
| baseline | 40% | 60% | 100% | 100% | 100% | 80% | **5.2** |

**Correctness was identical. Both arms scored 100% on evidence, forbidden claims, and
semantically judged claims.** On this fixture the plugin did not make a single answer
more correct than built-in tools did.

**The difference is how much work it took to get there:** 1.9 tool calls against 5.2,
with the gap concentrated exactly where the routing argument predicts.

| Case | plugin calls | baseline calls |
|---|---:|---:|
| reference check with a same-name decoy | 2.0 | 13.3 |
| behavior described, name unknown | 2.0 | 3.0 |
| implementation trace across files | 3.7 | 7.7 |
| reasoning about one known file | 1.0 | 1.0 |
| literal string search | 1.0 | 1.0 |

The last two rows matter as much as the first. They are the over-routing check: a
plugin that dragged a single-known-file question through symbolic tooling would be
worse than no plugin. It did not — both arms took exactly one call, and the plugin
chose a built-in tool 100% of the time when a built-in tool was right.

## Does the custom Serena context earn its keep?

This is the question that decides whether `contexts/claude-balanced.yml` should exist.
Serena ships its own `claude-code` context that excludes the identical six tools, so
the only difference between them is prompt wording: Serena's says "Read is FORBIDDEN
for discovery", this plugin's says to choose the narrowest tool that fits the question.

Three arms, 45 runs, 3 trials per case per arm, $0.63:

| arm | route | tool used | evidence | claims | judged | mean calls |
|---|---:|---:|---:|---:|---:|---:|
| plugin — this plugin's context + guidance | **93%** | 100% | 100% | 100% | 100% | **2.4** |
| stock — Serena's own context, no guidance | 60% | 100% | 100% | 100% | 100% | 3.5 |
| baseline — no MCP servers | 40% | 60% | 100% | 100% | 100% | 4.9 |

Mean tool calls per case:

| Case | plugin | stock | baseline |
|---|---:|---:|---:|
| reference check with a same-name decoy | **3.3** | 7.7 | 15.0 |
| behavior described, name unknown | **2.0** | 3.3 | 2.3 |
| implementation trace across files | 4.7 | **4.3** | 5.0 |
| reasoning about one known file | 1.0 | 1.0 | 1.0 |
| literal string search | 1.0 | 1.0 | 1.0 |

**Verdict: keep the custom context.** Against stock it routes correctly 93% of the time
versus 60%, and reaches the same answers in 2.4 calls versus 3.5 — less than half the
calls on the reference case. Unlike the baseline's zeros, stock's routing misses are
genuine judgment differences: it has exactly the same tools available and chose
differently.

Correctness was identical across all three arms on every case. Nothing here says the
plugin makes answers better. It says the same answers cost less.

Two honest limits on that verdict. The `plugin` arm carries **both** the custom context
and the navigate-code guidance, so 93% against 60% is their combined effect and this
does not isolate the context alone — separating them needs a fourth arm. And on
implementation tracing stock was marginally cheaper (4.3 against 4.7), so the win is not
uniform across question types.

## How to read the routing columns

`route` and `tool used` look like large wins and mostly are not. On cases expecting
Serena or Semble the baseline scores 0% **by construction** — it has no such tools to
choose. Those columns are a plugin-arm diagnostic, not a head-to-head result. The
honest comparisons are mean calls, the correctness columns, and routing on the two
built-in cases.

## Reproducing this

```bash
export ANTHROPIC_API_KEY=...
uv run --python 3.12 --script tests/routing_eval.py --runs 3 --model haiku \
  --json evals/results/routing-haiku-3runs.json
```

Raw per-run results, including tool sequences and answers, are in
[`evals/results/`](evals/results/). The corpus is checked into this repository rather
than pinned from an external project, so the ground truth is exact and the suite is
redistributable. [`evals/README.md`](evals/README.md) documents the scoring model and
its caveats — read the caveats before quoting a number.

## Not yet measured

Issue #6 also asks for latency, peak RSS, index size on disk, and cold-versus-warm
cache behavior. None of those are collected yet, and no claim is made about them here.
The one number available: first Semble start downloads roughly 32 MB of embedding model.

## Historical results

The figures below came from a private TypeScript monorepo and predate the public suite.
They are kept because they motivated the original routing boundary, not because they are
reproducible — the corpus is not redistributable and the exact counts cannot be
reconstructed from this repository. **Do not cite them as evidence.**

| Task | Symbol-aware route | Built-in route | Result |
|---|---:|---:|---|
| Reference check for an ambiguous symbol | 2 tool calls | 19 tool calls | Same substantive conclusion |
| Read and reason about known code | 6 tool calls | 4 tool calls | Built-ins produced the more accurate answer |

The public suite reproduced the shape of the first row on its own fixture (2.0 against
13.3 calls, same conclusion). It has not reproduced the second row: on the
known-file case both arms took one call and both were correct.

## Protocol notes

Tool versions, repository size, language-server state, model choice, prompts, and cache
warmth all affect these numbers. Any new public claim should ship with the fixture or
pinned revision it was measured on, the raw traces, and enough trials to show variance —
a single run of the reference case has been observed anywhere between 1 and 13 calls.
