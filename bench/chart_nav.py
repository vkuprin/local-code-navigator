"""Draw the navigation chart from evals/results/2026-12-nav/, so every number is traceable.

Writes docs/nav-light.svg and docs/nav-dark.svg.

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
    ("both-rule", "my plugin", "Serena + Semble + routing rule"),
    ("both", "both", "Serena + Semble"),
    ("serena", "Serena only", "symbols and references"),
    ("semble", "Semble only", "search by meaning"),
    ("none", "none", "Claude Code's own tools"),
]


def load() -> dict:
    summary = json.loads((RESULTS / "summary.json").read_text())
    rows = [json.loads(line) for line in (RESULTS / "runs.jsonl").open()]
    data = {}
    for key, *_ in SETUPS:
        s = summary["setups"][key]
        rs = [r for r in rows if r["setup"] == key]
        data[key] = {
            "correct": s["correct"], "runs": s["runs"],
            "mcp_runs": sum(r["serena_calls"] + r["semble_calls"] > 0 for r in rs),
            "median_s": statistics.median((r["duration_ms"] or 0) / 1000 for r in rs),
            "calls": s["calls_mean"],
        }
    data["_cases"] = len({r["case"] for r in rows})
    data["_types"] = {t: len({r["case"] for r in rows if r["type"] == t}) for t in summary["types"]}
    return data


def render(data: dict, c: dict) -> str:
    W = 900
    left, bar_w, bh, step = 220, 360, 24, 44
    out: list[str] = []

    def t(x, y, s, size=13, fill=None, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill or c["ink"]}" text-anchor="{anchor}">{escape(s)}</text>')

    runs = data["both"]["runs"]
    types = data["_types"]
    t(32, 44, "Hard navigation questions on a 4,378-file codebase: every setup found everything,",
      size=18, weight=600)
    t(32, 68, "and the agent never called Serena or Semble", size=18, weight=600)
    t(32, 94, f"{data['_cases']} questions x 3 runs = {runs} runs per setup. Saleor, pinned commit. "
              "Claude Code 2.1.337, claude-sonnet-5-5.", size=13, fill=c["ink2"])
    t(32, 114, f"{types.get('discovery', 0)} find code from a description, {types.get('references', 0)} "
               f"every real caller, {types.get('chain', 0)} call chains across files, "
               f"{types.get('impact', 0)} what breaks on a change.", size=13, fill=c["ink2"])

    top = 156
    col_mcp, col_time = left + bar_w + 125, W - 32
    t(left, top, f"correct answers, of {runs}", size=12, fill=c["ink2"])
    t(col_mcp, top, "used Serena or Semble", size=12, fill=c["ink2"], anchor="middle")
    t(col_time, top, "median time", size=12, fill=c["ink2"], anchor="end")
    y = top + 18
    grid_top = y - 4
    for key, name, detail in SETUPS:
        d = data[key]
        w = bar_w * d["correct"] / d["runs"]
        t(left - 14, y + 10, name, size=13, weight=600, anchor="end")
        t(left - 14, y + 26, detail, size=11, fill=c["ink2"], anchor="end")
        out.append(f'<path d="{bar(left, y + 2, w, bh)}" fill="{c["series"]["plugin"]}">'
                   f'<title>{escape(f"{name}: {d['correct']} of {d['runs']} correct")}</title></path>')
        t(left + w + 10, y + 19, f"{d['correct']} of {d['runs']}", size=13, weight=600)
        mcp = "n/a" if key == "none" else f"{d['mcp_runs']} of {d['runs']}"
        t(col_mcp, y + 19, mcp, size=13, anchor="middle")
        t(col_time, y + 19, f"{d['median_s']:.1f} s", size=13, anchor="end")
        y += step
    grid_bottom = y - step + bh + 6
    grid = [f'<line x1="{left}" y1="{grid_top}" x2="{left}" y2="{grid_bottom}" stroke="{c["axis"]}"/>',
            f'<line x1="{left + bar_w}" y1="{grid_top}" x2="{left + bar_w}" y2="{grid_bottom}" '
            f'stroke="{c["grid"]}" stroke-dasharray="3 3"/>']
    out[0:0] = grid

    fy = y + 24
    for line in (
        "Every answer ends with a line the script checks against a verified answer and look-alike decoys. No judge.",
        "Questions the model answered right with no tools at all were dropped before the runs (3 of 21).",
        "Typical run: 2 or 3 grep commands, then the answer. The agent never loaded a single MCP tool schema,",
        "also in the setup whose rule tells it to use Semble for questions like these.",
    ):
        t(32, fy, line, size=12, fill=c["ink2"])
        fy += 18
    H = int(fy + 10)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="title desc" font-family="-apple-system, BlinkMacSystemFont, '
            f'&quot;Segoe UI&quot;, Helvetica, Arial, sans-serif">\n'
            f'<title id="title">Correct answers per setup on hard navigation questions</title>\n'
            f'<desc id="desc">' + "; ".join(
                f"{name}: {data[k]['correct']} of {data[k]['runs']} correct" for k, name, _ in SETUPS)
            + '. No run called Serena or Semble.</desc>\n'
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
