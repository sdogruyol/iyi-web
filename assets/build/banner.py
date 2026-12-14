#!/usr/bin/env python3
"""Writes assets/banner.svg (the README header) and assets/social-preview.svg
(the 1280 x 640 card GitHub shows when the repository is shared).

    python3 assets/build/banner.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import logo  # noqa: E402

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif"


def card(width: int, height: int, mark_y: int, word_y: int, scale: float, text_y: int, label: str, radius: int = 22) -> str:
    grid = "".join(
        f'<line x1="{x}" y1="0" x2="{x}" y2="{height}"/>' for x in range(0, width + 1, 80)
    ) + "".join(f'<line x1="0" y1="{y}" x2="{width}" y2="{y}"/>' for y in range(0, height + 1, 80))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{label}">
<title>{label}</title>
<defs>
  <radialGradient id="glow" cx="0.17" cy="0.5" r="0.62">
    <stop offset="0" stop-color="#ff4d57" stop-opacity="0.40"/><stop offset="0.55" stop-color="#c0183f" stop-opacity="0.10"/><stop offset="1" stop-color="#0d1117" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="hl" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#ff7a78"/><stop offset="1" stop-color="#ffb35c"/>
  </linearGradient>
  <clipPath id="clip"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>
</defs>
<g clip-path="url(#clip)">
<rect width="{width}" height="{height}" fill="#0d1117"/>
<rect width="{width}" height="{height}" fill="url(#glow)"/>
<g stroke="#171d26" stroke-width="1">{grid}</g>
<g transform="translate(64 {mark_y}) scale(0.5)">{logo.mark_body()}</g>
<g transform="translate(370 {word_y}) scale({scale})">{logo.wordmark_body("#ffffff")}</g>
<g font-family="{FONT}">
  <text x="372" y="{text_y}" fill="#f0f6fc" font-size="40" font-weight="800" letter-spacing="-0.8">Data races are <tspan fill="url(#hl)">compile errors.</tspan></text>
  <text x="374" y="{text_y + 46}" fill="#9aa4b0" font-size="22">Typed routes  ·  OpenAPI 3.1  ·  HTTP/2 + TLS  ·  every core  ·  one native binary</text>
</g>
</g>
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="{radius}" fill="none" stroke="#2a3340"/>
</svg>
'''


def write(name: str, text: str) -> None:
    with open(os.path.join(os.path.dirname(HERE), name), "w") as f:
        f.write(text)


if __name__ == "__main__":
    write("banner.svg", card(1280, 440, 100, 76, 1.0, 374, "iyi-web: data races are compile errors"))
    write("social-preview.svg", card(1280, 640, 190, 150, 1.12, 478, "iyi-web: data races are compile errors", 0))
