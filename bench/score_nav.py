# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml==6.0.2",
# ]
# ///

"""Score the navigation benchmark from Harbor output. Code checks only, no judge.

Each answer must end with a line `ANSWER: ...`. Rubric v1, `correct`: that line contains
every `expect_all` token of its case and none of the `expect_none` tokens, matched as
whole tokens. Rubric v2 adds `sites_found`: the same, but a `path:N` call site also counts at
N-1 or N+1, so finding the site is scored apart from reporting its exact line. Reads bench/runs/lcn-nav-<setup>/ and writes <out>/runs.jsonl and
<out>/summary.json. Tool outputs are not written.

Usage: uv run --script bench/score_nav.py [--runs bench/runs] [--out evals/results/2026-12-nav]
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import contains_token, parse_stream, task_name  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases-saleor.yaml"
SETUPS = ("none", "serena-forced", "serena-forced-rule", "serena-forced-remind", "serena-full-forced", "semble-forced", "both-forced", "both-hook",
          "both-rule", "both", "serena", "semble",
          "both-rule-eager", "both-eager", "serena-eager", "semble-eager")
ROUTE_NEUTRAL = {"ToolSearch", "Skill", "TodoWrite"}


def answer_line(answer: str) -> str | None:
    lines = [re.sub(r"[`*_]{1,3}(?=ANSWER)|[`*]", "", line).strip() for line in answer.splitlines()]
    hits = [line for line in lines if line.upper().startswith("ANSWER:")]
    return hits[-1][len("ANSWER:"):].strip() if hits else None


def hook_events(stream: Path) -> tuple[int, int]:
    """Calls the plugin's hook refused, and shell commands sent with its MCP_FALLBACK=1 escape."""
    blocked = fallback = 0
    for line in stream.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == "Bash":
                if str((block.get("input") or {}).get("command", "")).lstrip().startswith("MCP_FALLBACK=1"):
                    fallback += 1
            if block.get("type") == "tool_result" and "BLOCKED by local-code-navigator" in json.dumps(block.get("content")):
                blocked += 1
    return blocked, fallback


def near(line: str, token: str) -> bool:
    """Rubric v2 "found": a `path:N` token also matches `path:N-1` or `path:N+1`.

    Separates finding the right call site from reporting its exact line. Serena reports
    0-based lines; an agent that copies them names the right site one line early.
    """
    m = re.fullmatch(r"(.+\.(?:py|ts|tsx)):(\d+)", token)
    if not m:
        return contains_token(line, token)
    path, n = m.group(1), int(m.group(2))
    return any(contains_token(line, f"{path}:{k}") for k in (n - 1, n, n + 1))


def score_trial(setup: str, trial: Path, case: dict) -> dict:
    stream = trial / "agent" / "claude-code.txt"
    run = parse_stream(stream) if stream.exists() else {"finished": False, "answer": "", "tools": []}
    blocked, fallback = hook_events(stream) if stream.exists() else (0, 0)
    line = answer_line(run.get("answer", ""))
    want = case.get("expect_all") or []
    avoid = case.get("expect_none") or []
    found = [t for t in want if line is not None and contains_token(line, t)]
    decoys = [t for t in avoid if line is not None and contains_token(line, t)]
    tools = run.get("tools", [])
    substantive = [t for t in tools if t not in ROUTE_NEUTRAL]
    correct = bool(run.get("finished")) and line is not None and len(found) == len(want) and not decoys
    found_v2 = (bool(run.get("finished")) and line is not None
                and all(near(line, t) for t in want) and not any(near(line, t) for t in avoid))
    return {
        "setup": setup, "case": case["id"], "type": case.get("type"), "trial": trial.name,
        "correct": correct, "sites_found": found_v2, "finished": run.get("finished"), "answer_line": line,
        "found": len(found), "expected": len(want), "missing": [t for t in want if t not in found],
        "decoys_named": decoys,
        "calls": len(substantive),
        "serena_calls": sum(t.startswith("mcp__serena__") for t in tools),
        "semble_calls": sum(t.startswith("mcp__semble__") for t in tools),
        "tools": tools,
        "hook_blocked": blocked, "fallback_calls": fallback,
        "tokens_in": run.get("tokens_in"), "tokens_out": run.get("tokens_out"),
        "cost": run.get("cost"), "duration_ms": run.get("duration_ms"), "num_turns": run.get("num_turns"),
        "model": run.get("model"), "claude_code_version": run.get("claude_code_version"),
        "mcp_servers": run.get("mcp_servers"), "stop": run.get("stop"),
        "answer": (run.get("answer") or "")[:1500],
    }


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    """95% Wilson score interval for k successes in n runs, as percentages."""
    if not n:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return [round(100 * max(0.0, centre - half), 1), round(100 * min(1.0, centre + half), 1)]


def mean(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return round(statistics.fmean(values), 2) if values else None


def summarize(rows: list[dict]) -> dict:
    types = sorted({r["type"] for r in rows})
    out: dict = {"setups": {}, "types": types}
    for setup in SETUPS:
        rs = [r for r in rows if r["setup"] == setup]
        if not rs:
            continue
        out["setups"][setup] = {
            "runs": len(rs),
            "correct": sum(r["correct"] for r in rs),
            "sites_found": sum(r["sites_found"] for r in rs),
            "sites_found_ci95": wilson(sum(r["sites_found"] for r in rs), len(rs)),
            "correct_ci95": wilson(sum(r["correct"] for r in rs), len(rs)),
            "sites_found_by_type": {t: [sum(r["sites_found"] for r in rs if r["type"] == t),
                                  sum(r["type"] == t for r in rs)] for t in types},
            "correct_by_type": {t: [sum(r["correct"] for r in rs if r["type"] == t),
                                    sum(r["type"] == t for r in rs)] for t in types},
            "correct_by_case": {c: sum(r["correct"] for r in rs if r["case"] == c)
                                for c in sorted({r["case"] for r in rs})},
            "not_finished": sum(not r["finished"] for r in rs),
            "no_answer_line": sum(r["answer_line"] is None for r in rs),
            "runs_using_serena": sum(r["serena_calls"] > 0 for r in rs),
            "runs_using_semble": sum(r["semble_calls"] > 0 for r in rs),
            "runs_with_hook_block": sum(r["hook_blocked"] > 0 for r in rs),
            "runs_with_fallback": sum(r["fallback_calls"] > 0 for r in rs),
            "calls_mean": mean([r["calls"] for r in rs]),
            "minutes_mean": mean([(r["duration_ms"] or 0) / 60000 for r in rs]),
            "tokens_in_mean": mean([r["tokens_in"] for r in rs]),
            "cost_total": round(sum(r["cost"] or 0 for r in rs), 4),
        }
    out["models"] = sorted({r["model"] for r in rows if r.get("model")})
    out["claude_code_versions"] = sorted({r["claude_code_version"] for r in rows if r.get("claude_code_version")})
    out["runs_total"] = len(rows)
    out["cost_total"] = round(sum(r["cost"] or 0 for r in rows), 4)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, default=ROOT / "bench" / "runs")
    parser.add_argument("--out", type=Path, default=ROOT / "evals" / "results" / "2026-12-nav")
    parser.add_argument("--prefix", default="lcn-nav-")
    parser.add_argument("--cases", type=Path, default=CASES)
    args = parser.parse_args()
    cases = {c["id"]: c for c in yaml.safe_load(args.cases.read_text())}
    rows = []
    for setup in SETUPS:
        # `-extra`: the 5 discovery replacements, run after the main batch with the same config.
        for job in (args.runs / f"{args.prefix}{setup}", args.runs / f"{args.prefix}{setup}-extra"):
            if not job.is_dir():
                continue
            for trial in sorted(p for p in job.iterdir() if (p / "agent").is_dir()):
                name = task_name(trial)
                if name in cases and not {"broken", "memorized"} & set(cases[name].get("tags") or []):
                    rows.append(score_trial(setup, trial, cases[name]))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "runs.jsonl").open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = summarize(rows)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{len(rows)} trials -> {args.out}")
    print(f"  {'setup':14s} {'found':>9s} {'exact':>9s} " + " ".join(f"{t:>12s}" for t in summary["types"])
          + f" {'calls':>6s} {'min':>5s} {'serena':>7s} {'semble':>7s} {'no-ans':>6s} {'cost':>7s}")
    for setup, s in summary["setups"].items():
        by = " ".join(f"{s['correct_by_type'][t][0]:>5d} of {s['correct_by_type'][t][1]:<3d}" for t in summary["types"])
        print(f"  {setup:14s} {s['sites_found']:>3d} of {s['runs']:<3d} {s['correct']:>3d} of {s['runs']:<3d} {by} {s['calls_mean'] or 0:>6.1f} "
              f"{s['minutes_mean'] or 0:>5.1f} {s['runs_using_serena']:>7d} {s['runs_using_semble']:>7d} "
              f"{s['no_answer_line']:>6d} {s['cost_total']:>7.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
