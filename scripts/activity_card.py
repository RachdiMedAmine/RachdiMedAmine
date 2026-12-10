"""Draws assets/activity.svg from your GitHub contribution data.

    python scripts/activity_card.py --user <login>      # needs GITHUB_TOKEN
    python scripts/activity_card.py --demo              # sample data, no network

The GitHub Action in .github/workflows/activity.yml runs this every day.
Private contributions are counted only when the token belongs to you
(a PROFILE_TOKEN secret) and "Private contributions" is switched on in your
GitHub profile settings.
"""

import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "activity.svg"
FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"

# December night palette
BG_TOP, BG_BOTTOM = "#081128", "#0b1835"
BORDER = "#1c3363"
TILE, TILE_BORDER = "#0c1a3a", "#1a3061"
TEXT, MUTED, SOFT = "#e8f0ff", "#7f97c2", "#a9bfe4"
ACCENT = "#8fc4ff"
LEVELS = ["#0f1d3d", "#173d73", "#2160b0", "#3f8fee", "#9fd0ff"]


# ---------------------------------------------------------------- data

def graphql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-activity-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]


CALENDAR = "contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } }"

OVERVIEW = f"""query($login: String!) {{
  user(login: $login) {{
    createdAt
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {{ totalCount }}
    contributionsCollection {{
      contributionYears
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      {CALENDAR}
    }}
  }}
}}"""

YEAR = f"""query($login: String!, $from: DateTime!, $to: DateTime!) {{
  user(login: $login) {{ contributionsCollection(from: $from, to: $to) {{ {CALENDAR} }} }}
}}"""


def flatten(calendar):
    return [d for w in calendar["weeks"] for d in w["contributionDays"]]


def fetch(login, token):
    now = dt.datetime.now(dt.timezone.utc)
    u = graphql(OVERVIEW, {"login": login}, token)["user"]
    if u is None:
        raise SystemExit(f"No GitHub user called {login!r}")
    cc = u["contributionsCollection"]

    years, all_days = [], {}
    for y in sorted(cc["contributionYears"]):
        start = dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc)
        end = min(dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), now)
        cal = graphql(YEAR, {"login": login, "from": start.isoformat(), "to": end.isoformat()}, token)
        cal = cal["user"]["contributionsCollection"]["contributionCalendar"]
        years.append((y, cal["totalContributions"]))
        for d in flatten(cal):
            all_days[d["date"]] = d["contributionCount"]

    return {
        "login": login,
        "member_since": int(u["createdAt"][:4]),
        "public_repos": u["repositories"]["totalCount"],
        "commits365": cc["totalCommitContributions"],
        "prs365": cc["totalPullRequestContributions"],
        "reviews365": cc["totalPullRequestReviewContributions"],
        "last_year": flatten(cc["contributionCalendar"]),
        "last_year_total": cc["contributionCalendar"]["totalContributions"],
        "years": years,
        "all_days": all_days,
    }


def demo():
    rng = random.Random(2026)
    today = dt.date.today()
    first_sunday = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    days, all_days = [], {}
    d = first_sunday
    while d <= today:
        wd = (d.weekday() + 1) % 7
        busy = 0.86 if wd not in (0, 6) else 0.35
        ramp = 0.55 + 0.45 * (d - first_sunday).days / 365
        n = 0 if rng.random() > busy * ramp else int(rng.expovariate(1 / (6 * ramp))) + 1
        days.append({"date": d.isoformat(), "contributionCount": n, "weekday": wd})
        all_days[d.isoformat()] = n
        d += dt.timedelta(days=1)
    total = sum(x["contributionCount"] for x in days)
    years = [(2019, 41), (2020, 118), (2021, 236), (2022, 402), (2023, 688), (2024, 1124), (2025, 1530),
             (2026, sum(v for k, v in all_days.items() if k.startswith("2026")))]
    return {
        "login": "demo", "member_since": 2019, "public_repos": 18,
        "commits365": int(total * 0.82), "prs365": 64, "reviews365": 37,
        "last_year": days, "last_year_total": total, "years": years, "all_days": all_days,
    }


def streaks(all_days):
    dates = sorted(all_days)
    longest = run = 0
    prev = None
    for k in dates:
        day = dt.date.fromisoformat(k)
        if all_days[k] > 0:
            run = run + 1 if prev and (day - prev).days == 1 and all_days[prev.isoformat()] > 0 else 1
            longest = max(longest, run)
        prev = day
    # current streak: today may still be empty, so start from yesterday in that case
    current, day = 0, dt.date.fromisoformat(dates[-1]) if dates else dt.date.today()
    if all_days.get(day.isoformat(), 0) == 0:
        day -= dt.timedelta(days=1)
    while all_days.get(day.isoformat(), 0) > 0:
        current += 1
        day -= dt.timedelta(days=1)
    return current, longest


# ---------------------------------------------------------------- drawing

def t(x, y, s, size, fill, weight=400, anchor="start", spacing=0, extra=""):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{ls}{extra}>{escape(str(s))}</text>')


def level(n, cuts):
    if n == 0:
        return 0
    return 1 + sum(n > c for c in cuts)


def render(data):
    W, H, P = 900, 736, 32
    inner = W - 2 * P
    out = []
    a = out.append

    current, longest = streaks(data["all_days"])
    active = sum(1 for d in data["last_year"] if d["contributionCount"] > 0)
    lifetime = sum(n for _, n in data["years"])

    # header
    a(f'<rect x="{P}" y="34" width="36" height="4" rx="2" fill="url(#accent)"/>')
    a(t(P, 64, "Engineering activity", 23, TEXT, 700))
    a(t(P, 86, "Public and private contributions on GitHub, refreshed daily", 12.5, MUTED))

    # stat tiles
    tiles = [
        (f"{lifetime:,}", "LIFETIME CONTRIBUTIONS"),
        (f"{data['last_year_total']:,}", "CONTRIBUTIONS · 365 DAYS"),
        (f"{data['commits365']:,}", "COMMITS · 365 DAYS"),
        (f"{active}", "ACTIVE DAYS · 365 DAYS"),
        (f"{current} days" if current != 1 else "1 day", "CURRENT STREAK"),
        (f"{longest} days" if longest != 1 else "1 day", "LONGEST STREAK"),
        (f"{data['prs365']:,}", "PULL REQUESTS · 365 DAYS"),
        (f"{data['member_since']}", "ON GITHUB SINCE"),
    ]
    gap, tw, th = 12, (inner - 36) / 4, 76
    for i, (value, label) in enumerate(tiles):
        x = P + (i % 4) * (tw + gap)
        y = 108 + (i // 4) * (th + gap)
        a(f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="11" fill="{TILE}" stroke="{TILE_BORDER}"/>')
        a(f'<circle cx="{x + 16:.1f}" cy="{y + 17}" r="2.4" fill="{ACCENT}" opacity="0.8"/>')
        a(t(x + 16, y + 47, value, 27, TEXT, 700))
        a(t(x + 16, y + 65, label, 9.8, MUTED, 600, spacing=1.1))

    # calendar heatmap
    top = 306
    a(t(P, top, "Contribution calendar", 13.5, SOFT, 600))
    a(t(P + inner, top, f"{data['last_year_total']:,} contributions in the last year", 12, MUTED, anchor="end"))
    days = data["last_year"]
    nonzero = sorted(d["contributionCount"] for d in days if d["contributionCount"] > 0)
    cuts = [nonzero[int(len(nonzero) * q)] for q in (0.25, 0.5, 0.75)] if nonzero else [1, 2, 3]
    gx, gy = P + 30, top + 34
    weeks = (len(days) + days[0]["weekday"] + 6) // 7 if days else 53
    step = (inner - 30) / max(weeks, 53)
    cell = step - 3.4
    for lbl, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        a(t(P, gy + row * step + cell - 1.5, lbl, 10, MUTED))
    last_month = None
    col = 0
    for i, d in enumerate(days):
        if i and d["weekday"] == 0:
            col += 1
        date = dt.date.fromisoformat(d["date"])
        if date.day <= 7 and d["weekday"] == 0 and date.month != last_month and col < weeks - 1:
            a(t(gx + col * step, gy - 8, date.strftime("%b"), 10, MUTED))
            last_month = date.month
        lv = level(d["contributionCount"], cuts)
        a(f'<rect x="{gx + col * step:.1f}" y="{gy + d["weekday"] * step:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
          f'rx="2.6" fill="{LEVELS[lv]}"><title>{d["date"]}: {d["contributionCount"]}</title></rect>')
    ly = gy + 7 * step + 14
    lx = P + inner - 5 * 15 - 34
    a(t(lx - 8, ly + 9, "Less", 10, MUTED, anchor="end"))
    for i, c in enumerate(LEVELS):
        a(f'<rect x="{lx + i * 15}" y="{ly}" width="11" height="11" rx="2.4" fill="{c}"/>')
    a(t(lx + 5 * 15 + 4, ly + 9, "More", 10, MUTED))

    # yearly bars
    top2 = ly + 46
    a(t(P, top2, "Contributions by year", 13.5, SOFT, 600))
    years = data["years"]
    base = top2 + 150
    peak = max((n for _, n in years), default=1) or 1
    slot = inner / max(len(years), 1)
    bw = min(slot * 0.56, 48)
    this_year = dt.date.today().year
    a(f'<line x1="{P}" y1="{base + 0.5}" x2="{P + inner}" y2="{base + 0.5}" stroke="{TILE_BORDER}"/>')
    for i, (y, n) in enumerate(years):
        cx = P + slot * i + slot / 2
        h = max(2, 112 * n / peak)
        fill = "url(#barNow)" if y == this_year else "url(#bar)"
        a(f'<rect x="{cx - bw / 2:.1f}" y="{base - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="4" fill="{fill}"/>')
        a(t(cx, base - h - 7, f"{n:,}", 11, TEXT if y == this_year else SOFT, 600, anchor="middle"))
        a(t(cx, base + 17, y, 11, MUTED, anchor="middle"))
        if y == this_year:
            a(t(cx, base + 30, "so far", 9, ACCENT, anchor="middle"))

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    a(f'<line x1="{P}" y1="{H - 44.5}" x2="{P + inner}" y2="{H - 44.5}" stroke="{TILE_BORDER}" stroke-opacity="0.6"/>')
    a(t(P, H - 22, f"Counts follow GitHub's contribution rules. Updated {stamp}", 10.5, MUTED))

    # a little night sky in the corner
    rng = random.Random(7)
    sky = []
    for _ in range(26):
        sx, sy = rng.uniform(560, W - 20), rng.uniform(14, 92)
        sky.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{rng.choice([0.6, 0.8, 1.0, 1.3])}" '
                   f'fill="#dbe9ff" opacity="{rng.uniform(0.2, 0.7):.2f}"/>')
    moon = (f'<circle cx="{W - 66}" cy="52" r="15" fill="#e9f2ff" mask="url(#crescent)" opacity="0.9"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub engineering activity">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOTTOM}"/>
    </linearGradient>
    <radialGradient id="glow" cx="{W - 66}" cy="52" r="220" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#7fb0ff" stop-opacity="0.16"/><stop offset="1" stop-color="#7fb0ff" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#5aa8ff"/><stop offset="1" stop-color="#bfe0ff"/>
    </linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#4b95ee"/><stop offset="1" stop-color="#1b468c"/>
    </linearGradient>
    <linearGradient id="barNow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#b8dcff"/><stop offset="1" stop-color="#3f8fee"/>
    </linearGradient>
    <mask id="crescent">
      <circle cx="{W - 66}" cy="52" r="15" fill="#fff"/><circle cx="{W - 59}" cy="47" r="13" fill="#000"/>
    </mask>
  </defs>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="url(#bg)" stroke="{BORDER}"/>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="url(#glow)"/>
  {''.join(sky)}
  {moon}
  {chr(10).join('  ' + line for line in out)}
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_USER"))
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        data = demo()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not (args.user and token):
            raise SystemExit("Set --user (or GITHUB_USER) and GITHUB_TOKEN, or use --demo")
        data = fetch(args.user, token)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(data), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
