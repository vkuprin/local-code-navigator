"""Shared look for the charts and the README banner, in the style of my slide decks
(presentation-kit: Space Grotesk headings, Inter text, a grainy dark canvas with a soft
glow, frosted cards, coloured status dots) with the gold of vkuprin.com instead of violet.

Colors: the token chart's series hues (or, azure, gules) pass the dataviz skill's
validate_palette.js, all pairs, on these canvases: worst colour-blind separation dE 11.8 dark,
8.6 light (target 8). Status colours mark a full score, at least half, and less than half.

Fonts: Space Grotesk and Inter (SIL Open Font License 1.1, docs/fonts/OFL-*.txt), subset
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
        "page": "#100d0a", "ink": "#f5efe4", "ink2": "#b9ad9a", "grid": "#2a231b", "axis": "#4a3f31",
        "hairline": "#ffffff", "hairline_opacity": 0.12,
        "card": "#ffffff", "card_opacity": 0.045, "card_stroke": "#ffffff", "card_stroke_opacity": 0.10,
        "track": "#ffffff", "track_opacity": 0.06,
        "accent": "#c48f2e", "accent_text": "#e6c27a", "glow": "#c08a28", "glow_opacity": 0.30,
        "grain": "1 1 1", "grain_opacity": 0.06,
        "good": "#bcebc4", "warn": "#fde7aa", "bad": "#f6b3c0",
        "tile": "#2a2117", "tile_stroke": "#5a4527",
        "series": {"plugin": "#c48f2e", "stock": "#5c86e0", "baseline": "#d0587a"},
    },
    "light": {
        "page": "#f5efe3", "ink": "#1d1712", "ink2": "#6a5d4c", "grid": "#e4dccb", "axis": "#bfb197",
        "hairline": "#3c280a", "hairline_opacity": 0.14,
        "card": "#ffffff", "card_opacity": 0.6, "card_stroke": "#3c280a", "card_stroke_opacity": 0.10,
        "track": "#3c280a", "track_opacity": 0.07,
        "accent": "#9a6a12", "accent_text": "#8a5d0f", "glow": "#d9a441", "glow_opacity": 0.26,
        "grain": "0 0 0", "grain_opacity": 0.05,
        "good": "#2f6b3a", "warn": "#8a5a00", "bad": "#a8324a",
        "tile": "#efe2c6", "tile_stroke": "#c9ad74",
        "series": {"plugin": "#9a6a12", "stock": "#2266b5", "baseline": "#c2386a"},
    },
}

DISPLAY = "'LCN Space Grotesk', 'Space Grotesk', 'Inter', system-ui, sans-serif"
BODY = "'LCN Inter', 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif"


def _font(name: str, file: str) -> str:
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{name}';font-weight:300 800;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")


def defs(theme: dict, large: bool = False) -> str:
    """<defs> with fonts, text classes, the glow, the grain and the icons.

    `large` embeds the 256 px logos (the banner) instead of the 96 px ones (the charts).
    """
    css = (_font("LCN Space Grotesk", "space-grotesk-subset.woff2") + _font("LCN Inter", "inter-subset.woff2")
           + f"text{{font-family:{BODY};}}.num{{font-variant-numeric:tabular-nums;}}"
           + f".display{{font-family:{DISPLAY};letter-spacing:-0.01em;}}"
           + f".eyebrow{{font-family:{DISPLAY};letter-spacing:0.08em;text-transform:uppercase;}}")
    c = theme
    glow = (f'<radialGradient id="glow" cx="88%" cy="0%" r="75%">'
            f'<stop offset="0" stop-color="{c["glow"]}" stop-opacity="{c["glow_opacity"]}"/>'
            f'<stop offset="1" stop-color="{c["glow"]}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="glow2" cx="0%" cy="100%" r="60%">'
            f'<stop offset="0" stop-color="{c["glow"]}" stop-opacity="{c["glow_opacity"] / 3:.3f}"/>'
            f'<stop offset="1" stop-color="{c["glow"]}" stop-opacity="0"/></radialGradient>')
    r, g, b = c["grain"].split()
    grain = ('<filter id="grain" x="0" y="0" width="100%" height="100%">'
             '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
             f'<feColorMatrix values="0 0 0 0 {r} 0 0 0 0 {g} 0 0 0 0 {b} 0 0 0 {c["grain_opacity"] * 4:.2f} -{c["grain_opacity"] * 1.5:.2f}"/>'
             '</filter>')
    return f"<defs><style>{css}</style>{glow}{grain}{icon_symbols(theme, large)}</defs>"


# grep has no official logo, so it gets an app-style tile with a magnifying glass.
GREP_GLYPH = ('<circle cx="10.8" cy="13" r="4.6" fill="none" stroke-width="1.9"/>'
              '<line x1="14.2" y1="16.4" x2="18" y2="20.2" stroke-width="2.2" stroke-linecap="round"/>')
# Serena and Semble use their official logos, resized copies in docs/logos (see NOTICE.md).
LOGO_FILES = {"serena": "serena-icon-{size}.png", "semble": "semble-logo-{size}.png"}


def icon_symbols(theme: dict, large: bool = False) -> str:
    size = 256 if large else 96
    out = [f'<symbol id="icon-grep" viewBox="0 0 24 28">'
           f'<rect x="1.5" y="3.5" width="21" height="21" rx="5.5" fill="{theme["tile"]}" '
           f'stroke="{theme["tile_stroke"]}" stroke-width="1"/>'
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
    """The canvas: page colour, a soft gold glow from the top right, and fine grain."""
    w, h = width, height
    return (f'<rect width="{w}" height="{h}" rx="14" fill="{theme["page"]}"/>'
            f'<rect width="{w}" height="{h}" rx="14" fill="url(#glow)"/>'
            f'<rect width="{w}" height="{h}" rx="14" fill="url(#glow2)"/>'
            f'<rect width="{w}" height="{h}" rx="14" filter="url(#grain)"/>')


def card(x: float, y: float, w: float, h: float, theme: dict, r: float = 16) -> str:
    """A frosted panel, as in the decks."""
    c = theme
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{c["card"]}" '
            f'fill-opacity="{c["card_opacity"]}" stroke="{c["card_stroke"]}" stroke-opacity="{c["card_stroke_opacity"]}"/>')


def title_rule(x1: float, x2: float, y: float, theme: dict) -> str:
    """A hairline under the title."""
    return (f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{theme["hairline"]}" '
            f'stroke-opacity="{theme["hairline_opacity"]}"/>')


def hairline(x1: float, x2: float, y: float, theme: dict, opacity: float | None = None) -> str:
    op = opacity if opacity is not None else theme["hairline_opacity"] * 0.7
    return f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{theme["hairline"]}" stroke-opacity="{op:.3f}"/>'


def brand(width: int, height: int, theme: dict, right: str = "github.com/vkuprin/grep-vs-serena-vs-semble") -> str:
    """Footer line: my site on the left, the repository on the right, like the decks' logo and page number."""
    y = height - 26
    return (f'<text x="48" y="{y}" class="display" font-size="14" font-weight="600" fill="{theme["ink2"]}">vkuprin.com</text>'
            f'<text x="{width - 48}" y="{y}" font-size="12.5" fill="{theme["ink2"]}" text-anchor="end">{right}</text>')


def status(got: int, total: int, theme: dict) -> str:
    """Colour for a score: all of it, at least half, or less than half."""
    if total and got == total:
        return theme["good"]
    return theme["warn"] if total and got * 2 >= total else theme["bad"]
