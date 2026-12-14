#!/usr/bin/env python3
"""Writes assets/demo.svg: a replay of a real terminal session, in SMIL, so it
animates on GitHub with no script and no external file.

The session is the real thing. The first two steps are the output of
`iyi-web new shop --api` and `iyi test` in the project it wrote; the rest is
`assets/build/demo-session.ansi`, captured with `script` from a built
release binary of that project and `curl` against it (the server's log lines
are what it printed, in the order it printed them). Nothing is typed in that
the session did not print; the commands are shown as typed, and each section
waits for its output.

    python3 assets/build/demo.py
"""
import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "demo.svg")

FONT_SIZE = 13
CHAR = 0.6 * FONT_SIZE          # a monospace cell, in px
LINE = 21
PAD_X = 24
TOP = 62                        # first baseline, under the title bar
WIDTH = 940
LOOP = 24.0                     # seconds

BG, BAR, FG, DIM = "#0d1117", "#161b22", "#c9d1d9", "#8b949e"
PROMPT, KEY, STRING = "#7ee787", "#79c0ff", "#a5d6a7"
GREEN, YELLOW, RED = "#7ee787", "#e3b341", "#ff7b72"

ANSI = {  # (bold, colour) for the codes jq prints
    "1;39": (True, FG), "0;39": (False, FG), "1;34": (True, KEY), "0;32": (False, STRING),
}


def spans(text: str):
    """Plain text or ANSI text as (text, colour, bold) runs."""
    runs, bold, colour = [], False, FG
    for part in re.split(r"(\x1b\[[0-9;]*m)", text):
        if part.startswith("\x1b["):
            code = part[2:-1]
            if code in ("0", ""):
                bold, colour = False, FG
            elif code in ANSI:
                bold, colour = ANSI[code]
        elif part:
            runs.append((part, colour, bold))
    return runs


def strip(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def line_svg(y: int, runs, extra: str = "") -> str:
    n = sum(len(t) for t, _, _ in runs)
    tspans = "".join(
        f'<tspan fill="{c}"{" font-weight=\"700\"" if b else ""}>{html.escape(t)}</tspan>' for t, c, b in runs
    )
    return (
        f'<text x="{PAD_X}" y="{y}" textLength="{n * CHAR:.1f}" lengthAdjust="spacing" xml:space="preserve"{extra}>{tspans}</text>'
    )


class Scene:
    def __init__(self):
        self.y = TOP
        self.parts = []
        self.clips = []
        self.n = 0

    def command(self, text: str, start: float, typing: float) -> None:
        """A typed command line; revealed left to right between start and start + typing."""
        self.n += 1
        cid = f"c{self.n}"
        runs = [("$ ", PROMPT, True), (text, "#ffffff", False)]
        width = (len(text) + 2) * CHAR + 4
        steps = max(6, min(len(text), 28))
        values = ";".join(f"{width * i / steps:.1f}" for i in range(steps + 1))
        times = [0.0] + [(start + typing * i / steps) / LOOP for i in range(steps + 1)]
        times = times[:1] + times[1:]
        # keyTimes: 0 (hidden), then one per step, ending at full width; the value list needs one more entry at t=0.
        values = "0;" + values
        keytimes = ";".join(f"{t:.4f}" for t in times)
        self.clips.append(
            f'<clipPath id="{cid}"><rect x="{PAD_X - 2}" y="{self.y - 15}" width="{width:.1f}" height="{LINE}">'
            f'<animate attributeName="width" calcMode="discrete" values="{values}" keyTimes="{keytimes}" dur="{LOOP}s" begin="0s" repeatCount="indefinite"/>'
            f'</rect></clipPath>'
        )
        self.parts.append(f'<g clip-path="url(#{cid})">{line_svg(self.y, runs)}</g>')
        self.y += LINE

    def output(self, lines, at: float) -> None:
        """Lines that appear together at *at* seconds."""
        body = ""
        for text in lines:
            body += line_svg(self.y, spans(text) if "\x1b" in text else [(text, FG, False)])
            self.y += LINE
        self.parts.append(
            f'<g>{body}<animate attributeName="opacity" calcMode="discrete" values="0;1" keyTimes="0;{at / LOOP:.4f}" dur="{LOOP}s" begin="0s" repeatCount="indefinite"/></g>'
        )

    def gap(self, px: int = 8) -> None:
        self.y += px


def build() -> str:
    session = open(os.path.join(HERE, "demo-session.ansi")).read().splitlines()
    ready = session[0]
    rest = session[-1]
    body = session[1:-1]
    groups, current = [], None
    for ln in body:
        if ln.startswith("$ "):
            current = [ln]
            groups.append(current)
        elif ln.strip():
            current.append(ln)

    s = Scene()
    s.command("iyi-web new shop --api", 0.6, 1.4)
    s.output([
        "created shop (api)",
        "",
        "  cd shop",
        "  iyi test        # runs app_test.iyi",
        "  iyi-web dev     # serves http://localhost:3000, rebuilds on save",
    ], 2.2)
    s.gap()
    s.command("cd shop && iyi test", 3.2, 1.1)
    s.output(["1 passed, 0 failed"], 4.5)
    s.gap()
    s.command("iyi build --release app.iyi -o shop && ./shop &", 5.5, 2.2)
    s.output([ready], 8.2)
    s.gap()

    t = 9.4
    for group in groups:
        cmd, *rest_lines = group
        s.command(cmd[2:], t, 1.5)
        s.output(rest_lines, t + 1.9)
        t += 3.2
    s.output([rest], t + 0.4)

    height = s.y + 22
    grid = ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="A terminal: iyi-web new shop --api, iyi test, a release build, then curl against it: a note is created, an empty title and a word where a number goes are answered 422 naming the field, and the server logs each request with its id">
<title>iyi-web new, a release build, and curl against it</title>
<defs>
<clipPath id="win"><rect width="{WIDTH}" height="{height}" rx="12"/></clipPath>
{"".join(s.clips)}
</defs>
<g clip-path="url(#win)">
<rect width="{WIDTH}" height="{height}" fill="{BG}"/>
<rect width="{WIDTH}" height="38" fill="{BAR}"/>
<circle cx="22" cy="19" r="6.5" fill="#ff5f57"/><circle cx="44" cy="19" r="6.5" fill="#febc2e"/><circle cx="66" cy="19" r="6.5" fill="#28c840"/>
<text x="{WIDTH // 2}" y="24" text-anchor="middle" fill="{DIM}" font-size="13" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif">iyi-web: from a new project to a running API</text>
<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', 'Liberation Mono', monospace" font-size="{FONT_SIZE}" fill="{FG}">
{"".join(s.parts)}
</g>
</g>
<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="12" fill="none" stroke="#30363d"/>
</svg>
'''


if __name__ == "__main__":
    with open(OUT, "w") as f:
        f.write(build())
