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

from chart import THEMES, bar

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "evals" / "results" / "2026-12-nav"
OUT = ROOT / "docs"

SETUPS = [
    ("none", "grep only", "Claude Code's own tools"),
    ("serena-forced", "Serena", "symbol tools only, no grep"),
    ("semble-forced", "Semble", "no grep"),
    ("both-forced", "Serena + Semble", "no grep"),
    ("both-hook", "my plugin + hook", "hook blocks grep and find"),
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
    W = 900
    left, bar_w, bh, step = 196, 170, 24, 46
    type_x0, type_dx = left + bar_w + 96, 58
    col_mcp, col_time = W - 112, W - 32
    out: list[str] = []

    def t(x, y, s, size=13, fill=None, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill or c["ink"]}" text-anchor="{anchor}">{escape(s)}</text>')

    st = data["setups"]
    base = st["none"]
    t(32, 44, "How well does the agent find code through Serena and Semble?", size=18, weight=600)
    t(32, 70, f"Right code found, of {base['runs']}: {data['cases']} hard questions x 3 runs about Saleor "
              "(4,378 Python files). Claude Code 2.1.337, claude-sonnet-5-5.", size=13, fill=c["ink2"])
    t(32, 90, "In rows 2 to 4 the agent has no grep, find or shell. Grep alone was right on all 18 questions,",
      size=13, fill=c["ink2"])
    t(32, 110, "so this set can show where the tools hurt, not where they help.", size=13, fill=c["ink2"])

    top = 150
    t(left, top, "right code found", size=12, fill=c["ink2"])
    for i, (_, label) in enumerate(TYPES):
        t(type_x0 + i * type_dx, top, label, size=12, fill=c["ink2"], anchor="middle")
    t(col_mcp, top, "MCP calls", size=12, fill=c["ink2"], anchor="middle")
    t(col_time, top, "median", size=12, fill=c["ink2"], anchor="end")
    y = top + 16
    grid_top = y - 2
    for key, name, detail in SETUPS:
        d = st[key]
        w = bar_w * d["correct"] / d["runs"]
        t(left - 14, y + 11, name, size=13, weight=600, anchor="end")
        t(left - 14, y + 27, detail, size=11, fill=c["ink2"], anchor="end")
        out.append(f'<path d="{bar(left, y + 3, w, bh)}" fill="{c["series"]["plugin"]}">'
                   f'<title>{escape(f"{name}: {d['correct']} of {d['runs']} correct")}</title></path>')
        t(left + w + 8, y + 20, f"{d['correct']}", size=13, weight=600)
        if d.get("ci"):
            t(left + w + 8, y + 33, f"{d['ci'][0]:.0f}–{d['ci'][1]:.0f}%", size=10, fill=c["ink2"])
        for i, (tkey, _) in enumerate(TYPES):
            got, total = d["by_type"].get(tkey, [0, 0])
            t(type_x0 + i * type_dx, y + 20, f"{got}/{total}", size=13,
              weight=600 if got < total else 400, anchor="middle")
        t(col_mcp, y + 20, "0" if key == "none" else f"{d['mcp_per_run']:.1f}", size=13, anchor="middle")
        t(col_time, y + 20, f"{d['median_s']:.0f} s", size=13, anchor="end")
        y += step
    grid_bottom = y - step + bh + 8
    out[0:0] = [f'<line x1="{left}" y1="{grid_top}" x2="{left}" y2="{grid_bottom}" stroke="{c["axis"]}"/>',
                f'<line x1="{left + bar_w}" y1="{grid_top}" x2="{left + bar_w}" y2="{grid_bottom}" '
                f'stroke="{c["grid"]}" stroke-dasharray="3 3"/>']

    fy = y + 22
    for line in (
        f"Serena found every caller, but it counts lines from 0 and the agent copied the numbers: "
        f"{data['serena_off_by_one']} of {data['serena_fails']} caller answers were one line early.",
        "Semble missed callers behind an aliased import, and the one direct call among 75 calls "
        "of a same-named wrapper.",
        f"Plugin + hook: the agent got past the hook with its MCP_FALLBACK=1 escape in "
        f"{data['hook_fallback_runs']} of {data['hook_runs']} runs.",
        "Found: the right sites, a line number off by 1 still counts. Exact line: callers questions "
        "with every line exact. MCP calls: per run.",
        f"When the agent could choose (4 more setups with the tools available, {data['free_runs']} runs), "
        f"it called them in {data['free_mcp_runs']} runs and got {data['free_correct']} of "
        f"{data['free_runs']} right with grep.",
        "Small grey numbers: 95% interval (Wilson). A script checks every answer against a verified answer "
        "and look-alike decoys. No judge.",
    ):
        t(32, fy, line, size=12, fill=c["ink2"])
        fy += 18
    H = int(fy + 8)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="title desc" font-family="-apple-system, BlinkMacSystemFont, '
            f'&quot;Segoe UI&quot;, Helvetica, Arial, sans-serif">\n'
            f'<title id="title">Right code found per setup when the agent has to use Serena or Semble</title>\n'
            f'<desc id="desc">' + "; ".join(
                f"{name}: {st[k]['correct']} of {st[k]['runs']} found" for k, name, _ in SETUPS)
            + '.</desc>\n'
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{c["surface"]}" '
            f'stroke="{c["border"]}"/>\n')
    return head + "\n".join(out) + "\n</svg>\n"


def main() -> None:
    data = load()
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (OUT / f"nav-{name}.svg").write_text(render(data, theme))
    print(f"wrote {OUT}/nav-light.svg and nav-dark.svg")


if __name__ == "__main__":
    main()
