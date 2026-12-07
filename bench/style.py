"""Shared look for the charts and the README banner: the palette, fonts and ornaments of
vkuprin.com (dark keep and parchment), the grep shield, and the official Serena and Semble logos.

Colors: the series hues are heraldic tinctures, or (gold), azure and gules, checked with
the dataviz skill's validate_palette.js, all pairs, on these surfaces: worst colour-blind
separation dE 11.1 dark, 9.0 light (target 8). Single-series charts use or only.

Fonts: Cinzel and EB Garamond (SIL Open Font License 1.1, docs/fonts/OFL-*.txt), subset
and embedded as data URIs, because GitHub shows an SVG as an image and loads no outside
fonts.
"""

from __future__ import annotations

import base64
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "docs" / "fonts"
LOGOS = Path(__file__).resolve().parent.parent / "docs" / "logos"

THEMES = {
    "dark": {
        "page": "#110e0b", "surface": "#1a1511", "surface2": "#241d16", "frame": "#3b2f24",
        "rule": "#c39a4a", "ink": "#ece2cd", "ink2": "#ab9d87", "grid": "#2e251c", "axis": "#5a4a38",
        "accent": "#c08a28", "accent_text": "#e0bb6c", "border": "#3b2f24",
        "series": {"plugin": "#c08a28", "stock": "#5c86e0", "baseline": "#d0587a"},
        "texture": False,
    },
    "light": {
        "page": "#eadfc4", "surface": "#f4ebd4", "surface2": "#e0d3b3", "frame": "#b9a577",
        "rule": "#8f6418", "ink": "#2a2017", "ink2": "#5c4f3d", "grid": "#ddd0ad", "axis": "#a8956a",
        "accent": "#8a5d0f", "accent_text": "#6f4c0e", "border": "#b9a577",
        "series": {"plugin": "#8a5d0f", "stock": "#2266b5", "baseline": "#c2386a"},
        "texture": True,
    },
}

DISPLAY = "'LCN Cinzel', 'Cinzel', Georgia, serif"
BODY = "'LCN Garamond', 'EB Garamond', Georgia, 'Times New Roman', serif"


def _font(name: str, file: str) -> str:
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{name}';font-weight:400 900;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")


def defs(theme: dict, large: bool = False) -> str:
    """<defs> with fonts, text classes, the parchment texture and the icons.

    `large` embeds the 256 px logos (the banner) instead of the 96 px ones (the charts).
    """
    css = (_font("LCN Cinzel", "cinzel-subset.woff2") + _font("LCN Garamond", "eb-garamond-subset.woff2")
           + f"text{{font-family:{BODY};font-variant-numeric:lining-nums tabular-nums;}}"
           + f".display{{font-family:{DISPLAY};letter-spacing:0.02em;}}")
    texture = ""
    if theme["texture"]:
        texture = ('<filter id="parchment" x="0" y="0" width="100%" height="100%">'
                   '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
                   '<feColorMatrix values="0 0 0 0 .36 0 0 0 0 .26 0 0 0 0 .12 0 0 0 .1 0"/></filter>')
    return f"<defs><style>{css}</style>{texture}{icon_symbols(theme, large)}</defs>"


SHIELD = "M2 2 H22 V12 C22 19.5 16.5 24.5 12 26.5 C7.5 24.5 2 19.5 2 12 Z"
# grep has no official logo, so it gets a shield with a magnifying glass drawn here.
GREP_GLYPH = ('<circle cx="10.6" cy="11" r="4.4" fill="none" stroke-width="1.8"/>'
              '<line x1="13.8" y1="14.3" x2="17.6" y2="18.2" stroke-width="2.2" stroke-linecap="round"/>')
# Serena and Semble use their official logos, resized copies in docs/logos (see NOTICE.md).
LOGO_FILES = {"serena": "serena-icon-{size}.png", "semble": "semble-logo-{size}.png"}


def icon_symbols(theme: dict, large: bool = False) -> str:
    size = 256 if large else 96
    out = [f'<symbol id="icon-grep" viewBox="0 0 24 28">'
           f'<path d="{SHIELD}" fill="{theme["surface2"]}" stroke="{theme["rule"]}" stroke-width="1.3"/>'
           f'<g fill="{theme["accent_text"]}" stroke="{theme["accent_text"]}">{GREP_GLYPH}</g></symbol>']
    for key, pattern in LOGO_FILES.items():
        data = base64.b64encode((LOGOS / pattern.format(size=size)).read_bytes()).decode()
        out.append(f'<symbol id="icon-{key}" viewBox="0 0 24 28">'
                   f'<image href="data:image/png;base64,{data}" x="0" y="2" width="24" height="24" '
                   f'preserveAspectRatio="xMidYMid meet"/></symbol>')
    return "".join(out)


def icon(key: str, x: float, y: float, size: float = 22) -> str:
    return f'<use href="#icon-{key}" x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size * 28 / 24:.1f}"/>'


def frame(width: int, height: int, theme: dict) -> str:
    """The card: surface, parchment texture in light mode, a gold double rule, corner studs."""
    w, h = width, height
    parts = [f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{theme["surface"]}" '
             f'stroke="{theme["border"]}"/>']
    if theme["texture"]:
        parts.append(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="10" filter="url(#parchment)"/>')
    parts.append(f'<rect x="9" y="9" width="{w - 18}" height="{h - 18}" rx="5" fill="none" '
                 f'stroke="{theme["rule"]}" stroke-opacity="0.55"/>')
    parts.append(f'<rect x="13" y="13" width="{w - 26}" height="{h - 26}" rx="3" fill="none" '
                 f'stroke="{theme["rule"]}" stroke-opacity="0.25"/>')
    for cx, cy in ((9, 9), (w - 9, 9), (9, h - 9), (w - 9, h - 9)):
        parts.append(f'<path d="M{cx} {cy - 4} L{cx + 4} {cy} L{cx} {cy + 4} L{cx - 4} {cy} Z" '
                     f'fill="{theme["rule"]}"/>')
    return "".join(parts)


def title_rule(x1: float, x2: float, y: float, theme: dict) -> str:
    """A thin gold rule with a diamond in the middle, under a title."""
    mid = (x1 + x2) / 2
    return (f'<line x1="{x1}" y1="{y}" x2="{mid - 8}" y2="{y}" stroke="{theme["rule"]}" stroke-opacity="0.6"/>'
            f'<path d="M{mid} {y - 3.5} L{mid + 3.5} {y} L{mid} {y + 3.5} L{mid - 3.5} {y} Z" fill="{theme["rule"]}"/>'
            f'<line x1="{mid + 8}" y1="{y}" x2="{x2}" y2="{y}" stroke="{theme["rule"]}" stroke-opacity="0.6"/>')
