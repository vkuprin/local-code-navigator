"""Shared renderer for the navigation charts: one row per setup, a bar for "right code found"
with its 95% interval, then small columns. The look comes from bench/style.py.
"""

from __future__ import annotations

from html import escape

from style import defs, frame, icon, title_rule


def render(spec: dict, theme: dict) -> str:
    W = spec.get("width", 960)
    pad = 44
    bar_x, bar_w, bh, step = 262, spec["bar_w"], 22, 52
    col_x0, col_dx = bar_x + bar_w + 80, spec["col_dx"]
    col_mcp, col_time = W - 112, W - pad
    c = theme
    out: list[str] = []

    def t(x, y, s, size: float = 13, fill=None, weight=400, anchor="start", cls="", italic=False):
        style = ' font-style="italic"' if italic else ""
        klass = f' class="{cls}"' if cls else ""
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}"{style}{klass} '
                   f'fill="{fill or c["ink"]}" text-anchor="{anchor}">{escape(s)}</text>')

    t(pad, 62, spec["title"], size=23, weight=600, cls="display")
    y = 90
    for line in spec["subtitle"]:
        t(pad, y, line, size=15, fill=c["ink2"])
        y += 20
    rule_y = y + 2
    body: list[str] = [title_rule(pad, W - pad, rule_y, c)]

    head_y = rule_y + 32
    t(bar_x, head_y, spec["value_label"], size=13, fill=c["ink2"], italic=True)
    for i, label in enumerate(spec["columns"]):
        t(col_x0 + i * col_dx, head_y, label, size=13, fill=c["ink2"], anchor="middle", italic=True)
    t(col_mcp, head_y, "MCP calls", size=13, fill=c["ink2"], anchor="middle", italic=True)
    t(col_time, head_y, "median", size=13, fill=c["ink2"], anchor="end", italic=True)

    y = head_y + 18
    grid_top = y - 2
    for row in spec["rows"]:
        icons = row["icons"]
        if len(icons) == 1:
            out.append(icon(icons[0], pad + 6, y + 2, 24))
        else:
            out.append(icon(icons[0], pad - 2, y + 2, 22))
            out.append(icon(icons[1], pad + 18, y + 2, 22))
        t(pad + 52, y + 16, row["name"], size=14.5, weight=700, cls="display")
        t(pad + 52, y + 33, row["detail"], size=13, fill=c["ink2"], italic=True)
        w = bar_w * row["value"] / row["of"]
        out.append(f'<rect x="{bar_x}" y="{y + 5}" width="{w:.1f}" height="{bh}" rx="3" fill="{c["accent"]}">'
                   f'<title>{escape(row["name"])}: {row["value"]} of {row["of"]}</title></rect>')
        out.append(f'<rect x="{bar_x}" y="{y + 5}" width="{w:.1f}" height="2" rx="1" fill="#ffffff" fill-opacity="0.18"/>')
        t(bar_x + w + 9, y + 21, str(row["value"]), size=17, weight=700)
        if row.get("ci"):
            t(bar_x + w + 9, y + 36, f"{row['ci'][0]:.0f}–{row['ci'][1]:.0f}%", size=11.5, fill=c["ink2"])
        for i, (cell, weak) in enumerate(zip(row["cells"], row["weak"])):
            t(col_x0 + i * col_dx, y + 21, cell, size=15, anchor="middle",
              weight=700 if weak else 400, fill=c["accent_text"] if weak else c["ink"])
        t(col_mcp, y + 21, row["mcp"], size=15, anchor="middle")
        t(col_time, y + 21, row["time"], size=15, anchor="end")
        y += step
    grid_bottom = y - step + bh + 12
    body.append(f'<line x1="{bar_x}" y1="{grid_top}" x2="{bar_x}" y2="{grid_bottom}" stroke="{c["axis"]}"/>')
    body.append(f'<line x1="{bar_x + bar_w}" y1="{grid_top}" x2="{bar_x + bar_w}" y2="{grid_bottom}" '
                f'stroke="{c["axis"]}" stroke-dasharray="2 4"/>')

    fy = y + 20
    for line in spec["footer"]:
        t(pad, fy, line, size=13.5, fill=c["ink2"])
        fy += 19
    H = int(fy + 22)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="title desc">\n<title id="title">{escape(spec["title"])}</title>\n'
            f'<desc id="desc">{escape(spec["desc"])}</desc>\n{defs(theme)}\n{frame(W, H, theme)}\n')
    return head + "\n".join(body + out) + "\n</svg>\n"
