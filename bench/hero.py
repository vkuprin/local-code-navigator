"""Draw the README banner: three shields, grep vs Serena vs Semble, in the look of bench/style.py.

Writes docs/hero-light.svg and docs/hero-dark.svg.

Usage: python3 bench/hero.py
"""

from __future__ import annotations

from pathlib import Path

from style import THEMES, defs, frame, icon, title_rule

OUT = Path(__file__).resolve().parent.parent / "docs"
W, H = 960, 270
SHIELDS = [("grep", "grep", "plain text search"), ("serena", "Serena", "symbols and references"),
           ("semble", "Semble", "search by meaning")]


def render(theme: dict) -> str:
    c = theme
    out = [frame(W, H, c)]
    size = 74
    centres = [W / 2 - 250, W / 2, W / 2 + 250]
    for (key, name, what), cx in zip(SHIELDS, centres):
        out.append(icon(key, cx - size / 2, 34, size))
        out.append(f'<text x="{cx}" y="{34 + size * 28 / 24 + 30:.0f}" class="display" font-size="26" '
                   f'font-weight="700" fill="{c["ink"]}" text-anchor="middle">{name}</text>')
        out.append(f'<text x="{cx}" y="{34 + size * 28 / 24 + 52:.0f}" font-size="15" font-style="italic" '
                   f'fill="{c["ink2"]}" text-anchor="middle">{what}</text>')
    for cx in (W / 2 - 125, W / 2 + 125):
        out.append(f'<text x="{cx}" y="84" class="display" font-size="22" font-weight="600" '
                   f'fill="{c["accent_text"]}" text-anchor="middle">vs</text>')
    out.append(title_rule(90, W - 90, 218, c))
    out.append(f'<text x="{W / 2}" y="246" font-size="17" fill="{c["ink"]}" text-anchor="middle">'
               "Which one helps a coding agent find the right code? Measured, run by run.</text>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="grep vs Serena vs Semble">\n{defs(c, large=True)}\n' + "\n".join(out) + "\n</svg>\n")


def main() -> None:
    for name, theme in THEMES.items():
        (OUT / f"hero-{name}.svg").write_text(render(theme))
    print(f"wrote {OUT}/hero-light.svg and hero-dark.svg")


if __name__ == "__main__":
    main()
