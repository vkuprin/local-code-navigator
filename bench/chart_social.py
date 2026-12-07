"""A chart for X and LinkedIn: one finding as the title, 3 bars sorted best to worst, big
numbers on the bars, grep in gold and the rest in grey. Details stay in the README charts.

Writes docs/social-light.svg and docs/social-dark.svg (1200 x 675, 16:9).

Usage: python3 bench/chart_social.py
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from chart_ts import load
from style import THEMES, brand, defs, frame, icon

OUT = Path(__file__).resolve().parent.parent / "docs"
W, H = 1200, 675
ROWS = [("none", "grep", "grep", None), ("serena-forced", "Serena", "serena", "points 1 line off"),
        ("semble-forced", "Semble", "semble", None)]
GREY = {"dark": "#4a4239", "light": "#d9cfbd"}


def render(data: dict, name: str, c: dict) -> str:
    st = data["setups"]
    rows = sorted(ROWS, key=lambda r: -st[r[0]]["correct"])
    total = st["none"]["runs"]
    out = [frame(W, H, c)]

    def t(x, y, s, size, fill=None, weight=400, anchor="start", cls=""):
        klass = f' class="{cls}"' if cls else ""
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}"{klass} '
                   f'fill="{fill or c["ink"]}" text-anchor="{anchor}">{escape(s)}</text>')

    pad = 64
    t(pad, 84, f"TypeScript  ·  {data['cases']} questions built to trip up grep  ·  Claude Code", 15, c["accent_text"], 600, cls="eyebrow")
    t(pad, 142, "Plain grep finds code as well as Serena,", 46, weight=700, cls="display")
    t(pad, 196, "and faster.", 46, weight=700, cls="display")
    t(pad, 240, f"Right code found, out of {total} answers", 20, c["ink2"])

    label_w, time_w = 270, 150
    bar_x, bar_max, bh, step, top = pad + label_w, W - 2 * pad - label_w - time_w, 66, 104, 286
    for i, (key, label, ic, note) in enumerate(rows):
        d = st[key]
        y = top + i * step
        mid = y + bh / 2
        out.append(icon(ic, pad, mid - 25, 44))
        t(pad + 62, mid + (0 if note else 10), label, 30, weight=600, cls="display")
        if note:
            t(pad + 62, mid + 30, note, 19, c["warn"], 500)
        main = key == "none"
        fill = c["accent"] if main else GREY[name]
        w = bar_max * d["correct"] / total
        out.append(f'<rect x="{bar_x}" y="{y}" width="{w:.1f}" height="{bh}" rx="12" fill="{fill}"/>')
        num_fill = c["page"] if main else c["ink"]
        t(bar_x + w - 20, mid + 14, f"{d['correct']}", 40, num_fill, 700, "end", "num")
        t(W - pad, mid + 8, f"{d['median_s']:.0f} s", 30, c["accent_text"] if main else c["ink"], 600, "end", "num")
        t(W - pad, mid + 34, "per question", 16, c["ink2"], 400, "end")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="Plain grep finds code as well as Serena, and faster. Right code found out of {total}: '
            + ", ".join(f"{lbl} {st[k]['correct']} in a median {st[k]['median_s']:.0f} s" for k, lbl, _, _ in rows)
            + f'.">\n{defs(c)}\n' + "\n".join(out) + "\n" + brand(W, H, c).replace('x="48"', f'x="{pad}"').replace(f'x="{W - 48}"', f'x="{W - pad}"') + "\n</svg>\n")


def main() -> None:
    data = load()
    for name, theme in THEMES.items():
        (OUT / f"social-{name}.svg").write_text(render(data, name, theme))
    print(f"wrote {OUT}/social-light.svg and social-dark.svg")


if __name__ == "__main__":
    main()
