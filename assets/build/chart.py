#!/usr/bin/env python3
"""Writes assets/benchmark.svg from the Linux table in docs/benchmarks.md
(requests per second, the median of three full runs of bench/compare/run.sh).
The numbers are read from that file, never typed here, so the chart and the
page cannot disagree.

    python3 assets/build/chart.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "assets", "benchmark.svg")

ORDER = ["iyi-web", "Go net/http", "Express", "Kemal", "FastAPI"]
PANELS = ["/plaintext", "/json", "/users/42", "/db"]
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif"


def table():
    text = open(os.path.join(ROOT, "docs", "benchmarks.md")).read()
    start = text.index("### Results on Linux, cores split")
    rows = {}
    for line in text[start:].splitlines():
        m = re.match(r"\|\s*([A-Za-z][\w /.-]*?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*$", line)
        if m and m.group(1) not in rows:
            rows[m.group(1)] = [int(m.group(i)) for i in range(2, 6)]
        if len(rows) == 5:
            break
    assert set(rows) == set(ORDER), rows
    return rows


def short(n: int) -> str:
    return f"{n / 1000:.0f}k" if n >= 100000 else f"{n / 1000:.1f}k"


def build() -> str:
    rows = table()
    width, pw, ph = 940, 430, 214
    height = 2 * ph + 162
    parts = []
    for p, name in enumerate(PANELS):
        x0 = 30 + (p % 2) * (pw + 20)
        y0 = 104 + (p // 2) * ph
        top = max(rows[fw][p] for fw in ORDER)
        parts.append(f'<text x="{x0}" y="{y0}" fill="#e6edf3" font-size="17" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">GET {name}</text>')
        for i, fw in enumerate(ORDER):
            v = rows[fw][p]
            y = y0 + 18 + i * 34
            w = (pw - 190) * v / top
            hot = fw == "iyi-web"
            fill = "url(#hot)" if hot else "#3b4553"
            color = "#ffffff" if hot else "#9aa4b0"
            weight = "700" if hot else "500"
            parts.append(f'<text x="{x0}" y="{y + 17}" fill="{color}" font-size="14" font-weight="{weight}">{fw}</text>')
            parts.append(f'<rect x="{x0 + 100}" y="{y}" width="{w:.1f}" height="22" rx="5" fill="{fill}"/>')
            parts.append(f'<text x="{x0 + 108 + w:.1f}" y="{y + 17}" fill="{color}" font-size="13" font-weight="{weight}">{short(v)}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Requests per second on Linux for iyi-web, Go net/http, Express, Kemal and FastAPI on four endpoints. iyi-web is level with Express and about 90% of Go on the plain endpoints, ahead of Express and behind Go on the database one, and three to four times Kemal and FastAPI.">
<title>Requests per second, iyi-web against Go, Express, Kemal and FastAPI</title>
<defs>
  <linearGradient id="hot" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff5148"/><stop offset="1" stop-color="#ff9a5c"/></linearGradient>
  <clipPath id="card"><rect width="{width}" height="{height}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#card)" font-family="{FONT}">
<rect width="{width}" height="{height}" fill="#0d1117"/>
<text x="30" y="44" fill="#f0f6fc" font-size="24" font-weight="800" letter-spacing="-0.4">Requests per second, same machine, same endpoints</text>
<text x="30" y="68" fill="#9aa4b0" font-size="14">Higher is better. 6 server cores, 64 connections, median of three runs.</text>
{"".join(parts)}
<text x="30" y="{height - 40}" fill="#8b949e" font-size="12.5">Linux 7.0, 12-core VM; oha 1.17; iyi-web on iyi 0.21.0 (measured 2026-11-17). /db is TechEmpower's single query on PostgreSQL 16.</text>
<text x="30" y="{height - 20}" fill="#8b949e" font-size="12.5">Reproduce: bash bench/compare/run.sh. Method and the Windows runs: docs/benchmarks.md.</text>
</g>
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="none" stroke="#30363d"/>
</svg>
'''


if __name__ == "__main__":
    with open(OUT, "w") as f:
        f.write(build())
