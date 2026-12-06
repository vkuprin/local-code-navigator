# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml==6.0.2",
# ]
# ///

"""Score Harbor job output for the v2 benchmark.

Reads every trial under bench/runs/lcn-v2-<arm>/, from the agent's own stream-json
output (agent/claude-code.txt) and the verifier's reward.json, and writes:

  <out>/runs.jsonl    one line per trial: checks, tools, tokens, cost, answer
  <out>/summary.json  per suite and arm: correct, tokens, calls, cost

Tool outputs are never written: they quote the private corpus.

Rubric: measured/<this measurement>/rubric_v1.md, mirrored in check_* below.
Usage: uv run --script bench/score.py [--runs bench/runs] [--out evals/results/2026-12-v2]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CASE_FILES = [ROOT / "evals" / "cases-sitespy.yaml", ROOT / "evals" / "cases-semble.yaml"]
SUITE_OF = {"cases-sitespy.yaml": "sitespy", "cases-semble.yaml": "semble"}
ARMS = ("plugin", "stock", "baseline")
# Loading a deferred tool's schema is bookkeeping, not navigation (same as v1).
ROUTE_NEUTRAL = {"ToolSearch", "Skill", "TodoWrite"}
ANSWER_CHARS = 1500
# Cases scored partly by hand: the answer must be read to tell naming a decoy in order
# to exclude it from presenting it as a reference.
LABELED_CASES = {"real-reference-ambiguous"}
# Cases kept in runs.jsonl but left out of the summary, each with its reason in the
# case file: `broken` before the run, `ambiguous` when found after it.
EXCLUDED_TAGS = {"broken", "ambiguous"}


def load_cases() -> dict[str, dict]:
    out = {}
    for path in CASE_FILES:
        for case in yaml.safe_load(path.read_text()):
            case["suite"] = SUITE_OF[path.name]
            out[case["id"]] = case
    return out


def route_of(tool: str) -> str:
    if tool.startswith("mcp__serena__"):
        return "serena"
    if tool.startswith("mcp__semble__"):
        return "semble"
    return "builtin"


def normalize(text: str) -> str:
    """Lowercase, and strip digit grouping so 18,200 matches 18200 (same as v1)."""
    out = []
    for i, ch in enumerate(text):
        if ch in ",_" and 0 < i < len(text) - 1 and text[i - 1].isdigit() and text[i + 1].isdigit():
            continue
        out.append(ch)
    return "".join(out).lower()


def contains_token(answer: str, needle: str) -> bool:
    """Whole-token match: `926` must not match inside `1926` (v1 used a substring)."""
    pattern = r"(?<![A-Za-z0-9_])" + re.escape(normalize(needle)) + r"(?![A-Za-z0-9_])"
    return re.search(pattern, normalize(answer)) is not None


def parse_stream(path: Path) -> dict:
    """Pull what scoring needs out of Claude Code's stream-json output."""
    init: dict = {}
    result: dict = {}
    tools: list[str] = []
    request_inputs: dict[str, int] = {}
    for line in path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            init = event
        elif kind == "assistant":
            message = event.get("message") or {}
            # Subagents are disallowed; skip anything nested anyway so the counts stay
            # the agent's own.
            if event.get("parent_tool_use_id"):
                continue
            for block in message.get("content") or []:
                if block.get("type") == "tool_use":
                    tools.append(block.get("name", ""))
            usage = message.get("usage") or {}
            # One request can arrive as several events sharing a message id.
            if message.get("id") and message["id"] not in request_inputs:
                request_inputs[message["id"]] = (
                    usage.get("input_tokens", 0)
                    + usage.get("cache_read_input_tokens", 0)
                    + usage.get("cache_creation_input_tokens", 0)
                )
        elif kind == "result":
            result = event

    model_usage = result.get("modelUsage") or {}
    # Same formula as v1 (tests/routing_eval.py): input + cache read + cache creation,
    # summed over every model request of the run, all models.
    tokens_in = sum(
        m.get("inputTokens", 0) + m.get("cacheReadInputTokens", 0) + m.get("cacheCreationInputTokens", 0)
        for m in model_usage.values()
    )
    tokens_out = sum(m.get("outputTokens", 0) for m in model_usage.values())
    return {
        "model": init.get("model"),
        "claude_code_version": init.get("claude_code_version"),
        "mcp_servers": {s.get("name"): s.get("status") for s in init.get("mcp_servers") or []},
        "tools_available": len(init.get("tools") or []),
        "tools": tools,
        "requests": len(request_inputs),
        "first_request_input": next(iter(request_inputs.values()), None),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "models_used": sorted(model_usage),
        "cost": result.get("total_cost_usd"),
        "duration_ms": result.get("duration_ms"),
        "num_turns": result.get("num_turns"),
        "finished": bool(result) and result.get("subtype") == "success" and not result.get("is_error"),
        "stop": result.get("subtype"),
        "answer": result.get("result") or "",
    }


def load_labels(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open() as handle:
        return {row["trial"]: row for row in csv.DictReader(handle)}


def task_name(trial: Path) -> str | None:
    for name in ("config.json", "result.json"):
        p = trial / name
        if not p.exists():
            continue
        data = json.loads(p.read_text())
        task = data.get("task") or {}
        path = task.get("path") if isinstance(task, dict) else None
        if path:
            return Path(path).name
        if data.get("task_name"):
            return Path(data["task_name"]).name
    return None


def score_trial(arm: str, trial: Path, case: dict, labels: dict[str, dict]) -> dict:
    stream = trial / "agent" / "claude-code.txt"
    run = parse_stream(stream) if stream.exists() else {"finished": False, "answer": "", "tools": []}
    answer = run.get("answer", "")
    needles = case.get("must_include") or []
    row: dict = {
        "arm": arm,
        "suite": case["suite"],
        "case": case["id"],
        "trial": trial.name,
        "excluded": bool(EXCLUDED_TAGS & set(case.get("tags") or [])),
        "evidence": all(contains_token(answer, s) for s in needles),
        "evidence_substring_v1": all(normalize(s) in normalize(answer) for s in needles),
        "missing_evidence": [s for s in needles if not contains_token(answer, s)],
    }
    reward = trial / "verifier" / "reward.json"
    files = None
    if case.get("expect_file_contains") or case.get("expect_file_lacks"):
        files = bool(json.loads(reward.read_text()).get("files")) if reward.exists() else False
    row["files"] = files

    label = None
    if case["id"] in LABELED_CASES:
        entry = labels.get(f"{arm}/{trial.name}")
        label = None if entry is None else entry["pass"].strip() == "1"
    row["label"] = label

    substantive = [t for t in run.get("tools", []) if t not in ROUTE_NEUTRAL]
    row["first_route"] = route_of(substantive[0]) if substantive else None
    row["calls"] = len(substantive)
    row["within_budget"] = len(substantive) <= case.get("max_tool_calls", 8)

    checks = [run.get("finished", False), row["evidence"]]
    if files is not None:
        checks.append(files)
    pending = case["id"] in LABELED_CASES and label is None
    if case["id"] in LABELED_CASES and label is not None:
        checks.append(label)
    row["correct"] = None if pending and all(checks) else all(checks)

    for key in ("finished", "stop", "model", "claude_code_version", "mcp_servers", "tools_available",
                "requests", "first_request_input", "tokens_in", "tokens_out", "models_used", "cost",
                "duration_ms", "num_turns", "tools"):
        row[key] = run.get(key)
    row["answer"] = answer[:ANSWER_CHARS]
    return row


def mean(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return round(statistics.fmean(values), 4) if values else None


def summarize(all_rows: list[dict]) -> dict:
    rows = [r for r in all_rows if not r["excluded"]]
    out: dict = {"excluded_runs": {c: sum(r["case"] == c for r in all_rows)
                                   for c in sorted({r["case"] for r in all_rows if r["excluded"]})}}
    for suite in sorted({r["suite"] for r in rows}):
        out[suite] = {}
        for arm in ARMS:
            rs = [r for r in rows if r["suite"] == suite and r["arm"] == arm]
            if not rs:
                continue
            out[suite][arm] = {
                "runs": len(rs),
                "not_finished": sum(not r["finished"] for r in rs),
                "correct": sum(r["correct"] is True for r in rs),
                "pending_labels": sum(r["correct"] is None for r in rs),
                "evidence_token": sum(r["evidence"] for r in rs),
                "evidence_substring_v1": sum(r["evidence_substring_v1"] for r in rs),
                "tokens_in_total": sum(r["tokens_in"] or 0 for r in rs),
                "tokens_in_mean": mean([r["tokens_in"] for r in rs]),
                "first_request_input_mean": mean([r["first_request_input"] for r in rs]),
                "calls_mean": mean([r["calls"] for r in rs]),
                "cost_total": round(sum(r["cost"] or 0 for r in rs), 4),
                "cost_mean": mean([r["cost"] for r in rs]),
                "per_case_tokens_in_mean": {
                    c: mean([r["tokens_in"] for r in rs if r["case"] == c])
                    for c in sorted({r["case"] for r in rs})
                },
            }
        base = out[suite].get("baseline")
        if base:
            for arm, stats in out[suite].items():
                if arm == "baseline" or not base["tokens_in_total"]:
                    continue
                stats["tokens_in_total_vs_baseline"] = round(stats["tokens_in_total"] / base["tokens_in_total"], 2)
                ratios = [stats["per_case_tokens_in_mean"][c] / base["per_case_tokens_in_mean"][c]
                          for c in stats["per_case_tokens_in_mean"]
                          if base["per_case_tokens_in_mean"].get(c)]
                stats["per_case_ratio_min"] = round(min(ratios), 2) if ratios else None
                stats["per_case_ratio_max"] = round(max(ratios), 2) if ratios else None
    out["models"] = sorted({m for r in all_rows for m in (r.get("models_used") or [])})
    out["claude_code_versions"] = sorted({r["claude_code_version"] for r in all_rows if r.get("claude_code_version")})
    out["runs_total"] = len(all_rows)
    out["cost_total_all_runs"] = round(sum(r["cost"] or 0 for r in all_rows), 4)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, default=ROOT / "bench" / "runs")
    parser.add_argument("--out", type=Path, default=ROOT / "evals" / "results" / "2026-12-v2")
    parser.add_argument("--labels", type=Path, default=None,
                        help="CSV with columns trial,pass,note; default <out>/labels.csv")
    args = parser.parse_args()

    cases = load_cases()
    labels = load_labels(args.labels or args.out / "labels.csv")
    rows = []
    for arm in ARMS:
        job = args.runs / f"lcn-v2-{arm}"
        if not job.is_dir():
            continue
        for trial in sorted(p for p in job.iterdir() if (p / "agent").is_dir()):
            name = task_name(trial)
            if name not in cases:
                print(f"skip {trial}: unknown task {name!r}")
                continue
            rows.append(score_trial(arm, trial, cases[name], labels))

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "runs.jsonl").open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = summarize(rows)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    print(f"{len(rows)} trials -> {args.out}")
    print(f"  {'suite':8s} {'arm':9s} {'runs':>4s} {'correct':>8s} {'pend':>5s} {'tok_in mean':>12s} "
          f"{'1st req':>8s} {'calls':>6s} {'cost':>8s} {'vs base':>8s}")
    for suite, arms in summary.items():
        if suite == "excluded_runs" or not isinstance(arms, dict):
            continue
        for arm, s in arms.items():
            print(f"  {suite:8s} {arm:9s} {s['runs']:>4d} {s['correct']:>8d} {s['pending_labels']:>5d} "
                  f"{s['tokens_in_mean'] or 0:>12,.0f} {s['first_request_input_mean'] or 0:>8,.0f} "
                  f"{s['calls_mean'] or 0:>6.1f} {s['cost_total']:>8.4f} "
                  f"{str(s.get('tokens_in_total_vs_baseline', '')):>8s}")
    print(f"  models: {summary['models']}  claude code: {summary['claude_code_versions']}  "
          f"cost (all {summary['runs_total']} runs): {summary['cost_total_all_runs']} USD  "
          f"excluded: {summary['excluded_runs']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
