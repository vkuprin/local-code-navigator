"""Draw the README chart from the result files, so every number on it is traceable.

Reads evals/results/sitespy-sonnet-6cases.json (August) and
evals/results/2026-12-v2/summary.json and runs.jsonl (December). Writes
docs/eval-light.svg and docs/eval-dark.svg.

Usage: python3 bench/chart.py
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"

ARMS = ("plugin", "stock", "baseline")
NAMES = {"plugin": "my plugin", "stock": "Serena defaults", "baseline": "no MCP"}
LEGEND = {
    "plugin": "my plugin: Serena + Semble + my routing guidance",
    "stock": "Serena defaults: Serena + Semble, Serena's own guidance",
    "baseline": "no MCP servers: Claude Code's own tools only",
}

# Validated with the dataviz skill's validate_palette.js: first three categorical
# slots, all-pairs, both modes. Light-mode orange and aqua sit under 3:1 on white, so
# every bar carries a visible label.
THEMES = {
    "light": {"surface": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e7e7e7",
              "axis": "#c2c2c2", "border": "rgba(11,11,11,0.10)",
              "series": {"plugin": "#257de0", "stock": "#f47230", "baseline": "#00b894"}},
    "dark": {"surface": "#191919", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#303030",
             "axis": "#474747", "border": "rgba(255,255,255,0.10)",
             "series": {"plugin": "#338ced", "stock": "#e76624", "baseline": "#00a888"}},
}


def load() -> dict:
    v1 = json.loads((ROOT / "evals/results/sitespy-sonnet-6cases.json").read_text())["results"]
    v2 = json.loads((ROOT / "evals/results/2026-12-v2/summary.json").read_text())["sitespy"]
    v2_runs = [json.loads(line) for line in (ROOT / "evals/results/2026-12-v2/runs.jsonl").open()]
    data: dict = {"aug": {}, "dec": {}}
    for arm in ARMS:
        rows = [r for r in v1 if r["arm"] == arm]
        data["aug"][arm] = {
            "mean": sum(r["tokens_in"] for r in rows) / len(rows),
            "total": sum(r["tokens_in"] for r in rows),
            "correct": sum(bool(r["evidence"]) for r in rows),
            "runs": len(rows),
        }
        s = v2[arm]
        data["dec"][arm] = {"mean": s["tokens_in_mean"], "total": s["tokens_in_total"],
                            "correct": s["correct"], "runs": s["runs"]}
    for period in ("aug", "dec"):
        base = data[period]["baseline"]["total"]
        for arm in ARMS:
            data[period][arm]["ratio"] = data[period][arm]["total"] / base
    plugin_main = [r for r in v2_runs if r["arm"] == "plugin" and r["suite"] == "sitespy"]
    data["dec_mcp_used"] = sum(any(t.startswith("mcp__") for t in r["tools"]) for r in plugin_main)
    data["dec_plugin_runs"] = len(plugin_main)
    return data


def bar(x: float, y: float, w: float, h: float, r: float = 4) -> str:
    """Bar anchored square on the baseline, rounded at the data end."""
    r = min(r, w / 2, h / 2)
    return (f"M{x:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} "
            f"V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x:.1f} Z")


def render(data: dict, theme: dict) -> str:
    W = 900
    left, right_col = 168, 760          # plot spans left..right_col, correct column after it
    plot_w = right_col - left - 96      # room for the value label after the longest bar
    xmax = 60000
    sx = lambda v: left + v / xmax * plot_w  # noqa: E731
    bh, step = 22, 34
    c = theme
    out: list[str] = []
    t = lambda x, y, s, size=13, fill=None, weight=400, anchor="start": out.append(  # noqa: E731
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill or c["ink"]}" '
        f'text-anchor="{anchor}">{escape(s)}</text>')

    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="__H__" rx="12" fill="{c["surface"]}" '
               f'stroke="{c["border"]}"/>')
    aug, dec = data["aug"], data["dec"]
    t(32, 44, f"Same plugin, same questions: {aug['plugin']['ratio']:.1f}x the input tokens in August, "
              f"{dec['plugin']['ratio']:.2f}x in December", size=18, weight=600)
    t(32, 68, "Mean input tokens per run. 6 code-navigation questions x 3 runs = 18 runs per bar, "
              "on the same real Python codebase (about 330 files).", size=13, fill=c["ink2"])

    # Legend: always present for 3 series, and it says what each arm is.
    lx, ly = 32, 98
    for arm in ARMS:
        out.append(f'<rect x="{lx}" y="{ly - 10}" width="12" height="12" rx="3" fill="{c["series"][arm]}"/>')
        t(lx + 18, ly, LEGEND[arm], size=12, fill=c["ink2"])
        ly += 20

    blocks = [
        ("aug", "August 2026", "custom harness, claude -p --bare, model alias sonnet, Serena 1.7.0, Semble 0.5.5"),
        ("dec", "December 2026", "Harbor 0.28.0, Claude Code 2.1.337, claude-sonnet-5-5, Serena 2.1.0, Semble 0.9.0"),
    ]
    top = 176
    spans: list[tuple[float, float]] = []
    for key, label, detail in blocks:
        t(32, top + 16, label, size=14, weight=600)
        t(left, top + 16, detail, size=12, fill=c["ink2"])
        if key == "aug":
            t(W - 32, top + 16, "correct", size=12, fill=c["ink2"], anchor="end")
        y = top + 32
        block_top = y - 6
        for arm in ARMS:
            d = data[key][arm]
            w = sx(d["mean"]) - left
            t(left - 12, y + bh / 2 + 4.5, NAMES[arm], size=13, anchor="end")
            out.append(f'<path d="{bar(left, y, w, bh)}" fill="{c["series"][arm]}">'
                       f'<title>{escape(f"{label}, {NAMES[arm]}: {d['mean']:,.0f} input tokens per run, "
                                        f"{d['correct']} of {d['runs']} correct")}</title></path>')
            value = f"{d['mean']:,.0f}"
            if arm != "baseline":
                ratio = f"{d['ratio']:.1f}x" if key == "aug" else f"{d['ratio']:.2f}x"
                value += f" · {ratio}"
            t(left + w + 8, y + bh / 2 + 4.5, value, size=13, weight=600 if arm == "plugin" else 400)
            t(W - 32, y + bh / 2 + 4.5, f"{d['correct']} of {d['runs']}", size=13, anchor="end",
              weight=600 if d["correct"] < d["runs"] else 400)
            y += step
        spans.append((block_top, y - step + bh + 6))
        top = y + 22
    plot_bottom = top - 22

    # Recessive grid and axis, drawn under the bars, only across the bar rows so no line
    # runs through a block header.
    grid = []
    for v in range(0, xmax + 1, 20000):
        x = sx(v)
        stroke = c["axis"] if v == 0 else c["grid"]
        for y1, y2 in spans:
            grid.append(f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
                        f'stroke="{stroke}" stroke-width="1"/>')
        grid.append(f'<text x="{x:.1f}" y="{plot_bottom + 18}" font-size="12" fill="{c["ink2"]}" '
                    f'text-anchor="middle">{v // 1000}k</text>')
    grid.append(f'<text x="{sx(xmax / 2):.1f}" y="{plot_bottom + 36}" font-size="12" fill="{c["ink2"]}" '
                f'text-anchor="middle">input tokens per run</text>')
    out[1:1] = grid

    fy = plot_bottom + 66
    for line in (
        "Ratio = total input tokens against no MCP. Input tokens = input + cache read + cache write, "
        "summed over every model request in a run.",
        "What changed is Claude Code, not the plugin: it now loads MCP tool schemas only when a tool is "
        "about to be used, and the August",
        f"baseline ran with --bare, a minimal system prompt. In December the agent called MCP tools in "
        f"{data['dec_mcp_used']} of {data['dec_plugin_runs']} plugin runs.",
        "August 16 of 18: two answers gave line 925 for a call on line 926, because Serena counts "
        "lines from 0. December: the agent fixed it both times.",
    ):
        t(32, fy, line, size=12, fill=c["ink2"])
        fy += 18
    H = int(fy + 10)
    out[0] = out[0].replace('height="__H__"', f'height="{H - 1}"')

    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="title desc" font-family="-apple-system, BlinkMacSystemFont, '
            f'&quot;Segoe UI&quot;, Helvetica, Arial, sans-serif">\n'
            f'<title id="title">Input tokens per run, August vs December</title>\n'
            f'<desc id="desc">August: my plugin {aug["plugin"]["mean"]:,.0f}, Serena defaults '
            f'{aug["stock"]["mean"]:,.0f}, no MCP {aug["baseline"]["mean"]:,.0f}. December: my plugin '
            f'{dec["plugin"]["mean"]:,.0f}, Serena defaults {dec["stock"]["mean"]:,.0f}, no MCP '
            f'{dec["baseline"]["mean"]:,.0f}.</desc>\n{body}\n</svg>\n')


def main() -> None:
    data = load()
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (OUT / f"eval-{name}.svg").write_text(render(data, theme))
    print(f"wrote {OUT}/eval-light.svg and eval-dark.svg")


if __name__ == "__main__":
    main()
