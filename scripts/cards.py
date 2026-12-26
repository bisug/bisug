#!/usr/bin/env python3
"""Generate the four GitHub activity cards in the README's bento design system.

Uses GitHub GraphQL with GITHUB_TOKEN. Writes stats.svg, top-langs.svg,
streak.svg and trophy.svg to OUT (default: dist).
"""

import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from xml.sax.saxutils import escape

OWNER = os.environ.get("OWNER", "bisug")
OUT = os.environ.get("OUT", "dist")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

SANS = "'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
CSS = f"""
.sans{{font-family:{SANS}}}
.mono{{font-family:{MONO}}}
@keyframes comet{{from{{stroke-dashoffset:0}}to{{stroke-dashoffset:-1000}}}}
.comet{{stroke-dasharray:70 930;animation:comet 8s linear infinite}}
@keyframes twinkle{{0%,100%{{opacity:.08}}50%{{opacity:.7}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""
STAR = "M0,-12 C1.6,-2.2 2.2,-1.6 12,0 C2.2,1.6 1.6,2.2 0,12 C-1.6,2.2 -2.2,1.6 -12,0 C-2.2,-1.6 -1.6,-2.2 0,-12Z"
HEX = "M0,-72 L62.4,-36 L62.4,36 L0,72 L-62.4,36 L-62.4,-36Z"
SHADES = ["#ededed", "#cacaca", "#a4a4a4", "#828282", "#606060", "#444444"]


def fetch(owner):
    query = """query($owner:String!){
      user(login:$owner){
        login followers{totalCount}
        repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,orderBy:{field:STARGAZERS,direction:DESC}){
          totalCount
          nodes{stargazerCount languages(first:10){edges{size node{name}}}}
        }
        contributionsCollection{
          totalCommitContributions totalIssueContributions
          totalPullRequestContributions totalPullRequestReviewContributions
          contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
        }
      }
    }"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"owner": owner}}).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def collect(user):
    repos = user["repositories"]["nodes"]
    langs = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            langs[name] = langs.get(name, 0) + edge["size"]
    days = [
        d
        for w in user["contributionsCollection"]["contributionCalendar"]["weeks"]
        for d in w["contributionDays"]
    ]
    days.sort(key=lambda d: d["date"])
    longest = cur = 0
    for d in days:
        cur = cur + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, cur)
    active = [d for d in days if d["contributionCount"] > 0]
    cur_streak = 0
    if active:
        last = date.fromisoformat(active[-1]["date"])
        from collections import Counter

        seen = Counter(d["date"] for d in active)
        while seen.get(last.isoformat(), 0):
            cur_streak += 1
            last = date.fromordinal(last.toordinal() - 1)
    cc = user["contributionsCollection"]
    return {
        "owner": user["login"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "repos": user["repositories"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "issues": cc["totalIssueContributions"],
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "current_streak": cur_streak,
        "longest_streak": longest,
        "range": f"{days[0]['date'][:4] if days else ''} - Present",
        "current_range": active[-1]["date"][5:] if active else "—",
        "longest_range": "Best streak",
        "languages": sorted(langs.items(), key=lambda kv: -kv[1])[:6],
    }


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
        f"<style>{CSS}</style>{body}</svg>"
    )


def defs(u, w, h, r=26):
    return f"""<defs>
<linearGradient id="sheen{u}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".6" stop-color="#fff" stop-opacity=".01"/></linearGradient>
<linearGradient id="edge{u}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".5" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#fff" stop-opacity=".18"/></linearGradient>
<pattern id="grid{u}" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#fff" stroke-opacity=".035"/></pattern>
<radialGradient id="fade{u}" cx=".3" cy=".4" r=".8"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>
<mask id="gm{u}"><rect width="{w}" height="{h}" fill="url(#fade{u})"/></mask>
<clipPath id="clip{u}"><rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="{r}"/></clipPath>
<filter id="glow{u}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>"""


def shell(u, w, h, r=26):
    return f"""<rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="{r}" fill="#0f0f0f"/>
<g clip-path="url(#clip{u})"><rect width="{w}" height="{h}" fill="url(#grid{u})" mask="url(#gm{u})"/>
<rect width="{w}" height="{h}" fill="url(#sheen{u})"/></g>
<rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="{r}" fill="none" stroke="url(#edge{u})" stroke-width="1.3"/>
<rect class="comet" pathLength="1000" x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="{r}" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="1.6" stroke-linecap="round" filter="url(#glow{u})"/>"""


def sparkle(x, y, s=1.0):
    return f'<g transform="translate({x},{y}) scale({s})"><path d="{STAR}" fill="#fff"/></g>'


def eyebrow(text, x=24, y=28):
    return f'<text class="mono" x="{x}" y="{y}" font-size="10" fill="#7a7a7a" letter-spacing="2">{escape(text)}</text>'


def tile(x, y, w, h, label, value, sub=""):
    s = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#141414" '
        f'stroke="#989898" stroke-opacity=".35" stroke-dasharray="4 4"/>'
    )
    s += f'<text class="mono" x="{x + 16}" y="{y + 19}" font-size="10" fill="#8a8a8a" letter-spacing="1.2">{escape(label)}</text>'
    s += f'<text class="sans" x="{x + 16}" y="{y + h - 11}" font-size="23" font-weight="700" fill="#ededed">{escape(str(value))}</text>'
    if sub:
        s += f'<text class="mono" x="{x + w - 16}" y="{y + h - 13}" text-anchor="end" font-size="10" fill="#676767">{escape(sub)}</text>'
    return s


def hex_badge(cx, cy, text, r=19):
    scale = r / 72
    return (
        f'<g transform="translate({cx},{cy}) scale({scale:.3f})">'
        f'<path d="{HEX}" fill="#161616" stroke="#fff" stroke-opacity=".5" stroke-width="2.5"/>'
        f'<text class="sans" x="0" y="14" text-anchor="middle" font-size="44" font-weight="700" fill="#ededed">{escape(text)}</text></g>'
    )


def stats_card(d):
    W, H, u = 1200, 172, "st"
    body = defs(u, W, H, 24) + shell(u, W, H, 24)
    body += '<g transform="translate(112,102) scale(.52)">'
    body += '<circle r="112" fill="none" stroke="#fff" stroke-opacity=".14" stroke-dasharray="2 9"><animateTransform attributeName="transform" type="rotate" values="0;360" dur="40s" repeatCount="indefinite"/></circle>'
    body += f'<path d="{HEX}" fill="#161616" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>'
    body += '<text class="sans" x="0" y="14" text-anchor="middle" font-size="46" font-weight="700" fill="#ededed" letter-spacing="2">GH</text>'
    body += sparkle(54, -56, 1) + "</g>"
    body += eyebrow(f"GITHUB STATS · @{d['owner']}")
    items = [
        ("STARS", d["stars"]),
        ("COMMITS", d["commits"]),
        ("PULL REQUESTS", d["prs"]),
        ("REVIEWS", d["reviews"]),
        ("ISSUES", d["issues"]),
        ("REPOSITORIES", d["repos"]),
    ]
    for i, (label, val) in enumerate(items):
        x = 220 + (i % 3) * 316
        y = 42 + (i // 3) * 62
        body += tile(x, y, 302, 54, label, val)
    return svg(W, H, body, f"GitHub stats for {d['owner']}")


def langs_card(d):
    W, H, u = 1200, 180, "lg"
    body = defs(u, W, H, 24) + shell(u, W, H, 24)
    body += eyebrow("TOP LANGUAGES · BY BYTES")
    langs = d["languages"] or [("None", 1)]
    total = sum(v for _, v in langs) or 1
    cx, cy, r = 116, 108, 54
    circ = 2 * 3.14159265 * r
    offset = 0.0
    for i, (name, size) in enumerate(langs):
        dash = size / total * circ
        body += (
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{SHADES[i % 6]}" '
            f'stroke-width="16" stroke-dasharray="{dash:.2f} {circ - dash:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += dash
    body += f'<text class="mono" x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10" fill="#bcbcbc" letter-spacing="1.5">TOP {len(langs)}</text>'
    for i, (name, size) in enumerate(langs):
        pct = size / total * 100
        y = 52 + i * 22
        body += f'<circle cx="230" cy="{y - 4}" r="3.5" fill="{SHADES[i % 6]}"/>'
        body += f'<text class="mono" x="244" y="{y}" font-size="11" fill="#e0e0e0">{escape(name)}</text>'
        body += f'<text class="mono" x="1176" y="{y}" text-anchor="end" font-size="11" fill="#8a8a8a">{pct:.1f}%</text>'
        body += f'<rect x="440" y="{y - 8}" width="680" height="8" rx="4" fill="#fff" fill-opacity=".06"/>'
        body += f'<rect x="440" y="{y - 8}" width="{max(4, 680 * size / total):.1f}" height="8" rx="4" fill="{SHADES[i % 6]}"/>'
    return svg(W, H, body, "Most used languages")


def streak_card(d):
    W, H, u = 1200, 128, "sk"
    body = defs(u, W, H, 24) + shell(u, W, H, 24)
    body += eyebrow("CONTRIBUTION STREAK")
    cells = [
        ("TOTAL CONTRIBUTIONS", d["contributions"], d["range"]),
        ("CURRENT STREAK", f"{d['current_streak']} days", d["current_range"]),
        ("LONGEST STREAK", f"{d['longest_streak']} days", d["longest_range"]),
    ]
    for i, (label, val, sub) in enumerate(cells):
        x = 24 + i * 388
        body += tile(x, 42, 376, 68, label, val, sub)
    return svg(W, H, body, "GitHub contribution streak")


def rank(points):
    return (
        "S" if points >= 100 else "A" if points >= 30 else "B" if points >= 5 else "C"
    )


def trophy_card(d):
    W, H, u = 1200, 180, "tr"
    body = defs(u, W, H, 24) + shell(u, W, H, 24)
    body += eyebrow("GITHUB TROPHIES")
    trophies = [
        ("COMMITS", d["commits"]),
        ("STARS", d["stars"]),
        ("REPOSITORIES", d["repos"]),
        ("FOLLOWERS", d["followers"]),
        ("PULL REQUESTS", d["prs"]),
        ("REVIEWS", d["reviews"]),
        ("ISSUES", d["issues"]),
        ("LONG STREAK", d["longest_streak"]),
    ]
    for i, (label, points) in enumerate(trophies):
        x = 24 + (i % 4) * 290
        y = 42 + (i // 4) * 66
        letter = rank(points)
        bar = 176 if letter == "S" else min(176, max(8, round(points / 100 * 176)))
        body += (
            f'<rect x="{x}" y="{y}" width="278" height="58" rx="14" fill="#141414" '
            f'stroke="#989898" stroke-opacity=".35" stroke-dasharray="4 4"/>'
        )
        body += hex_badge(x + 30, y + 29, letter)
        body += f'<text class="mono" x="{x + 58}" y="{y + 23}" font-size="9.5" fill="#bcbcbc" letter-spacing="1">{escape(label)}</text>'
        body += f'<text class="sans" x="{x + 58}" y="{y + 44}" font-size="16" font-weight="700" fill="#ededed">{points} pt</text>'
        body += f'<rect x="{x + 58}" y="{y + 50}" width="176" height="3" rx="1.5" fill="#fff" fill-opacity=".08"/>'
        body += f'<rect x="{x + 58}" y="{y + 50}" width="{bar}" height="3" rx="1.5" fill="#d0d0d0"/>'
    return svg(W, H, body, "GitHub trophies")


def build_cards(d):
    return {
        "stats.svg": stats_card(d),
        "top-langs.svg": langs_card(d),
        "streak.svg": streak_card(d),
        "trophy.svg": trophy_card(d),
    }


def main():
    d = collect(fetch(OWNER))
    os.makedirs(OUT, exist_ok=True)
    for name, content in build_cards(d).items():
        ET.fromstring(content)
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print("wrote", path, f"{len(content) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
