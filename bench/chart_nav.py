"""Draw the navigation chart from evals/results/2026-12-nav/, so every number is traceable.

Main view: native search against setups where the agent has to find code through Serena,
Semble or both. Writes docs/nav-light.svg and docs/nav-dark.svg.

Usage: python3 bench/chart_nav.py
"""

from __future__ import annotations

import json
import statistics
from html import escape
from pathlib import Path

from chart_table import render as render_table
from style import THEMES

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "evals" / "results" / "2026-12-nav"
OUT = ROOT / "docs"

SETUPS = [
    ("none", "grep only", "Claude Code's own tools", ["grep"]),
    ("serena-forced", "Serena", "symbol tools only, no grep", ["serena"]),
    ("semble-forced", "Semble", "no grep", ["semble"]),
    ("both-forced", "Serena + Semble", "no grep", ["serena", "semble"]),
    ("both-hook", "my plugin + hook", "hook blocks grep and find", ["serena", "semble"]),
]
TYPES = [("discovery", "find"), ("references", "callers"), ("references-exact", "exact line"), ("chain", "chain"), ("impact", "impact")]
FREE = ("both-rule", "both", "serena", "semble")


def load() -> dict:
    summary = json.loads((RESULTS / "summary.json").read_text())
    rows = [json.loads(line) for line in (RESULTS / "runs.jsonl").open()]
    data: dict = {"setups": {}}
    for key, *_ in SETUPS:
        s = summary["setups"][key]
        rs = [r for r in rows if r["setup"] == key]
        data["setups"][key] = {
            "correct": s["sites_found"], "runs": s["runs"], "ci": s.get("sites_found_ci95"),
            "by_type": {**s["sites_found_by_type"], "references-exact": s["correct_by_type"]["references"]},
            "mcp_per_run": statistics.fmean(r["serena_calls"] + r["semble_calls"] for r in rs),
            "median_s": statistics.median((r["duration_ms"] or 0) / 1000 for r in rs),
        }
    def off_by_one(r: dict) -> bool:
        line = r["answer_line"] or ""
        miss = [m.rsplit(":", 1) for m in r["missing"] if m.rsplit(":", 1)[-1].isdigit()]
        return bool(miss) and len(miss) == len(r["missing"]) and all(
            f"{p}:{int(n) - 1}" in line for p, n in miss)
    serena_fails = [r for r in rows if r["setup"] == "serena-forced" and not r["correct"]]
    data["serena_fails"] = len(serena_fails)
    data["serena_off_by_one"] = sum(off_by_one(r) for r in serena_fails)
    hook = [r for r in rows if r["setup"] == "both-hook"]
    data["hook_fallback_runs"] = sum(r["fallback_calls"] > 0 for r in hook)
    data["hook_runs"] = len(hook)
    free = [r for r in rows if r["setup"] in FREE]
    data["free_runs"] = len(free)
    data["free_mcp_runs"] = sum(r["serena_calls"] + r["semble_calls"] > 0 for r in free)
    data["free_correct"] = sum(r["correct"] for r in free)
    data["cases"] = len({r["case"] for r in rows})
    return data


def render(data: dict, c: dict) -> str:
    st = data["setups"]
    rows = []
    for key, name, detail, icons in SETUPS:
        d = st[key]
        cells, weak = [], []
        for tkey, _ in TYPES:
            got, total = d["by_type"].get(tkey, [0, 0])
            cells.append(f"{got}/{total}")
            weak.append(got < total)
        rows.append({"icons": icons, "name": name, "detail": detail, "value": d["correct"], "of": d["runs"],
                     "ci": d.get("ci"), "cells": cells, "weak": weak,
                     "mcp": "0" if key == "none" else f"{d['mcp_per_run']:.1f}", "time": f"{d['median_s']:.0f} s"})
    spec = {
        "title": "How well does the agent find code through Serena and Semble?",
        "subtitle": [f"Right code found, of {st['none']['runs']}: {data['cases']} questions x 3 runs about Saleor (4,378 "
                     "Python files). Claude Code 2.1.337, claude-sonnet-5-5.",
                     "Rows 2 to 4 have no grep or shell. Grep alone was right on all 18 questions, so this set "
                     "shows where tools hurt, not where they help."],
        "value_label": "right code found", "columns": [label for _, label in TYPES],
        "bar_w": 160, "col_dx": 64, "rows": rows,
        "footer": [
            f"Serena found every caller, but it counts lines from 0 and the agent copied the numbers: "
            f"{data['serena_off_by_one']} of {data['serena_fails']} caller answers were one line early.",
            "Semble missed callers behind an aliased import, and the one direct call among 75 calls of a same-named wrapper.",
            f"My plugin + hook: the agent got past the hook with its MCP_FALLBACK=1 escape in "
            f"{data['hook_fallback_runs']} of {data['hook_runs']} runs. With free choice it never called the tools "
            f"({data['free_mcp_runs']} of {data['free_runs']} runs).",
            "Found: the right sites, a line off by 1 still counts. Exact line: every line exact. Small numbers: 95% interval.",
        ],
        "desc": "; ".join(f"{name}: {st[k]['correct']} of {st[k]['runs']} found" for k, name, _, _ in SETUPS) + ".",
    }
    return render_table(spec, c)


def main() -> None:
    data = load()
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (OUT / f"nav-{name}.svg").write_text(render(data, theme))
    print(f"wrote {OUT}/nav-light.svg and nav-dark.svg")


if __name__ == "__main__":
    main()
