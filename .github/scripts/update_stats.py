#!/usr/bin/env python3
"""Fetch GitHub contributions via GraphQL and generate a tokyonight SVG activity graph."""

import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GH_USERNAME", "Lostshayan")
TOKEN = os.environ.get("GH_TOKEN", "")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "assets/activity-graph.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""


def fetch_contributions(username: str, token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Lostshayan-Profile-Stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    """Return (current_streak, longest_streak) from chronological contributionDays."""
    longest = 0
    running = 0
    for day in days:
        if day["contributionCount"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    # Current streak: allow today to have 0 commits if yesterday had > 0
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1

    return current, longest


def render_svg(stats: dict) -> str:
    cal = stats["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"]
    all_days = [d for w in weeks for d in w["contributionDays"]]
    current_streak, longest_streak = compute_streaks(all_days)

    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    max_week = max(weekly_totals) if weekly_totals and max(weekly_totals) > 0 else 1

    width = 840
    height = 240
    pad_x = 44
    chart_top = 82
    chart_bottom = 198
    chart_h = chart_bottom - chart_top
    chart_w = width - pad_x * 2

    n = max(len(weekly_totals), 1)
    points = []
    for i, val in enumerate(weekly_totals):
        x = pad_x + (i / max(n - 1, 1)) * chart_w
        y = chart_bottom - (val / max_week) * chart_h
        points.append((x, y))

    line_path = " ".join(
        f"{'M' if i == 0 else 'L'} {x:.1f} {y:.1f}" for i, (x, y) in enumerate(points)
    )
    area_path = f"{line_path} L {points[-1][0]:.1f} {chart_bottom} L {points[0][0]:.1f} {chart_bottom} Z"

    # Y-axis gridlines (3 levels)
    grid_lines = []
    for frac in (0.0, 0.5, 1.0):
        gy = chart_bottom - frac * chart_h
        gval = int(round(frac * max_week))
        grid_lines.append(
            f'<line x1="{pad_x}" y1="{gy:.1f}" x2="{width - pad_x}" y2="{gy:.1f}" '
            f'stroke="#1e293b" stroke-width="1" stroke-dasharray="4 4" />'
            f'<text x="{pad_x - 8}" y="{gy + 4:.1f}" text-anchor="end" '
            f'fill="#64748b" font-size="10" font-family="system-ui, -apple-system, sans-serif">{gval}</text>'
        )

    # Month labels along X-axis
    month_labels = []
    last_month = ""
    for i, w in enumerate(weeks):
        if not w["contributionDays"]:
            continue
        dt = datetime.strptime(w["contributionDays"][0]["date"], "%Y-%m-%d")
        m_label = dt.strftime("%b")
        if m_label != last_month and (i == 0 or i < len(weeks) - 2):
            x = pad_x + (i / max(n - 1, 1)) * chart_w
            month_labels.append(
                f'<text x="{x:.1f}" y="{chart_bottom + 20}" text-anchor="middle" '
                f'fill="#94a3b8" font-size="11" font-family="system-ui, -apple-system, sans-serif">{m_label}</text>'
            )
            last_month = m_label

    updated_str = datetime.now(timezone.utc).strftime("%b %d, %Y")
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#818cf8" />'
        for (x, y), val in zip(points, weekly_totals)
        if val > 0
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#6366f1" stop-opacity="0.45" />
      <stop offset="100%" stop-color="#6366f1" stop-opacity="0.02" />
    </linearGradient>
  </defs>
  <rect width="{width}" height="{height}" rx="12" fill="#0f172a" stroke="#1e293b" stroke-width="1.5" />

  <text x="{pad_x}" y="34" fill="#818cf8" font-size="17" font-weight="700" font-family="system-ui, -apple-system, sans-serif">
    {USERNAME}'s Contribution Activity (Past Year)
  </text>
  <text x="{pad_x}" y="54" fill="#94a3b8" font-size="12" font-family="system-ui, -apple-system, sans-serif">
    Total: {total} contributions  •  Current Streak: {current_streak}d  •  Longest Streak: {longest_streak}d
  </text>
  <text x="{width - pad_x}" y="34" text-anchor="end" fill="#64748b" font-size="11" font-family="system-ui, -apple-system, sans-serif">
    Updated {updated_str}
  </text>

  {''.join(grid_lines)}
  <path d="{area_path}" fill="url(#areaGrad)" />
  <path d="{line_path}" fill="none" stroke="#6366f1" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" />
  {dots}
  {''.join(month_labels)}
</svg>
"""


def main() -> None:
    if not TOKEN:
        raise SystemExit("GH_TOKEN is required")
    stats = fetch_contributions(USERNAME, TOKEN)
    svg = render_svg(stats)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUTPUT_PATH} (total={stats['contributionCalendar']['totalContributions']})")


if __name__ == "__main__":
    main()
