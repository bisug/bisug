#!/usr/bin/env python3
"""Restyle generated GitHub stat SVGs into the README's monochrome bento shell.

Usage: python3 scripts/bento.py dist/stats.svg dist/top-langs.svg dist/streak.svg dist/trophy.svg
"""

import re
import sys


def gray(m):
    """Convert any remaining saturated hex color to a readable grayscale shade."""
    h = m.group(0)
    r, g, b = (int(h[i : i + 2], 16) for i in (1, 3, 5))
    if max(r, g, b) - min(r, g, b) < 16:
        return h
    v = 60 + round((0.299 * r + 0.587 * g + 0.114 * b) / 255 * 185)
    return f"#{v:02x}{v:02x}{v:02x}"


MONO = {
    "#7c3aed": "#5a5a5a",
    "#22d3ee": "#ededed",
    "#c4b5fd": "#bcbcbc",
    "#06b6d4": "#9a9a9a",
    "#0d1117": "#0f0f0f",
    "#94a3b8": "#676767",
    "#151515": "#ededed",
    "#e4e2e2": "#2e2e2e",
    "#e1e4e8": "#2e2e2e",
    "#c9d1d9": "#ededed",
    "#8b949e": "#bcbcbc",
    "#f0f6fb": "#f2f2f2",
    "#178600": "#5a5a5a",
    "#ff5555": "#767676",
    "#ff79c6": "#9a9a9a",
    "#388bfd": "#5a5a5a",
    "#0366d6": "#5a5a5a",
    "#ffb86c": "#ededed",
    "#8be9fd": "#d0d0d0",
    "#6272a4": "#757575",
}

STYLE = """<style>
@keyframes bentoComet{from{stroke-dashoffset:0}to{stroke-dashoffset:-1000}}
.bentoComet{stroke-dasharray:70 930;animation:bentoComet 7s linear infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


def defs(uid, w, h, r):
    return f"""<defs>
<linearGradient id="sheen{uid}" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".6" stop-color="#fff" stop-opacity=".01"/>
</linearGradient>
<linearGradient id="edge{uid}" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".5" stop-color="#fff" stop-opacity=".06"/>
  <stop offset="1" stop-color="#fff" stop-opacity=".18"/>
</linearGradient>
<pattern id="grid{uid}" width="40" height="40" patternUnits="userSpaceOnUse">
  <path d="M40 0H0V40" fill="none" stroke="#fff" stroke-opacity=".035"/>
</pattern>
<radialGradient id="fade{uid}" cx=".3" cy=".4" r=".8">
  <stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/>
</radialGradient>
<mask id="gm{uid}"><rect width="{w}" height="{h}" fill="url(#fade{uid})"/></mask>
<clipPath id="clip{uid}"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}"/></clipPath>
<filter id="glow{uid}" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter></defs>"""


def shell(uid, w, h, r, comet=False):
    s = f"""<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" fill="#0f0f0f"/>
<g clip-path="url(#clip{uid})"><rect width="{w}" height="{h}" fill="url(#grid{uid})" mask="url(#gm{uid})"/>
<rect width="{w}" height="{h}" fill="url(#sheen{uid})"/></g>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" fill="none" stroke="url(#edge{uid})" stroke-width="1.3"/>"""
    if comet:
        s += (
            f'<rect class="bentoComet" pathLength="1000" x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" '
            f'fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="1.6" stroke-linecap="round" filter="url(#glow{uid})"/>'
        )
    return s


def restyle(path):
    s = open(path, encoding="utf-8").read()
    for a, b in MONO.items():
        s = re.sub(re.escape(a), b, s, flags=re.I)
    s = re.sub(r"#[0-9a-fA-F]{6}\b", gray, s)
    # Keep stat rows visible even when SVG animations are paused off-screen
    s = re.sub(r"\.stagger\s*\{[^}]*\}", ".stagger{}", s)
    s = re.sub(r"animation:\s*(?:fadeInAnimation|scaleInAnimation)\s*[^;]*;", "", s)

    root = re.search(r"<svg\b[^>]*>", s)
    vb = re.search(
        r"viewBox=['\"]([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)['\"]", root.group(0)
    )
    w, h = int(float(vb.group(3))), int(float(vb.group(4)))

    injected = [STYLE]
    if re.search(r'data-testid="card-bg"', s):
        injected.append(defs("c", w, h, 20))
        s, n = re.subn(
            r'<rect\s+data-testid="card-bg"[^>]*/>',
            shell("c", w, h, 20, True),
            s,
            count=1,
        )
        assert n == 1, path
    elif "outer_rectangle" in s:
        injected.append(defs("c", w, h, 20))
        s = re.sub(
            r"(<clipPath id='outer_rectangle'>\s*<rect[^>]*?)rx='4\.5'",
            r"\1rx='20'",
            s,
            count=1,
        )
        s, n = re.subn(
            r"<rect\s+stroke='[^']*'\s+fill='[^']*'\s+rx='4\.5'[^>]*/>",
            shell("c", w, h, 20, True),
            s,
            count=1,
        )
        assert n == 1, path
    else:
        injected.append(defs("p", 115, 115, 16))
        s, n = re.subn(
            r'<rect\s+x="0\.5"\s+y="0\.5"\s+rx="4\.5"[^>]*/>',
            shell("p", 115, 115, 16),
            s,
        )
        assert n >= 1, path

    s = s[: root.end()] + "".join(injected) + s[root.end() :]
    open(path, "w", encoding="utf-8", newline="").write(s)
    print("bento:", path, f"{len(s) / 1024:.1f} KB")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        restyle(p)
