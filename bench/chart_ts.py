"""Draw the TypeScript-benchmark chart from evals/results/2026-12-ts/, so every number is traceable.

The stronger set (Outline): questions built so a careful grep is likely to get them wrong.
Writes docs/ts-light.svg and docs/ts-dark.svg.

Usage: python3 bench/chart_ts.py
"""

from __future__ import annotations

import json
import statistics
from html import escape
from pathlib import Path

from chart_table import render as render_table
from style import THEMES

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "evals" / "results" / "2026-12-ts"
OUT = ROOT / "docs"

SETUPS = [
    ("none", "grep only", "Claude Code's own tools", ["grep"]),
    ("serena-forced", "Serena", "symbol tools only, no grep", ["serena"]),
    ("serena-full-forced", "Serena, full", "its own search too, no grep", ["serena"]),
    ("semble-forced", "Semble", "no grep", ["semble"]),
    ("both-forced", "Serena + Semble", "no grep", ["serena", "semble"]),
    ("both-rule", "my plugin", "free choice, grep available", ["serena", "semble"]),
]
TYPES = [("discovery", "find"), ("references", "callers"), ("references-exact", "exact line"), ("alias", "aliases"), ("hierarchy", "subclasses"), ("override", "overrides")]
FREE = ("both-rule", "both-rule-eager")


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
    plugin = [r for r in rows if r["setup"] == "both-rule"]
    data["plugin_mcp_runs"] = sum(r["serena_calls"] + r["semble_calls"] > 0 for r in plugin)
    data["plugin_runs"] = len(plugin)
    eager = [r for r in rows if r["setup"] == "both-rule-eager"]
    data["eager_runs"] = len(eager)
    data["eager_found"] = sum(r["sites_found"] for r in eager)
    data["eager_mcp_runs"] = sum(r["serena_calls"] + r["semble_calls"] > 0 for r in eager)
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
        "eyebrow": f"TypeScript  ·  Outline, 2,494 files  ·  {data['cases']} questions x 3 runs",
        "title": "Serena finds what grep finds. Semble finds less.",
        "subtitle": [f"Right code found, out of {st['none']['runs']}. Questions built to trip up grep: same-named methods, "
                     "renamed imports, re-exports, indirect subclasses.",
                     "Answers from the TypeScript compiler. Claude Code 2.1.337, claude-sonnet-5-5. "
                     "Rows 2 to 5 have no grep or shell."],
        "value_label": "right code found", "columns": [label for _, label in TYPES],
        "bar_w": 130, "col_dx": 78, "width": 1220, "rows": rows,
        "footer": [
            f"Serena found every site, but it counts lines from 0 and the agent copied the numbers: all "
            f"{data['serena_off_by_one']} of its answers that missed the exact line were one line early.",
            "Semble missed real call sites, uses through renamed imports, and overriding methods.",
            f"My plugin, free choice: the agent called Serena or Semble in {data['plugin_mcp_runs']} of "
            f"{data['plugin_runs']} runs. With all tool schemas loaded up front: {data['eager_found']} of "
            f"{data['eager_runs']} found, tools in {data['eager_mcp_runs']} runs.",
            "Found: the right sites, a line off by 1 still counts. Exact line: every line exact. Small numbers: 95% interval.",
        ],
        "desc": "; ".join(f"{name}: {st[k]['correct']} of {st[k]['runs']} found" for k, name, _, _ in SETUPS) + ".",
    }
    return render_table(spec, c)


def main() -> None:
    data = load()
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (OUT / f"ts-{name}.svg").write_text(render(data, theme))
    print(f"wrote {OUT}/ts-light.svg and ts-dark.svg")


if __name__ == "__main__":
    main()
