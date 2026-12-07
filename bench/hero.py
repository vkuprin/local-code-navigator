"""Draw the README banner: grep vs Serena vs Semble, in the look of bench/style.py.

Writes docs/hero-light.svg and docs/hero-dark.svg.

Usage: python3 bench/hero.py
"""

from __future__ import annotations

from pathlib import Path

from style import THEMES, card, defs, frame, icon

OUT = Path(__file__).resolve().parent.parent / "docs"
W, H = 960, 330
TOOLS = [("grep", "grep", "plain text search"), ("serena", "Serena", "symbols and references"),
         ("semble", "Semble", "search by meaning")]


def render(theme: dict) -> str:
    c = theme
    out = [frame(W, H, c)]
    out.append(f'<text x="48" y="58" class="eyebrow" font-size="13" font-weight="600" fill="{c["accent_text"]}">'
               "A measurement  ·  Claude Code  ·  2 codebases</text>")
    out.append(f'<text x="48" y="104" class="display" font-size="44" font-weight="700" fill="{c["ink"]}">'
               "grep vs Serena vs Semble</text>")
    out.append(f'<text x="48" y="138" font-size="17" fill="{c["ink2"]}">'
               "Which one helps a coding agent find the right code? Every run and trace is public.</text>")
    gap, cw, ch, top = 16, (W - 96 - 32) / 3, 120, 172
    for i, (key, name, what) in enumerate(TOOLS):
        x = 48 + i * (cw + gap)
        out.append(card(x, top, cw, ch, c))
        out.append(icon(key, x + 22, top + 26, 56))
        out.append(f'<text x="{x + 96:.1f}" y="{top + 58}" class="display" font-size="24" font-weight="700" '
                   f'fill="{c["ink"]}">{name}</text>')
        out.append(f'<text x="{x + 96:.1f}" y="{top + 84}" font-size="14.5" fill="{c["ink2"]}">{what}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="grep vs Serena vs Semble">\n{defs(c, large=True)}\n' + "\n".join(out) + "\n</svg>\n")


def main() -> None:
    for name, theme in THEMES.items():
        (OUT / f"hero-{name}.svg").write_text(render(theme))
    print(f"wrote {OUT}/hero-light.svg and hero-dark.svg")


if __name__ == "__main__":
    main()
