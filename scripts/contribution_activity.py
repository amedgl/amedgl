"""Render the last 31 days of GitHub contributions as a standalone SVG."""
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch_days():
    today = dt.datetime.now(dt.timezone.utc).date()
    end = today - dt.timedelta(days=1)
    start = end - dt.timedelta(days=30)
    payload = {
        "query": QUERY,
        "variables": {
            "login": "amedgl",
            "from": start.isoformat() + "T00:00:00Z",
            "to": end.isoformat() + "T23:59:59Z",
        },
    }
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Content-Type": "application/json",
            "User-Agent": "amedgl-profile-graph",
        },
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL returned errors: " + str(result["errors"]))
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = {day["date"]: day["contributionCount"] for week in weeks for day in week["contributionDays"]}
    dates = [(start + dt.timedelta(days=i)).isoformat() for i in range(31)]
    if not all(date in counts for date in dates):
        raise RuntimeError("Contribution calendar has missing dates; preserving previous graph.")
    return [(date, counts[date]) for date in dates]


def render(days):
    values = [count for _, count in days]
    maximum = max(4, ((max(values) + 3) // 4) * 4)
    left, right, top, bottom = 64, 894, 78, 231
    points = [
        (left + i * (right - left) / (len(days) - 1),
         bottom - count * (bottom - top) / maximum)
        for i, (_, count) in enumerate(days)
    ]
    line = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    area = f"{left},{bottom} {line} {right},{bottom}"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="290" viewBox="0 0 920 290" role="img" aria-labelledby="title desc">',
        '<title id="title">GitHub contribution activity</title>',
        f'<desc id="desc">{sum(values)} contributions over 31 completed UTC days, {days[0][0]} through {days[-1][0]}.</desc>',
        '<rect width="920" height="290" rx="12" fill="#0d1117" stroke="#30363d"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        '<text x="26" y="34" fill="#2dd4bf" font-size="20" font-weight="bold">GitHub contribution activity</text>',
        f'<text x="894" y="34" text-anchor="end" fill="#e6edf3" font-size="15">{sum(values):,} contributions</text>',
        '<text x="26" y="55" fill="#8b949e" font-size="11">Last 31 completed days · GitHub calendar</text>',
    ]
    for i in range(5):
        y = bottom - i * (bottom - top) / 4
        parts.append(f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" stroke="#30363d" stroke-dasharray="4 4"/>')
        parts.append(f'<text x="52" y="{y+4:.2f}" text-anchor="end" font-size="11" fill="#8b949e">{maximum*i//4}</text>')
    parts.extend([
        f'<polygon points="{area}" fill="#008f83" opacity=".22"/>',
        f'<polyline points="{line}" fill="none" stroke="#2dd4bf" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>',
    ])
    for (date, count), (x, y) in zip(days, points):
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#0d1117" stroke="#2dd4bf" stroke-width="1.5"><title>{date}: {count} contributions</title></circle>')
    for i in (0, 5, 10, 15, 20, 25, 30):
        x, _ = points[i]
        label = dt.date.fromisoformat(days[i][0]).strftime("%b %d")
        parts.append(f'<text x="{x:.2f}" y="254" fill="#8b949e" text-anchor="middle" font-size="11">{label}</text>')
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    output = Path("assets/contribution-activity.svg")
    svg = render(fetch_days())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")
