#!/usr/bin/env python3
"""Writes assets/logo.svg, the iyi-web mark, and holds the drawing of the
wordmark that assets/build/banner.py sets beside it. Strokes and flat colour
only, so nothing needs a font and the mark still reads at 16 px.

The mark is iyi's heart (red, as the language's mascot is) with a globe cut
out of it: iyi, on the web. The wordmark is drawn, not typeset: lower-case,
one weight of stroke, a small heart where each i keeps its dot.

    python3 assets/build/logo.py
"""
import os

RED = "#E2313D"
HEART = "M256 462 C118 358 46 270 46 170 C46 104 98 56 158 56 C204 56 240 84 256 124 C272 84 308 56 354 56 C414 56 466 104 466 170 C466 270 394 358 256 462 Z"
# A heart about 100 wide, centred on its middle, for the dots of the i's.
DOT = "M0 38 C-30 14 -50 -6 -50 -28 C-50 -44 -38 -56 -23 -56 C-11 -56 -3 -49 0 -40 C3 -49 11 -56 23 -56 C38 -56 50 -44 50 -28 C50 -6 30 14 0 38 Z"

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)


def mark_body() -> str:
    return f'''<path d="{HEART}" fill="{RED}"/>
<g fill="none" stroke="#fff" stroke-width="15" stroke-linecap="round">
  <circle cx="256" cy="246" r="106"/>
  <ellipse cx="256" cy="246" rx="46" ry="106"/>
  <path d="M150 246 H362"/>
  <path d="M170 184 H342 M170 308 H342"/>
</g>'''


def mark() -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512" role="img" aria-label="iyi-web: a red heart with a globe in it">
<title>iyi-web</title>
{mark_body()}
</svg>
'''


def wordmark_body(ink: str) -> str:
    """"iyi-web" drawn in a box about 610 wide and 230 tall: x-height 100,
    baseline at y = 140, the tail of the y reaching 210, the b's stem 10 above
    the top."""
    # i y i - w e b, each a few strokes, left edge at the given x.
    glyphs = []

    def g(x, body):
        glyphs.append(f'<g transform="translate({x} 0)">{body}</g>')

    g(12, '<path d="M0 40 V140"/>')                                   # i
    g(58, '<path d="M0 40 L44 140"/><path d="M88 40 L13 210"/>')      # y
    g(176, '<path d="M0 40 V140"/>')                                  # i
    g(212, '<path d="M0 100 H40"/>')                                  # -
    g(268, '<path d="M0 40 L24 140 L48 60 L72 140 L96 40"/>')         # w
    g(388, '<path d="M0 90 H88"/><path d="M88 90 A44 50 0 1 0 76 128"/>')  # e
    g(500, '<path d="M2 -10 V140"/><ellipse cx="46" cy="90" rx="44" ry="50"/>')  # b
    ink_glyphs = f'<g fill="none" stroke="{ink}" stroke-width="24" stroke-linecap="round" stroke-linejoin="round">{"".join(glyphs)}</g>'
    # The hearts sit where the dots of the two i's go.
    dots = "".join(
        f'<path d="{DOT}" transform="translate({x} 2) scale(0.46)" fill="{RED}"/>' for x in (12, 176)
    )
    return ink_glyphs + dots


def write(name: str, text: str) -> None:
    with open(os.path.join(OUT, name), "w") as f:
        f.write(text)


if __name__ == "__main__":
    write("logo.svg", mark())
