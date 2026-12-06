# The August harness

`tests/routing_eval.py` is the harness I used in August 2026. It runs `claude -p --bare`
on each question in up to 3 setups and scores the answers. The December rerun uses
[`bench/`](../bench/) on Harbor instead. Results of both are in
[BENCHMARKS.md](../BENCHMARKS.md).

## What is here

```text
evals/cases.yaml                questions for the 9-file test codebase
evals/cases-sitespy.yaml        questions for the real codebase (the codebase itself is private)
evals/cases-semble.yaml         semantic-search questions for the real codebase
evals/fixture/                  the 9-file test codebase, written here so anyone can use it
evals/results/                  raw results of every run
```

## Run it

```bash
export ANTHROPIC_API_KEY=...   # --bare never reads OAuth or the keychain
uv run --python 3.12 --script tests/routing_eval.py --runs 3 --model haiku
```

Useful flags: `--case <text>` runs one question, `--no-judge` skips the LLM judge,
`--max-cost-usd` caps the spend, `--json <path>` keeps the full results. For your own
codebase, add `--cases <file> --repo <frozen copy> --arms plugin,stock,baseline`.

## The 3 setups

| setup | Serena guidance | routing guidance | MCP servers |
|---|---|---|---|
| `plugin` | mine (`claude-balanced.yml`) | yes | yes |
| `stock` | Serena's own (`claude-code`) | no | yes |
| `baseline` | none | no | none |

`plugin` against `baseline` asks if the servers help at all. `plugin` against `stock` asks
if my guidance adds anything over Serena's own. That is the harder question, and the one
almost nobody runs.

## What it scores

| score | question |
|---|---|
| route | was the first real tool the right kind for this question? |
| evidence | does the answer contain what it must contain? |
| claims | does it avoid a forbidden string? |
| judged | does it avoid a forbidden claim? Checked by an LLM judge |
| budget | did it stay under the tool-call limit? |
| tok_in | how many input tokens did the run use? |

They fail separately on purpose. An answer can be right by luck after 6 wrong turns, or
route perfectly and still cite nothing.

On questions that expect Serena or Semble, `baseline` scores 0% on route by construction:
it has no such tools. So route is a check on `plugin`, not a score to compare. Compare
setups on calls, tokens and correctness.

## 6 ways it gave wrong numbers

Each one made the plugin look better, and each one is fixed or written down. If you build
something like this, expect the same.

1. **Evidence checked as a substring.** `18,200` did not match `18200`. Now digit grouping
   is ignored.
2. **Forbidden claims checked as a substring.** The best answer named a look-alike to rule
   it out, and was scored as wrong. Claims like that need a judge.
3. **A tight turn limit.** It cut the baseline off mid-task, and the cut-off counted as an
   error. Missing data looked like a loss.
4. **The wrong token field.** `usage.input_tokens` counts only the part that was not
   cached. It said 7 tokens for runs that read 49,000. The real totals are in `modelUsage`.
5. **A moving codebase.** The first real run read a live working copy while another session
   edited it. The function under test moved from line 920 to 926 mid-run. Always copy and
   freeze the codebase first.
6. **Tools that were not what I thought.** Found in December: `--allowed-tools` only skips
   the permission prompt, and `--bare` runs a simple mode. So the baseline searched with
   shell commands, not with Grep and Glob. `bench/` fixes this by running Claude Code
   normally, with the same tool set in every setup.

## When to add a rule to the guidance

Every sentence in `SKILL.md` costs tokens in every session that loads the plugin.
`tests/parse_config.py` fails if the guidance grows past a set limit.

To add a rule:

1. Write a question the current guidance gets wrong. If you cannot, the rule is a guess.
2. Show it passing with the rule and failing without it, over 3 runs or more. One run
   cannot tell a fix from luck.
3. If the rule goes over the limit, raise the limit in the same change and say why.

To remove a rule: delete it, run the questions, and keep the deletion if nothing gets worse.
