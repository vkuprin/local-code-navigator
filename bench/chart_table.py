"""Shared renderer for the navigation charts: one row per setup inside a frosted card, a bar
for "right code found" with its 95% interval, then small columns with status dots. The look
comes from bench/style.py.
"""

from __future__ import annotations

from html import escape

from style import brand, card, defs, frame, hairline, icon, status, title_rule


def render(spec: dict, theme: dict) -> str:
    W = spec.get("width", 1040)
    pad = 48
    c = theme
    out: list[str] = []

    def t(x, y, s, size: float = 13, fill=None, weight=400, anchor="start", cls=""):
        klass = f' class="{cls}"' if cls else ""
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}"{klass} '
                   f'fill="{fill or c["ink"]}" text-anchor="{anchor}">{escape(s)}</text>')

    t(pad, 58, spec["eyebrow"], size=13, weight=600, fill=c["accent_text"], cls="eyebrow")
    t(pad, 98, spec["title"], size=32, weight=700, cls="display")
    y = 130
    for line in spec["subtitle"]:
        t(pad, y, line, size=15, fill=c["ink2"])
        y += 21
    rule_y = y + 4
    out.append(title_rule(pad, W - pad, rule_y, c))

    card_x, card_y, card_w = pad, rule_y + 26, W - 2 * pad
    inner_l, inner_r = card_x + 24, card_x + card_w - 24
    bar_x, bar_w, bh, step = inner_l + 232, spec["bar_w"], 16, 58
    col_x0, col_dx = bar_x + bar_w + 92, spec["col_dx"]
    col_mcp, col_time = inner_r - 84, inner_r

    head_y = card_y + 40
    t(bar_x, head_y, spec["value_label"], size=13, fill=c["ink2"], weight=500)
    for i, label in enumerate(spec["columns"]):
        t(col_x0 + i * col_dx, head_y, label, size=13, fill=c["ink2"], weight=500)
    t(col_mcp, head_y, "MCP calls", size=13, fill=c["ink2"], anchor="end", weight=500)
    t(col_time, head_y, "median", size=13, fill=c["ink2"], anchor="end", weight=500)
    y = head_y + 16
    out.append(hairline(inner_l, inner_r, y, c))

    for n, row in enumerate(spec["rows"]):
        top = y
        mid = top + step / 2
        icons = row["icons"]
        if len(icons) == 1:
            out.append(icon(icons[0], inner_l + 8, mid - 16, 26))
        else:
            out.append(icon(icons[0], inner_l, mid - 15, 24))
            out.append(icon(icons[1], inner_l + 20, mid - 15, 24))
        t(inner_l + 56, mid - 3, row["name"], size=15.5, weight=600)
        t(inner_l + 56, mid + 15, row["detail"], size=12.5, fill=c["ink2"])
        out.append(f'<rect x="{bar_x}" y="{mid - bh / 2 - 4:.1f}" width="{bar_w}" height="{bh}" rx="{bh / 2}" '
                   f'fill="{c["track"]}" fill-opacity="{c["track_opacity"]}"/>')
        w = bar_w * row["value"] / row["of"]
        out.append(f'<rect x="{bar_x}" y="{mid - bh / 2 - 4:.1f}" width="{w:.1f}" height="{bh}" rx="{bh / 2}" '
                   f'fill="{c["accent"]}"><title>{escape(row["name"])}: {row["value"]} of {row["of"]}</title></rect>')
        t(bar_x + bar_w + 12, mid + 2, str(row["value"]), size=18, weight=700, cls="num")
        if row.get("ci"):
            t(bar_x + bar_w + 12, mid + 18, f"{row['ci'][0]:.0f} to {row['ci'][1]:.0f}%", size=11, fill=c["ink2"], cls="num")
        for i, cell in enumerate(row["cells"]):
            got, total = (int(v) for v in cell.split("/"))
            col = status(got, total, c)
            x = col_x0 + i * col_dx
            out.append(f'<circle cx="{x + 3.5}" cy="{mid - 4}" r="3.5" fill="{col}"/>')
            t(x + 13, mid + 1, cell, size=14.5, fill=col, weight=500, cls="num")
        t(col_mcp, mid + 1, row["mcp"], size=14.5, anchor="end", cls="num")
        t(col_time, mid + 1, row["time"], size=14.5, anchor="end", cls="num")
        y = top + step
        if n < len(spec["rows"]) - 1:
            out.append(hairline(inner_l, inner_r, y, c))
    card_h = y - card_y + 14
    body = [card(card_x, card_y, card_w, card_h, c)]

    fy = card_y + card_h + 32
    for line in spec["footer"]:
        t(pad, fy, line, size=13.5, fill=c["ink2"])
        fy += 20
    H = int(fy + 52)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="title desc">\n<title id="title">{escape(spec["title"])}</title>\n'
            f'<desc id="desc">{escape(spec["desc"])}</desc>\n{defs(theme)}\n{frame(W, H, theme)}\n')
    return head + "\n".join(body + out) + "\n" + brand(W, H, c) + "\n</svg>\n"
