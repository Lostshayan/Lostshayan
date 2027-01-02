#!/usr/bin/env python3
"""Generate animated GitHub contribution-matrix SVG profile cards for Lostshayan.

Uses GitHub-safe CSS keyframes (opacity, transform, fill, stroke-dashoffset) and
SMIL <animate> clip wipes — NO JavaScript, NO filter:brightness() hacks — so every
animation runs smoothly inside GitHub README <img> tags (Camo proxy).
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(os.environ.get("PROFILE_OUT_DIR", str(ROOT / "assets" / "profile")))
USERNAME = os.environ.get("GH_USERNAME", "Lostshayan")
DISPLAY_NAME = "Shayan Chakraborty"
LOCATION = "Guwahati"
ROLE = "Full-Stack Developer"

# Contribution-graph color palette
BG_CARD = "#060f0b"
BG_INNER = "#08140f"
BORDER = "#162d22"
BORDER_INNER = "#1d3b2c"
TEXT_WHITE = "#e6edf3"
TEXT_DIM = "#7d8f86"
TEXT_MUTED = "#53695e"
GREEN_LEVELS = ["#101d16", "#0e4429", "#006d32", "#26a641", "#39d353"]
ACCENT_GREEN = "#39d353"

FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Python": "#3572A5",
    "CSS": "#663399",
    "HTML": "#e34c26",
    "Rust": "#dea584",
    "PHP": "#4F5D95",
}

DOT_FONT_5X7: dict[str, tuple[str, ...]] = {
    "S": (".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#..#", "..##."),
    " ": ("..", "..", "..", "..", "..", "..", ".."),
}

PORTFOLIO_REPOS = [
    {"repo": "Music-app", "label": "Music-app", "sub": "Cross-platform music client"},
    {"repo": "Chroma_lens", "label": "Chroma_lens", "sub": "ChromaLens · Color-blind PWA"},
    {"repo": "Literary-canvas", "label": "Literary-canvas", "sub": "Verso · Literary social PWA"},
    {"repo": "chill", "label": "chill", "sub": "Lofify · Lo-fi study room"},
]

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    bio
    location
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def _http_get_json(url: str, token: str = "") -> Any:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Lostshayan-Matrix-Profile/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Lostshayan-Matrix-Profile/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _parse_existing_stats_seed() -> dict[str, Any]:
    seed: dict[str, Any] = {"commits": 485, "prs": 0, "issues": 0, "stars": 3, "languages": []}
    stats_svg = ROOT / "assets" / "stats-card.svg"
    if stats_svg.exists():
        txt = stats_svg.read_text(encoding="utf-8", errors="replace")
        for key, label in (
            ("stars", "Total Stars Earned"),
            ("commits", "Total Commits"),
            ("prs", "Total PRs"),
            ("issues", "Total Issues"),
        ):
            m = re.search(rf"{re.escape(label)}[^<]*</text><text[^>]*>(\d+)</text>", txt)
            if m:
                seed[key] = int(m.group(1))
    langs_svg = ROOT / "assets" / "top-langs.svg"
    if langs_svg.exists():
        txt = langs_svg.read_text(encoding="utf-8", errors="replace")
        pairs = re.findall(
            r'fill="(#[0-9a-fA-F]{6})"[^>]*/>\s*<text[^>]*>([A-Za-z0-9#+\- ]+?)\s*<tspan[^>]*>([\d.]+)%',
            txt,
        )
        if pairs:
            seed["languages"] = [(name.strip(), float(pct), col) for col, name, pct in pairs]
    return seed


def _fetch_data_graphql(username: str, token: str) -> dict[str, Any]:
    body = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Lostshayan-Matrix-Profile/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(str(payload["errors"]))
    user = payload["data"]["user"]
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    repos = user["repositories"]["nodes"]

    lang_bytes: dict[str, int] = {}
    repo_map: dict[str, dict[str, Any]] = {}
    total_stars = 0
    for r in repos:
        total_stars += int(r.get("stargazerCount") or 0)
        pl = r.get("primaryLanguage") or {}
        repo_map[r["name"]] = {
            "name": r["name"],
            "url": r["url"],
            "description": r.get("description") or "",
            "stars": int(r.get("stargazerCount") or 0),
            "language": pl.get("name") or "Code",
            "lang_color": pl.get("color") or LANG_COLORS.get(pl.get("name") or "", "#8b949e"),
        }
        for edge in r["languages"]["edges"]:
            nm = edge["node"]["name"]
            lang_bytes[nm] = lang_bytes.get(nm, 0) + int(edge["size"])

    top_raw = sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:5]
    denom = sum(v for _, v in top_raw) or 1
    languages = [(nm, round(v * 100.0 / denom, 1), LANG_COLORS.get(nm, "#8b949e")) for nm, v in top_raw]

    days: list[dict[str, Any]] = []
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            days.append(
                {
                    "date": d["date"],
                    "count": int(d["contributionCount"]),
                    "level": LEVEL_MAP.get(d["contributionLevel"], 0),
                }
            )

    return {
        "username": user["login"],
        "name": (user.get("name") or DISPLAY_NAME).strip(),
        "bio": user.get("bio") or ROLE,
        "public_repos": int(user["repositories"]["totalCount"]),
        "commits": int(cc["totalCommitContributions"]) + int(cc["restrictedContributionsCount"]),
        "prs": int(cc["totalPullRequestContributions"]),
        "issues": int(cc["totalIssueContributions"]),
        "stars": total_stars,
        "total_contributions": int(cal["totalContributions"]),
        "days": days,
        "languages": languages,
        "repo_map": repo_map,
    }


def _fetch_data_rest(username: str, token: str = "") -> dict[str, Any]:
    seed = _parse_existing_stats_seed()
    user = _http_get_json(f"https://api.github.com/users/{username}", token)
    raw_repos = _http_get_json(f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed", token)

    repo_map: dict[str, dict[str, Any]] = {}
    total_stars = 0
    lang_counts: dict[str, int] = {}
    for r in raw_repos:
        if r.get("fork"):
            continue
        stars = int(r.get("stargazerCount") or r.get("stargazers_count") or 0)
        total_stars += stars
        lang = r.get("language") or "Code"
        if r.get("language"):
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
        repo_map[r["name"]] = {
            "name": r["name"],
            "url": r["html_url"],
            "description": r.get("description") or "",
            "stars": stars,
            "language": lang,
            "lang_color": LANG_COLORS.get(lang, "#8b949e"),
        }

    if seed["languages"]:
        languages = seed["languages"][:5]
    else:
        top_raw = sorted(lang_counts.items(), key=lambda kv: -kv[1])[:5]
        denom = sum(v for _, v in top_raw) or 1
        languages = [(nm, round(v * 100.0 / denom, 1), LANG_COLORS.get(nm, "#8b949e")) for nm, v in top_raw]

    html = _http_get_text(f"https://github.com/users/{username}/contributions")
    heading = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total_contrib = int(heading.group(1).replace(",", "")) if heading else 0

    raw_days = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="([0-4])"', html)
    days = [{"date": dt, "count": int(lvl), "level": int(lvl)} for dt, lvl in sorted(set(raw_days))]

    return {
        "username": user.get("login", username),
        "name": (user.get("name") or DISPLAY_NAME).strip(),
        "bio": user.get("bio") or ROLE,
        "public_repos": int(user.get("public_repos", len(repo_map))),
        "commits": seed["commits"],
        "prs": seed["prs"],
        "issues": seed["issues"],
        "stars": total_stars,
        "total_contributions": total_contrib,
        "days": days,
        "languages": languages,
        "repo_map": repo_map,
    }


def fetch_profile_data() -> dict[str, Any]:
    token = (
        os.environ.get("GH_TOKEN")
        or os.environ.get("METRICS_TOKEN")
        or os.environ.get("GITHUB_TOKEN")
        or ""
    ).strip()
    if token:
        try:
            return _fetch_data_graphql(USERNAME, token)
        except Exception as exc:
            print(f"GraphQL fallback to REST ({exc})")
    return _fetch_data_rest(USERNAME, token)


def _fmt_date(iso: str) -> str:
    try:
        dt = datetime.strptime(iso, "%Y-%m-%d")
        return dt.strftime("%b %-d, %Y")
    except Exception:
        return iso


def compute_streaks(days: list[dict[str, Any]]) -> dict[str, Any]:
    best_len, best_start, best_end = 0, -1, -1
    run_len, run_start = 0, 0
    for i, d in enumerate(days):
        active = d["count"] > 0 or d["level"] > 0
        if active:
            if run_len == 0:
                run_start = i
            run_len += 1
            if run_len >= best_len:
                best_len = run_len
                best_start = run_start
                best_end = i
        else:
            run_len = 0

    cur_len = 0
    cur_end = len(days) - 1
    if cur_end >= 0 and days[cur_end]["count"] == 0 and days[cur_end]["level"] == 0:
        cur_end -= 1
    cur_start = cur_end
    while cur_start >= 0 and (days[cur_start]["count"] > 0 or days[cur_start]["level"] > 0):
        cur_len += 1
        cur_start -= 1
    cur_start += 1

    longest_dates = {days[i]["date"] for i in range(best_start, best_end + 1)} if best_len > 0 else set()
    return {
        "longest": best_len,
        "longest_range": (
            f"{_fmt_date(days[best_start]['date'])} - {_fmt_date(days[best_end]['date'])}"
            if best_len > 0
            else "No streak"
        ),
        "longest_dates": longest_dates,
        "current": cur_len,
        "current_range": (
            f"{_fmt_date(days[cur_start]['date'])} - {_fmt_date(days[cur_end]['date'])}"
            if cur_len > 0
            else "No active streak"
        ),
    }


def _card_icon(x: int, y: int) -> str:
    cols = [GREEN_LEVELS[2], GREEN_LEVELS[3], GREEN_LEVELS[4], GREEN_LEVELS[3], GREEN_LEVELS[4], GREEN_LEVELS[2]]
    out = []
    idx = 0
    for r in range(2):
        for c in range(3):
            out.append(f'<rect x="{x + c*7}" y="{y + r*7}" width="5" height="5" rx="1.2" fill="{cols[idx]}"/>')
            idx += 1
    return "".join(out)


def _svg_wrap(width: int, height: int, css: str, body: str, label: str, defs: str = "") -> str:
    defs_block = f"\n  <defs>\n{defs}\n  </defs>" if defs else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">{defs_block}
  <style><![CDATA[
{css}
  @media (prefers-reduced-motion: reduce) {{
    * {{ animation: none !important; transition: none !important; }}
  }}
  ]]></style>
{body}
</svg>
"""


# ---------------------------------------------------------------------------
# 1. HERO CARD — Radar ripple on real avatar mosaic + LED scan across name
# ---------------------------------------------------------------------------

def render_hero(data: dict[str, Any], avatar_matrix: list[list[int]]) -> str:
    W, H = 900, 290
    # Negative phase delays ensure every card is RICH, POPULATED, and mid-motion at t=0!
    ring_css = []
    for k in range(10):
        delay = round(-3.5 + k * 0.28, 2)
        ring_css.append(f".r{k} {{ animation: ripple 3.8s ease-in-out {delay}s infinite; }}")

    # Column scan CSS across LED dot-matrix name (14 phase buckets) — uses bold fill sweep!
    led_css = []
    for k in range(14):
        delay = round(-3.6 + k * 0.24, 2)
        led_css.append(f".lc{k} {{ animation: ledScan 3.8s ease-in-out {delay}s infinite; }}")

    css = f"""
    @keyframes ripple {{
      0%, 100% {{ opacity: 1; }}
      35%      {{ opacity: 0.16; }}
      65%      {{ opacity: 0.92; }}
    }}
    @keyframes ledScan {{
      0%, 100% {{ fill: #39d353; }}
      45%      {{ fill: #0e4429; }}
      62%      {{ fill: #7ef294; }}
    }}
    @keyframes blink {{
      0%, 49%  {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .cur {{ animation: blink 1.0s steps(1) infinite; }}
    {" ".join(ring_css)}
    {" ".join(led_css)}
    """

    ax, ay, cell, gap = 28, 30, 8, 1.6
    mosaic_parts = []
    for r, row in enumerate(avatar_matrix):
        for c, lvl in enumerate(row):
            x = ax + c * (cell + gap)
            y = ay + r * (cell + gap)
            col = GREEN_LEVELS[lvl]
            dist = math.hypot(r - 11.5, c - 11.5)
            ring = min(9, int(dist / 1.7))
            cls = f' class="r{ring}"' if lvl >= 1 else ""
            mosaic_parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.8" fill="{col}"{cls}/>'
            )

    tx, ty = 296, 82
    dx_step, dy_step, dot_sz = 5.2, 5.2, 4.0
    led_parts = []
    cx = tx
    for idx, ch in enumerate(DISPLAY_NAME):
        glyph = DOT_FONT_5X7.get(ch, DOT_FONT_5X7[" "])
        gw = len(glyph[0])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                px = cx + rx * dx_step
                py = ty + ry * dy_step
                if bit == "#":
                    led_col = GREEN_LEVELS[4] if (ry + idx) % 3 != 0 else GREEN_LEVELS[3]
                    phase = int(((px - tx) / 520.0) * 14) % 14
                    led_parts.append(
                        f'<rect x="{px:.1f}" y="{py:.1f}" width="{dot_sz}" height="{dot_sz}" rx="1" fill="{led_col}" class="lc{phase}"/>'
                    )
                else:
                    led_parts.append(
                        f'<rect x="{px:.1f}" y="{py:.1f}" width="{dot_sz}" height="{dot_sz}" rx="1" fill="#0d1b14"/>'
                    )
        cx += (gw + 1) * dx_step

    legend_x = min(806, cx - 56)
    legend = (
        f'<text x="{legend_x - 32:.1f}" y="140" fill="{TEXT_MUTED}" font-size="10.5" font-family="{FONT_MONO}">Less</text>'
        + "".join(
            f'<rect x="{legend_x + i*10:.1f}" y="132" width="8" height="8" rx="1.5" fill="{col}"/>'
            for i, col in enumerate(GREEN_LEVELS)
        )
        + f'<text x="{legend_x + 54:.1f}" y="140" fill="{TEXT_MUTED}" font-size="10.5" font-family="{FONT_MONO}">More</text>'
    )

    body = f"""  <rect width="{W}" height="{H}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  <rect x="20" y="22" width="244" height="244" rx="10" fill="{BG_INNER}" stroke="{BORDER}" stroke-width="1"/>
  {"".join(mosaic_parts)}

  <text x="296" y="64" fill="{TEXT_DIM}" font-size="14" font-family="{FONT_MONO}">~/{data['username'].lower()} $ <tspan fill="{TEXT_WHITE}">whoami</tspan></text>
  <rect x="478" y="51" width="8" height="15" rx="1" fill="{ACCENT_GREEN}" class="cur"/>

  <rect x="290" y="75" width="{max(545, cx - 280):.0f}" height="50" rx="6" fill="#08130e" stroke="#11241a" stroke-width="1"/>
  {"".join(led_parts)}
  {legend}

  <text x="296" y="176" fill="{TEXT_WHITE}" font-size="29" font-weight="700" font-family="{FONT_MONO}">{escape(data['bio'] if len(data['bio']) <= 28 else ROLE)}</text>

  <g transform="translate(296, 198)">
    <path d="M7 0C3.13 0 0 3.13 0 7c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z" fill="{ACCENT_GREEN}" transform="scale(0.85)"/>
    <text x="20" y="13" fill="#b4c4bc" font-size="15" font-family="{FONT_MONO}">{escape(LOCATION)}, India</text>
  </g>
  <text x="296" y="242" fill="{ACCENT_GREEN}" font-size="15" font-family="{FONT_MONO}">@{escape(data['username'].lower())}</text>"""
    return _svg_wrap(W, H, css, body, f"{DISPLAY_NAME} — {data['username']}")


# ---------------------------------------------------------------------------
# 2. ABOUT CARD — Always legible git log --graph with traveling highlight wave
# ---------------------------------------------------------------------------

def render_about(data: dict[str, Any], streaks: dict[str, Any]) -> str:
    W, H = 900, 240
    css = """
    @keyframes headPulse { 0%, 100% { fill: #39d353; } 50% { fill: #9effad; } }
    @keyframes nodeWave {
      0%, 100% { fill: #0e4429; }
      30%      { fill: #39d353; }
      55%      { fill: #26a641; }
    }
    @keyframes rowPulse {
      0%, 100% { opacity: 0.62; }
      30%      { opacity: 1; }
      60%      { opacity: 0.85; }
    }
    @keyframes stemGlow {
      0%, 100% { stroke: #1a472d; }
      50%      { stroke: #39d353; }
    }
    @keyframes curBlink { 0%,49% { opacity: 1; } 50%,100% { opacity: 0; } }
    .head { animation: headPulse 1.6s ease-in-out infinite; }
    .stem { animation: stemGlow 3.2s ease-in-out infinite; }
    .acur { animation: curBlink 1.0s steps(1) infinite; }
    .nd0 { animation: nodeWave 4.0s ease-in-out 0.0s infinite; }
    .nd1 { animation: nodeWave 4.0s ease-in-out -3.0s infinite; }
    .nd2 { animation: nodeWave 4.0s ease-in-out -2.0s infinite; }
    .nd3 { animation: nodeWave 4.0s ease-in-out -1.0s infinite; }
    .rw0 { animation: rowPulse 4.0s ease-in-out 0.0s infinite; }
    .rw1 { animation: rowPulse 4.0s ease-in-out -3.0s infinite; }
    .rw2 { animation: rowPulse 4.0s ease-in-out -2.0s infinite; }
    .rw3 { animation: rowPulse 4.0s ease-in-out -1.0s infinite; }
    """
    rows = [
        ("8f10c68", "(HEAD -> main) ", f"{ROLE} · 4× Hackathon Award Winner", "now", True),
        ("8b753e9", "", "Writing TypeScript, Next.js, Python & Rust", "2027", False),
        ("8af7a71", "", f"{data['total_contributions']} contributions in the last year", "last 12 months", False),
        ("a0c42ab", "", f"Longest streak: {streaks['longest']} days", "2027", False),
    ]
    rows_svg = []
    for i, (sha, ref, msg, when, is_head) in enumerate(rows):
        y = 114 + i * 28
        fill = GREEN_LEVELS[4] if is_head else GREEN_LEVELS[3]
        node_cls = "head" if is_head else f"nd{i}"
        ref_svg = f'<tspan fill="{ACCENT_GREEN}" font-weight="600">{escape(ref)}</tspan>' if ref else ""
        rows_svg.append(
            f'<g class="rw{i}">'
            f'<rect x="44" y="{y - 10}" width="11" height="11" rx="2.5" fill="{fill}" class="{node_cls}"/>'
            f'<text x="68" y="{y}" font-size="14" font-family="{FONT_MONO}">'
            f'<tspan fill="{ACCENT_GREEN}">{sha}</tspan> {ref_svg}<tspan fill="{TEXT_WHITE}">{escape(msg)}</tspan></text>'
            f'<text x="852" y="{y}" text-anchor="end" fill="{TEXT_MUTED}" font-size="13" font-family="{FONT_MONO}">{escape(when)}</text>'
            f"</g>"
        )

    body = f"""  <rect width="{W}" height="{H}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  {_card_icon(24, 22)}
  <text x="52" y="34" fill="{TEXT_WHITE}" font-size="18" font-weight="700" font-family="{FONT_SANS}">About</text>
  <text x="116" y="34" fill="{TEXT_DIM}" font-size="14" font-family="{FONT_MONO}">git log --graph</text>

  <rect x="24" y="54" width="852" height="164" rx="10" fill="{BG_INNER}" stroke="{BORDER}" stroke-width="1"/>
  <text x="44" y="82" fill="{TEXT_DIM}" font-size="13" font-family="{FONT_MONO}">$ git log --graph --oneline --decorate</text>
  <rect x="352" y="70" width="7" height="13" rx="1" fill="{ACCENT_GREEN}" class="acur"/>
  <line x1="49.5" y1="110" x2="49.5" y2="196" stroke="#26a641" stroke-width="2" class="stem"/>
  {"".join(rows_svg)}"""
    return _svg_wrap(W, H, css, body, "About — git log --graph")


# ---------------------------------------------------------------------------
# 3. STATS CARD — Staggered bottom-up LED block build + pulse
# ---------------------------------------------------------------------------

def render_stats(data: dict[str, Any]) -> str:
    W, H = 442, 260
    block_css = []
    for b in range(10):
        delay = round(-4.0 + b * 0.16, 2)
        block_css.append(f".bk{b} {{ animation: blkPulse 3.6s ease-in-out {delay}s infinite; }}")
    css = f"""
    @keyframes blkPulse {{
      0%, 100%  {{ opacity: 0.28; }}
      35%, 72%  {{ opacity: 1; }}
    }}
    {" ".join(block_css)}
    """
    metrics = [
        ("Commits", data["commits"]),
        ("PRs", data["prs"]),
        ("Issues", data["issues"]),
        ("Stars", data["stars"]),
        ("Repos", data["public_repos"]),
    ]
    max_log = max(math.log10(v + 1) for _, v in metrics) or 1.0
    max_blocks = 10
    chart_bottom = 204
    cols_svg = []
    for i, (label, val) in enumerate(metrics):
        cx = 56 + i * 78
        if val <= 0:
            n_blocks = 0
        else:
            n_blocks = max(1, min(max_blocks, int(round((math.log10(val + 1) / max_log) * max_blocks))))
        for b in range(n_blocks):
            by = chart_bottom - (b + 1) * 11
            ratio = b / max(1, max_blocks - 1)
            if ratio > 0.72:
                fill = GREEN_LEVELS[4]
            elif ratio > 0.45:
                fill = GREEN_LEVELS[3]
            elif ratio > 0.2:
                fill = GREEN_LEVELS[2]
            else:
                fill = GREEN_LEVELS[1]
            for s in range(3):
                cols_svg.append(
                    f'<rect x="{cx - 17 + s*12}" y="{by}" width="10" height="8" rx="1.5" fill="{fill}" class="bk{b}"/>'
                )
        val_y = chart_bottom - n_blocks * 11 - 10
        cols_svg.append(
            f'<text x="{cx}" y="{val_y}" text-anchor="middle" fill="{TEXT_WHITE}" font-size="16" font-weight="700" font-family="{FONT_MONO}">{val}</text>'
            f'<text x="{cx}" y="226" text-anchor="middle" fill="{TEXT_DIM}" font-size="12" font-family="{FONT_MONO}">{label}</text>'
        )

    baseline = "".join(
        f'<rect x="{24 + k*10}" y="206" width="6" height="3" rx="1" fill="#172d22"/>' for k in range(39)
    )
    body = f"""  <rect width="{W}" height="{H}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  {_card_icon(22, 20)}
  <text x="50" y="32" fill="{TEXT_WHITE}" font-size="18" font-weight="700" font-family="{FONT_SANS}">Stats</text>
  <text x="108" y="32" fill="{TEXT_DIM}" font-size="13" font-family="{FONT_MONO}">last 12 months</text>
  {baseline}
  {"".join(cols_svg)}
  <text x="221" y="246" text-anchor="middle" fill="{TEXT_MUTED}" font-size="11" font-family="{FONT_MONO}">log scale</text>"""
    return _svg_wrap(W, H, css, body, "Stats — last 12 months")


# ---------------------------------------------------------------------------
# 4. LANGUAGES CARD — Diagonal wave shimmer across 10x10 waffle grid
# ---------------------------------------------------------------------------

def render_languages(data: dict[str, Any]) -> str:
    W, H = 442, 260
    diag_css = []
    for k in range(19):
        delay = round(-3.8 + k * 0.16, 2)
        diag_css.append(f".d{k} {{ animation: wv 4.0s ease-in-out {delay}s infinite; }}")
    css = f"""
    @keyframes wv {{
      0%, 100% {{ opacity: 1; }}
      40%      {{ opacity: 0.25; }}
      65%      {{ opacity: 0.95; }}
    }}
    {" ".join(diag_css)}
    """
    palette = ["#39d353", "#26a641", "#006d32", "#0e4429", "#7d8f86"]
    langs = data["languages"][:5]
    raw = [(nm, pct, palette[i % len(palette)]) for i, (nm, pct, _orig) in enumerate(langs)]
    total_pct = sum(p for _, p, _ in raw) or 1.0
    counts = [int(round(p * 100.0 / total_pct)) for _, p, _ in raw]
    if counts:
        counts[-1] += 100 - sum(counts)
        if counts[-1] < 0:
            counts[0] += counts[-1]
            counts[-1] = 0

    cells_order: list[str] = []
    for (_, _, col), cnt in zip(raw, counts):
        cells_order.extend([col] * max(0, cnt))
    cells_order = (cells_order + ["#101d16"] * 100)[:100]

    grid_svg = []
    gx, gy, sz, gap = 24, 56, 13, 3
    for idx, col in enumerate(cells_order):
        r, c = divmod(idx, 10)
        x = gx + c * (sz + gap)
        y = gy + r * (sz + gap)
        grid_svg.append(
            f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" rx="2.5" fill="{col}" class="d{r + c}"/>'
        )

    legend_svg = []
    for i, ((nm, _pct, col), cnt) in enumerate(zip(raw, counts)):
        ly = 74 + i * 28
        legend_svg.append(
            f'<rect x="206" y="{ly - 10}" width="10" height="10" rx="2" fill="{col}"/>'
            f'<text x="224" y="{ly}" fill="{TEXT_WHITE}" font-size="13" font-family="{FONT_MONO}">{escape(nm)}</text>'
            f'<text x="414" y="{ly}" text-anchor="end" fill="{TEXT_WHITE}" font-size="13" font-weight="700" font-family="{FONT_MONO}">{cnt}%</text>'
        )

    body = f"""  <rect width="{W}" height="{H}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  {_card_icon(22, 20)}
  <text x="50" y="32" fill="{TEXT_WHITE}" font-size="18" font-weight="700" font-family="{FONT_SANS}">Languages</text>
  <text x="150" y="32" fill="{TEXT_DIM}" font-size="13" font-family="{FONT_MONO}">by repository</text>
  {"".join(grid_svg)}
  {"".join(legend_svg)}
  <text x="24" y="242" fill="{TEXT_MUTED}" font-size="11" font-family="{FONT_MONO}">1 square = 1%</text>"""
    return _svg_wrap(W, H, css, body, "Languages — by repository")


# ---------------------------------------------------------------------------
# 5. CONTRIBUTIONS HEATMAP — Sweeping scanner wave across all 53 week columns
# ---------------------------------------------------------------------------

def render_contributions(data: dict[str, Any], streaks: dict[str, Any]) -> str:
    W, H = 900, 248
    week_css = []
    for k in range(18):
        delay = round(-4.2 + k * 0.22, 2)
        week_css.append(f".w{k} {{ animation: scan 4.4s ease-in-out {delay}s infinite; }}")
    css = f"""
    @keyframes scan {{
      0%, 100% {{ opacity: 1; }}
      35%      {{ opacity: 0.22; }}
      60%      {{ opacity: 1; }}
    }}
    @keyframes streakGlow {{
      0%, 100% {{ stroke: #e6edf3; }}
      50%      {{ stroke: #7ef294; }}
    }}
    .stk {{ animation: streakGlow 2.4s ease-in-out infinite; }}
    {" ".join(week_css)}
    """
    days = data["days"][-371:]
    cols: list[list[dict[str, Any]]] = [days[i : i + 7] for i in range(0, len(days), 7)]

    gx, gy, sz, gap = 64, 72, 9.2, 2.0
    cells_svg = []
    months_svg = []
    last_m = ""
    last_m_ci = -10
    for ci, col in enumerate(cols):
        if col:
            try:
                dt = datetime.strptime(col[0]["date"], "%Y-%m-%d")
                m_lbl = dt.strftime("%b")
                if m_lbl != last_m and ci < len(cols) - 2 and (ci - last_m_ci) >= 3:
                    months_svg.append(
                        f'<text x="{gx + ci*(sz+gap):.1f}" y="62" fill="{TEXT_MUTED}" font-size="10.5" font-family="{FONT_MONO}">{m_lbl}</text>'
                    )
                    last_m = m_lbl
                    last_m_ci = ci
            except Exception:
                pass
        bucket = ci % 18
        for ri, d in enumerate(col):
            x = gx + ci * (sz + gap)
            y = gy + ri * (sz + gap)
            lvl = max(0, min(4, int(d["level"])))
            fill = GREEN_LEVELS[lvl]
            in_streak = d["date"] in streaks["longest_dates"]
            if in_streak:
                cells_svg.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{sz}" height="{sz}" rx="1.8" fill="{fill}" stroke="{TEXT_WHITE}" stroke-width="1.2" class="stk"/>'
                )
            else:
                cls = f' class="w{bucket}"' if lvl >= 1 else ""
                cells_svg.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{sz}" height="{sz}" rx="1.8" fill="{fill}"{cls}/>'
                )

    day_labels = (
        f'<text x="54" y="{gy + 1*(sz+gap) + 8:.1f}" text-anchor="end" fill="{TEXT_MUTED}" font-size="10" font-family="{FONT_MONO}">Mon</text>'
        f'<text x="54" y="{gy + 3*(sz+gap) + 8:.1f}" text-anchor="end" fill="{TEXT_MUTED}" font-size="10" font-family="{FONT_MONO}">Wed</text>'
        f'<text x="54" y="{gy + 5*(sz+gap) + 8:.1f}" text-anchor="end" fill="{TEXT_MUTED}" font-size="10" font-family="{FONT_MONO}">Fri</text>'
    )
    first_date = _fmt_date(days[0]["date"]) if days else ""
    legend_y = 172
    legend_svg = (
        f'<rect x="64" y="{legend_y - 8}" width="9" height="9" rx="1.8" fill="none" stroke="{TEXT_WHITE}" stroke-width="1.2" class="stk"/>'
        f'<text x="80" y="{legend_y}" fill="{TEXT_DIM}" font-size="11" font-family="{FONT_MONO}">longest streak</text>'
        f'<text x="560" y="{legend_y}" fill="{TEXT_MUTED}" font-size="10.5" font-family="{FONT_MONO}">Less</text>'
        + "".join(
            f'<rect x="{592 + i*11}" y="{legend_y - 8}" width="8.5" height="8.5" rx="1.6" fill="{col}"/>'
            for i, col in enumerate(GREEN_LEVELS)
        )
        + f'<text x="652" y="{legend_y}" fill="{TEXT_MUTED}" font-size="10.5" font-family="{FONT_MONO}">More</text>'
        + f'<text x="64" y="206" fill="{TEXT_WHITE}" font-size="13" font-family="{FONT_MONO}">{data["total_contributions"]} contributions in the last year</text>'
    )

    sx = 708
    sidebar = f"""  <line x1="690" y1="54" x2="690" y2="220" stroke="{BORDER}" stroke-width="1"/>
  <text x="{sx}" y="70" fill="{TEXT_DIM}" font-size="11.5" font-family="{FONT_MONO}">Total contributions</text>
  <text x="{sx}" y="94" fill="{TEXT_WHITE}" font-size="22" font-weight="700" font-family="{FONT_MONO}">{data['total_contributions']}</text>
  <text x="{sx}" y="110" fill="{TEXT_MUTED}" font-size="10" font-family="{FONT_MONO}">{escape(first_date)} - Present</text>

  <text x="{sx}" y="136" fill="{TEXT_DIM}" font-size="11.5" font-family="{FONT_MONO}">Current streak</text>
  <text x="{sx}" y="159" fill="{TEXT_WHITE}" font-size="20" font-weight="700" font-family="{FONT_MONO}">{streaks['current']} days</text>
  <text x="{sx}" y="174" fill="{TEXT_MUTED}" font-size="9.5" font-family="{FONT_MONO}">{escape(streaks['current_range'])}</text>

  <text x="{sx}" y="200" fill="{TEXT_DIM}" font-size="11.5" font-family="{FONT_MONO}">Longest streak</text>
  <text x="{sx}" y="222" fill="{ACCENT_GREEN}" font-size="20" font-weight="700" font-family="{FONT_MONO}">{streaks['longest']} days</text>
  <text x="{sx}" y="236" fill="{TEXT_MUTED}" font-size="9.5" font-family="{FONT_MONO}">{escape(streaks['longest_range'])}</text>"""

    body = f"""  <rect width="{W}" height="{H}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  {_card_icon(24, 20)}
  <text x="52" y="32" fill="{TEXT_WHITE}" font-size="18" font-weight="700" font-family="{FONT_SANS}">Contributions</text>
  <text x="186" y="32" fill="{TEXT_DIM}" font-size="13" font-family="{FONT_MONO}">last 12 months</text>
  {"".join(months_svg)}
  {day_labels}
  {"".join(cells_svg)}
  {legend_svg}
{sidebar}"""
    return _svg_wrap(W, H, css, body, "Contributions — last 12 months")


# ---------------------------------------------------------------------------
# 6. PROJECTS HEADER + 4 CLICKABLE CARDS (running dot bar + spinning 3x3 mosaic)
# ---------------------------------------------------------------------------

def render_projects_header() -> str:
    W, H = 900, 50
    dot_css = [f".p{i} {{ animation: runner 2.4s ease-in-out {round(-2.4 + i*0.08, 3)}s infinite; }}" for i in range(28)]
    css = f"""
    @keyframes runner {{
      0%, 100% {{ fill: #12281d; }}
      35%      {{ fill: #26a641; }}
      50%      {{ fill: #39d353; }}
      65%      {{ fill: #006d32; }}
    }}
    {" ".join(dot_css)}
    """
    dots = "".join(
        f'<rect x="{560 + i*11}" y="21" width="7.5" height="7.5" rx="1.6" fill="#12281d" class="p{i}"/>'
        for i in range(28)
    )
    body = f"""  <rect width="{W}" height="{H}" rx="12" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  {_card_icon(24, 18)}
  <text x="52" y="30" fill="{TEXT_WHITE}" font-size="18" font-weight="700" font-family="{FONT_SANS}">Projects</text>
  <text x="136" y="30" fill="{TEXT_DIM}" font-size="13" font-family="{FONT_MONO}">click a card to open it</text>
  {dots}"""
    return _svg_wrap(W, H, css, body, "Projects — click a card to open it")


def render_project_card(entry: dict[str, Any], repo_info: dict[str, Any], seed_idx: int) -> str:
    W, H = 442, 132
    cells_css = [f".c{k} {{ animation: cellFlip 2.8s ease-in-out {round(k*0.24, 2)}s infinite; }}" for k in range(9)]
    css = f"""
    @keyframes cellFlip {{
      0%, 100% {{ fill: #0e4429; }}
      45%      {{ fill: #39d353; }}
      70%      {{ fill: #26a641; }}
    }}
    @keyframes borderPulse {{
      0%, 100% {{ stroke: #162d22; }}
      50%      {{ stroke: #245739; }}
    }}
    .card {{ animation: borderPulse 4.5s ease-in-out {round(seed_idx*0.6, 2)}s infinite; }}
    {" ".join(cells_css)}
    """
    name = repo_info.get("name", entry["repo"])
    lang = repo_info.get("language", "JavaScript")
    lang_col = repo_info.get("lang_color", LANG_COLORS.get(lang, "#8b949e"))
    stars = int(repo_info.get("stars", 0))
    sub = entry.get("sub", "")
    url_display = f"github.com/{USERNAME.lower()}/{name}"

    badge_cells = []
    for r in range(3):
        for c in range(3):
            k = (r * 3 + c + seed_idx * 2) % 9
            badge_cells.append(
                f'<rect x="{390 + c*10}" y="{22 + r*10}" width="8" height="8" rx="1.6" fill="{GREEN_LEVELS[2]}" class="c{k}"/>'
            )

    body = f"""  <rect width="{W}" height="{H}" rx="12" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" class="card"/>
  <g transform="translate(22, 24)" fill="none" stroke="{ACCENT_GREEN}" stroke-width="1.6">
    <path d="M2 2h11v14l-5.5-3L2 16V2z"/>
  </g>
  <text x="46" y="38" fill="{TEXT_WHITE}" font-size="18" font-weight="700" font-family="{FONT_MONO}">{escape(name)}</text>
  <text x="46" y="58" fill="{TEXT_MUTED}" font-size="12" font-family="{FONT_MONO}">{escape(url_display)}</text>
  <text x="46" y="79" fill="{TEXT_DIM}" font-size="12.5" font-family="{FONT_SANS}">{escape(sub)}</text>
  {"".join(badge_cells)}
  <rect x="22" y="102" width="9" height="9" rx="2" fill="{lang_col}"/>
  <text x="38" y="111" fill="{TEXT_DIM}" font-size="12.5" font-family="{FONT_MONO}">{escape(lang)}</text>
  <text x="418" y="111" text-anchor="end" fill="{TEXT_DIM}" font-size="12.5" font-family="{FONT_MONO}">★ {stars}</text>"""
    return _svg_wrap(W, H, css, body, f"{name} — {sub}")


# ---------------------------------------------------------------------------
# 7. PILL BUTTONS (spinning 2x2 matrix + launching NE arrow) & FOOTER
# ---------------------------------------------------------------------------

def render_pill_button(label: str) -> str:
    W, H = 340, 74
    css = """
    @keyframes spin0 { 0%,100% { fill: #39d353; } 25%,75% { fill: #0e4429; } }
    @keyframes spin1 { 0%,50%,100% { fill: #0e4429; } 25% { fill: #39d353; } }
    @keyframes spin2 { 0%,25%,75%,100% { fill: #0e4429; } 50% { fill: #39d353; } }
    @keyframes spin3 { 0%,50%,100% { fill: #0e4429; } 75% { fill: #39d353; } }
    @keyframes launch { 0%,100% { opacity: 0.25; } 45% { opacity: 1; } }
    .s0 { animation: spin0 2.0s steps(1) infinite; }
    .s1 { animation: spin1 2.0s steps(1) infinite; }
    .s2 { animation: spin2 2.0s steps(1) infinite; }
    .s3 { animation: spin3 2.0s steps(1) infinite; }
    .a0 { animation: launch 1.6s ease-in-out 0.0s infinite; }
    .a1 { animation: launch 1.6s ease-in-out 0.16s infinite; }
    .a2 { animation: launch 1.6s ease-in-out 0.32s infinite; }
    .a3 { animation: launch 1.6s ease-in-out 0.48s infinite; }
    """
    logo = (
        f'<rect x="34" y="19" width="16" height="16" rx="4" fill="{GREEN_LEVELS[2]}" class="s0"/>'
        f'<rect x="54" y="19" width="16" height="16" rx="4" fill="{GREEN_LEVELS[3]}" class="s1"/>'
        f'<rect x="54" y="39" width="16" height="16" rx="4" fill="{GREEN_LEVELS[4]}" class="s2"/>'
        f'<rect x="34" y="39" width="16" height="16" rx="4" fill="{GREEN_LEVELS[3]}" class="s3"/>'
    )
    arrow_pts = [
        (0, 5, "a0"), (1, 4, "a0"), (2, 3, "a1"), (3, 2, "a2"),
        (4, 1, "a2"), (3, 0, "a3"), (4, 0, "a3"), (5, 0, "a3"),
        (5, 1, "a3"), (5, 2, "a3"),
    ]
    arrow = "".join(
        f'<rect x="{278 + c*6}" y="{21 + r*6}" width="4.5" height="4.5" rx="1" fill="{ACCENT_GREEN}" class="{cls}"/>'
        for c, r, cls in arrow_pts
    )
    body = f"""  <rect width="{W}" height="{H}" rx="16" fill="{BG_CARD}" stroke="{BORDER_INNER}" stroke-width="1.5"/>
  {logo}
  <text x="98" y="45" fill="{TEXT_WHITE}" font-size="25" font-weight="700" font-family="{FONT_MONO}">{escape(label)}</text>
  {arrow}"""
    return _svg_wrap(W, H, css, body, label)


def render_footer(data: dict[str, Any]) -> str:
    W, H = 900, 124
    bar_css = [f".f{i} {{ animation: load 3.2s ease-in-out {round(-3.2 + i*0.055, 3)}s infinite; }}" for i in range(52)]
    css = f"""
    @keyframes load {{
      0%, 100%  {{ fill: #0e2a1b; }}
      30%, 58%  {{ fill: #39d353; }}
      78%       {{ fill: #006d32; }}
    }}
    @keyframes okPulse {{
      0%, 100%  {{ opacity: 0.55; }}
      50%       {{ opacity: 1; }}
    }}
    @keyframes fcurBlink {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: 0; }} }}
    .ok {{ animation: okPulse 2.4s ease-in-out infinite; }}
    .fcur {{ animation: fcurBlink 1.0s steps(1) infinite; }}
    {" ".join(bar_css)}
    """
    squares = "".join(
        f'<rect x="{24 + i*16.4:.1f}" y="58" width="12.5" height="12.5" rx="2.5" fill="{GREEN_LEVELS[2]}" class="f{i}"/>'
        for i in range(52)
    )
    body = f"""  <rect width="{W}" height="{H}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5"/>
  <text x="24" y="40" font-size="16" font-family="{FONT_MONO}"><tspan fill="{ACCENT_GREEN}">$</tspan> <tspan fill="{TEXT_WHITE}">git push origin main</tspan></text>
  <rect x="242" y="26" width="8" height="16" rx="1" fill="{ACCENT_GREEN}" class="fcur"/>
  {squares}
  <text x="24" y="102" fill="{ACCENT_GREEN}" font-size="14" font-weight="600" font-family="{FONT_MONO}" class="ok">Everything up-to-date</text>
  <text x="876" y="102" text-anchor="end" fill="{TEXT_MUTED}" font-size="12.5" font-family="{FONT_MONO}">github.com/{escape(data['username'].lower())}</text>"""
    return _svg_wrap(W, H, css, body, "git push origin main — Everything up-to-date")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    avatar_path = OUT_DIR / "avatar_matrix.json"
    if avatar_path.exists():
        avatar_matrix = json.loads(avatar_path.read_text(encoding="utf-8"))
    else:
        avatar_matrix = [[(r + c) % 5 for c in range(24)] for r in range(24)]

    data = fetch_profile_data()
    streaks = compute_streaks(data["days"])

    files = {
        "hero.svg": render_hero(data, avatar_matrix),
        "about.svg": render_about(data, streaks),
        "stats.svg": render_stats(data),
        "languages.svg": render_languages(data),
        "contributions.svg": render_contributions(data, streaks),
        "projects-header.svg": render_projects_header(),
        "btn-github.svg": render_pill_button("GitHub"),
        "btn-linkedin.svg": render_pill_button("LinkedIn"),
        "footer.svg": render_footer(data),
    }

    for idx, entry in enumerate(PORTFOLIO_REPOS):
        info = data["repo_map"].get(
            entry["repo"],
            {"name": entry["repo"], "stars": 0, "language": "JavaScript", "lang_color": "#f1e05a"},
        )
        slug = entry["repo"].lower().replace("_", "-")
        files[f"project-{slug}.svg"] = render_project_card(entry, info, idx)

    for fname, content in files.items():
        (OUT_DIR / fname).write_text(content, encoding="utf-8")

    print(
        f"Generated {len(files)} animated matrix SVGs in {OUT_DIR} | "
        f"user={data['username']} repos={data['public_repos']} commits={data['commits']} "
        f"stars={data['stars']} contrib={data['total_contributions']} "
        f"streak={streaks['current']}d (longest {streaks['longest']}d)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
