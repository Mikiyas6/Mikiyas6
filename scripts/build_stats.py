"""Fetch live GitHub + LeetCode data and render the analytics SVGs.

    GH_TOKEN=... python3 scripts/build_stats.py     # full data via GraphQL
    python3 scripts/build_stats.py                  # public fallback (REST + calendar page)

Each card is rendered independently: if a data source fails, the previously
committed SVG is left untouched instead of being replaced by an empty card.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import sys
import urllib.request
from collections import defaultdict

from svg_kit import (C, GENERATED, card_frame, chip, env_token, esc, fmt_num, grad_defs,
                     load_profile, ring, svg_open, text_w, wrap, write)

UA = {"User-Agent": "profile-readme-builder"}
LANG_COLORS = {"JavaScript": "#F1E05A", "TypeScript": "#3178C6", "Python": "#3572A5", "Dart": "#00B4AB",
               "CSS": "#663399", "HTML": "#E34C26", "C++": "#F34B7D", "C": "#555555", "Go": "#00ADD8",
               "Java": "#B07219", "CMake": "#DA3434", "Jupyter Notebook": "#DA5B0B", "Swift": "#F05138",
               "Kotlin": "#A97BFF", "Shell": "#89E051", "SCSS": "#C6538C"}
IGNORE_LANGS = {"CMake", "C++", "Swift", "C", "Objective-C", "Kotlin", "Ruby"}  # Flutter platform scaffolding


# ════════════════════════════════════════════════════════════════════════════
# Fetching
# ════════════════════════════════════════════════════════════════════════════
def http(url, data=None, headers=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def gql(token, query, variables=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    res = json.loads(http("https://api.github.com/graphql", body,
                          {"Authorization": f"bearer {token}", "Content-Type": "application/json"}))
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    return res["data"]


def fetch_github_graphql(login, token):
    repos, cursor = [], None
    base = None
    while True:
        d = gql(token, """
        query($login:String!, $cursor:String){ user(login:$login){
          name login createdAt followers{totalCount}
          pullRequests{totalCount} issues{totalCount}
          repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
          contributionsCollection{ contributionYears totalCommitContributions totalPullRequestContributions
             totalIssueContributions totalPullRequestReviewContributions restrictedContributionsCount }
          repositories(first:100, after:$cursor, ownerAffiliations:OWNER, isFork:false){
            totalCount pageInfo{hasNextPage endCursor}
            nodes{ name stargazerCount forkCount isPrivate
              primaryLanguage{name color}
              languages(first:12, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{name color} } } } } } }""",
                {"login": login, "cursor": cursor})["user"]
        base = base or d
        repos += d["repositories"]["nodes"]
        if not d["repositories"]["pageInfo"]["hasNextPage"]:
            break
        cursor = d["repositories"]["pageInfo"]["endCursor"]

    # all-time calendar: one aliased query per contribution year
    years = base["contributionsCollection"]["contributionYears"]
    parts = []
    for y in years:
        parts.append(f'y{y}: contributionsCollection(from:"{y}-01-01T00:00:00Z", to:"{y}-12-31T23:59:59Z")'
                     "{ totalCommitContributions contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }")
    yd = gql(token, "query($login:String!){ user(login:$login){ %s } }" % " ".join(parts), {"login": login})["user"]
    days = {}
    commits_all = 0
    for y in years:
        c = yd[f"y{y}"]
        commits_all += c["totalCommitContributions"]
        for w in c["contributionCalendar"]["weeks"]:
            for day in w["contributionDays"]:
                days[day["date"]] = day["contributionCount"]

    langs = defaultdict(lambda: [0, None])
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            langs[n][0] += e["size"]
            langs[n][1] = e["node"]["color"]
    cc = base["contributionsCollection"]
    return {
        "name": base["name"], "login": base["login"], "since": base["createdAt"][:4],
        "followers": base["followers"]["totalCount"],
        "public_repos": base["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos),
        "commits_year": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "commits_all": commits_all,
        "prs": base["pullRequests"]["totalCount"],
        "issues": base["issues"]["totalCount"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "contributed_to": base["repositoriesContributedTo"]["totalCount"],
        "days": dict(sorted(days.items())),
        "languages": sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1]),
        "repos": {r["name"]: {"stars": r["stargazerCount"], "forks": r["forkCount"],
                              "lang": (r["primaryLanguage"] or {}).get("name"),
                              "color": (r["primaryLanguage"] or {}).get("color")} for r in repos},
        "source": "graphql",
    }


def fetch_github_public(login):
    """Token-less fallback: REST for profile/repos + the public calendar fragment."""
    u = json.loads(http(f"https://api.github.com/users/{login}"))
    repos = [r for r in json.loads(http(f"https://api.github.com/users/{login}/repos?per_page=100&type=owner")) if not r["fork"]]
    html = http(f"https://github.com/users/{login}/contributions")
    ids = dict(re.findall(r'data-date="([\d-]+)" id="([^"]+)"', html))
    id_to_date = {v: k for k, v in ids.items()}
    days = {}
    for for_id, label in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', html):
        if for_id in id_to_date:
            m = re.match(r"([\d,]+) contribution", label)
            days[id_to_date[for_id]] = int(m.group(1).replace(",", "")) if m else 0
    langs = defaultdict(lambda: [0, None])
    for r in repos:
        if r["language"]:
            langs[r["language"]][0] += max(r["size"], 1) * 1024
            langs[r["language"]][1] = LANG_COLORS.get(r["language"])
    return {
        "name": u["name"], "login": u["login"], "since": u["created_at"][:4],
        "followers": u["followers"], "public_repos": u["public_repos"],
        "stars": sum(r["stargazers_count"] for r in repos), "forks": sum(r["forks_count"] for r in repos),
        "commits_year": None, "commits_all": None, "prs": None, "issues": None, "reviews": None, "contributed_to": None,
        "days": dict(sorted(days.items())),
        "languages": sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1]),
        "repos": {r["name"]: {"stars": r["stargazers_count"], "forks": r["forks_count"], "lang": r["language"],
                              "color": LANG_COLORS.get(r["language"])} for r in repos},
        "source": "public",
    }


def fetch_leetcode(user):
    q = """query($u:String!){ allQuestionsCount{difficulty count}
      matchedUser(username:$u){ profile{ranking reputation} submitStatsGlobal{acSubmissionNum{difficulty count}} badges{displayName creationDate} }
      userContestRanking(username:$u){ rating topPercentage attendedContestsCount } }"""
    d = json.loads(http("https://leetcode.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(),
                        {"Content-Type": "application/json", "Referer": "https://leetcode.com", "User-Agent": "Mozilla/5.0"}))["data"]
    mu = d["matchedUser"]
    total = {x["difficulty"]: x["count"] for x in d["allQuestionsCount"]}
    solved = {x["difficulty"]: x["count"] for x in mu["submitStatsGlobal"]["acSubmissionNum"]}
    return {"user": user, "total": total, "solved": solved, "ranking": mu["profile"]["ranking"],
            "badges": mu["badges"], "contest": d.get("userContestRanking")}


# ════════════════════════════════════════════════════════════════════════════
# Derived metrics
# ════════════════════════════════════════════════════════════════════════════
def streaks(days: dict[str, int]):
    if not days:
        return 0, 0, None
    dates = sorted(days)
    longest = cur = 0
    best_end = None
    run = 0
    for d in dates:
        if days[d] > 0:
            run += 1
            if run > longest:
                longest, best_end = run, d
        else:
            run = 0
    # current: count back from today (today may still be 0 without breaking the streak)
    today = dt.date.fromisoformat(dates[-1])
    i = len(dates) - 1
    if days[dates[i]] == 0:
        i -= 1
    while i >= 0 and days[dates[i]] > 0:
        cur += 1
        i -= 1
    return cur, longest, best_end


def last_year(days: dict[str, int]):
    if not days:
        return []
    end = dt.date.fromisoformat(max(days))
    start = end - dt.timedelta(days=364)
    return [(d, c) for d, c in days.items() if dt.date.fromisoformat(d) >= start]


# ════════════════════════════════════════════════════════════════════════════
# Rendering
# ════════════════════════════════════════════════════════════════════════════
ICONS = {  # 16×16 stroke icons
    "star": "M8 1.8l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.6l-3.8 2 .7-4.3-3.1-3 4.3-.6z",
    "commit": "M1 8h4.2M10.8 8H15M8 5.2a2.8 2.8 0 1 1 0 5.6 2.8 2.8 0 0 1 0-5.6z",
    "pr": "M4 3.5v9M4 3.5a1.5 1.5 0 1 0 0-.01M4 12.5a1.5 1.5 0 1 0 0 .01M12 12.5V6.5a2 2 0 0 0-2-2H7M8.5 3 7 4.5 8.5 6M12 12.5a1.5 1.5 0 1 0 0 .01",
    "issue": "M8 1.5a6.5 6.5 0 1 1 0 13 6.5 6.5 0 0 1 0-13zM8 7.2a.8.8 0 1 1 0 1.6.8.8 0 0 1 0-1.6z",
    "repo": "M3 2.5h8.5a1 1 0 0 1 1 1v9.5H4a1 1 0 0 1-1-1zM3 11.5a1.5 1.5 0 0 1 1.5-1.5h8M6 5h4",
    "heart": "M8 13.5S2 10 2 5.8A3 3 0 0 1 8 4.4a3 3 0 0 1 6 1.4C14 10 8 13.5 8 13.5z",
    "fork": "M4.5 2.5v2a2 2 0 0 0 2 2h3a2 2 0 0 0 2-2v-2M8 6.5v4M4.5 2.5a1.2 1.2 0 1 0 0-.01M11.5 2.5a1.2 1.2 0 1 0 0-.01M8 12.5a1.2 1.2 0 1 0 0 .01",
    "people": "M5.5 7a2.3 2.3 0 1 0 0-4.6 2.3 2.3 0 0 0 0 4.6zM1.5 13.5c0-2.3 1.8-4 4-4s4 1.7 4 4M11 7a2 2 0 1 0 0-4M12 9.6c1.5.4 2.5 1.8 2.5 3.9",
    "review": "M2 3h12v8H6l-3 2.5V11H2zM5 7h6",
    "flame": "M8 14.5c2.8 0 4.5-1.9 4.5-4.4 0-3-2.6-4.4-3.3-7.6C7.5 4 6.8 5.6 7 7.3 5.8 6.8 5.2 5.8 5.1 4.8 3.9 6 3.5 7.6 3.5 10c0 2.6 1.7 4.5 4.5 4.5z",
    "calendar": "M2.5 3.5h11v10h-11zM2.5 6.5h11M5.5 1.8v3M10.5 1.8v3",
    "trophy": "M5 2.5h6v3.5a3 3 0 0 1-6 0zM5 3.5H2.5a2.5 2.5 0 0 0 2.6 3M11 3.5h2.5a2.5 2.5 0 0 1-2.6 3M8 9v2.5M5.5 13.5h5L10 11.5H6z",
}


def icon(name, x, y, color, scale=1.0):
    return (f'<path transform="translate({x},{y}) scale({scale})" d="{ICONS[name]}" fill="none" stroke="{color}" '
            f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')


def overview_card(g) -> str:
    W, H = 495, 300
    cur, longest, _ = streaks(g["days"])
    year_total = sum(c for _, c in last_year(g["days"]))
    all_total = sum(g["days"].values())
    rows = [
        ("star", "Total stars earned", g["stars"], "amber"),
        ("commit", "Commits (last 12 mo)", g["commits_year"], "cyan"),
        ("pr", "Pull requests", g["prs"], "violet"),
        ("issue", "Issues opened", g["issues"], "pink"),
        ("people", "Contributed to", g["contributed_to"], "green"),
        ("repo", "Public repositories", g["public_repos"], "orange"),
        ("heart", "Followers", g["followers"], "red"),
    ]
    out = [svg_open(W, H, f"GitHub stats for {g['login']}: " + ", ".join(f"{l} {fmt_num(v)}" for _, l, v, _ in rows)), "<defs>", grad_defs("o"), "</defs>"]
    out.append(card_frame(W, H, "o"))
    out.append(f'<text x="26" y="40" class="sans" font-size="17" font-weight="700" fill="{C["text"]}">{esc(g["name"] or g["login"])}\'s GitHub stats</text>')
    out.append(f'<text x="26" y="60" class="mono" font-size="11.5" fill="{C["dim"]}">on GitHub since {g["since"]}</text>')
    for k, (ic, label, val, col) in enumerate(rows):
        y = 86 + k * 29
        d = 0.1 + k * 0.08
        out.append(f'<g class="fade" style="animation-delay:{d:.2f}s">{icon(ic, 26, y-12, C[col])}'
                   f'<text x="52" y="{y}" class="sans" font-size="14" fill="{C["muted"]}">{label}</text>'
                   f'<text x="282" y="{y}" text-anchor="end" class="mono" font-size="14.5" font-weight="700" fill="{C["text"]}">{fmt_num(val)}</text></g>')
    # ring
    cx, cy = 392, 150
    out.append(f'<defs><linearGradient id="o-ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["violet"]}"/><stop offset="1" stop-color="{C["cyan"]}"/></linearGradient></defs>')
    out.append(ring(cx, cy, 64, 100, "url(#o-ring)", stroke=10, delay=0.2, dur=1.8))
    out.append(f'<text x="{cx}" y="{cy+2}" text-anchor="middle" class="sans" font-size="30" font-weight="800" fill="{C["text"]}">{fmt_num(all_total)}</text>')
    out.append(f'<text x="{cx}" y="{cy+22}" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="1" fill="{C["muted"]}">CONTRIBUTIONS</text>')
    out.append(f'<text x="{cx}" y="{cy+92}" text-anchor="middle" class="sans" font-size="12.5" fill="{C["muted"]}">'
               f'<tspan fill="{C["cyan"]}" font-weight="700">{fmt_num(year_total)}</tspan> in the last year</text>')
    out.append(f'<text x="{cx}" y="{cy+111}" text-anchor="middle" class="sans" font-size="12.5" fill="{C["muted"]}">'
               f'longest streak <tspan fill="{C["amber"]}" font-weight="700">{longest}d</tspan></text>')
    out.append("</svg>")
    return "\n".join(out)


def languages_card(g) -> str:
    W, H = 495, 300
    langs = [(n, b, c) for n, b, c in g["languages"] if n not in IGNORE_LANGS]
    total = sum(b for _, b, _ in langs) or 1
    top = langs[:7]
    rest = total - sum(b for _, b, _ in top)
    items = [(n, b / total * 100, c or LANG_COLORS.get(n, C["muted"])) for n, b, c in top]
    if rest > 0:
        items.append(("Other", rest / total * 100, C["dim"]))
    out = [svg_open(W, H, "Most used languages: " + ", ".join(f"{n} {p:.1f}%" for n, p, _ in items)), "<defs>", grad_defs("l"), "</defs>"]
    out.append(card_frame(W, H, "l"))
    out.append(f'<text x="26" y="40" class="sans" font-size="17" font-weight="700" fill="{C["text"]}">Most used languages</text>')
    out.append(f'<text x="26" y="60" class="mono" font-size="11.5" fill="{C["dim"]}">by bytes across {g["public_repos"]} repositories</text>')
    cx, cy, r, sw = 118, 175, 70, 26
    circ = 2 * math.pi * r
    acc = 0.0
    for k, (n, pct, col) in enumerate(items):
        seg = circ * pct / 100
        gapv = 2.5 if len(items) > 1 else 0
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="{sw}" '
                   f'stroke-dasharray="0 {circ:.2f}" stroke-dashoffset="{-acc:.2f}" transform="rotate(-90 {cx} {cy})">'
                   f'<animate attributeName="stroke-dasharray" from="0 {circ:.2f}" to="{max(seg-gapv,0.5):.2f} {circ:.2f}" begin="{0.15+k*0.12:.2f}s" dur=".7s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></circle>')
        acc += seg
    if items:
        out.append(f'<text x="{cx}" y="{cy-2}" text-anchor="middle" class="sans" font-size="22" font-weight="800" fill="{C["text"]}">{items[0][1]:.0f}%</text>')
        out.append(f'<text x="{cx}" y="{cy+17}" text-anchor="middle" class="sans" font-size="12" fill="{C["muted"]}">{esc(items[0][0])}</text>')
    lx, ly = 232, 92
    for k, (n, pct, col) in enumerate(items):
        y = ly + k * 25.5
        d = 0.2 + k * 0.08
        bw = 236 - 0
        out.append(f'<g class="fade" style="animation-delay:{d:.2f}s">'
                   f'<circle cx="{lx+5}" cy="{y-4}" r="5" fill="{col}"/>'
                   f'<text x="{lx+17}" y="{y}" class="sans" font-size="13" font-weight="600" fill="{C["text"]}">{esc(n)}</text>'
                   f'<text x="{lx+bw}" y="{y}" text-anchor="end" class="mono" font-size="12.5" fill="{C["muted"]}">{pct:.1f}%</text>'
                   f'<rect x="{lx+17}" y="{y+5}" width="{bw-17}" height="3" rx="1.5" fill="{C["line"]}"/>'
                   f'<rect x="{lx+17}" y="{y+5}" width="{max((bw-17)*pct/100,2):.1f}" height="3" rx="1.5" fill="{col}"/></g>')
    out.append("</svg>")
    return "\n".join(out)


def activity_card(g) -> str:
    W, H = 1000, 330
    days = last_year(g["days"])
    # weekly buckets
    weeks = [sum(c for _, c in days[i:i + 7]) for i in range(0, len(days), 7)]
    cur, longest, _ = streaks(g["days"])
    year_total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c > 0)
    best_day = max(days, key=lambda x: x[1]) if days else ("", 0)
    wd = [0] * 7
    for d, c in days:
        wd[dt.date.fromisoformat(d).weekday()] += c

    out = [svg_open(W, H, f"Contribution activity: {year_total} contributions in the last year, current streak {cur} days, longest {longest} days"),
           "<defs>", grad_defs("v"),
           f'<linearGradient id="v-area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["violet"]}" stop-opacity=".55"/><stop offset="1" stop-color="{C["cyan"]}" stop-opacity="0"/></linearGradient>',
           f'<linearGradient id="v-stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C["cyan"]}"/><stop offset=".5" stop-color="{C["violet"]}"/><stop offset="1" stop-color="{C["pink"]}"/></linearGradient>',
           f'<clipPath id="v-reveal"><rect x="0" y="0" width="0" height="{H}"><animate attributeName="width" from="0" to="{W}" dur="2.2s" begin=".2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".3 .6 .2 1"/></rect></clipPath>',
           "</defs>"]
    out.append(card_frame(W, H, "v"))
    out.append(f'<text x="28" y="42" class="sans" font-size="17" font-weight="700" fill="{C["text"]}">Contribution activity</text>')
    out.append(f'<text x="28" y="62" class="mono" font-size="11.5" fill="{C["dim"]}">weekly contributions · last 12 months</text>')

    # chart
    x0, x1, y0, y1 = 48, 650, 92, 282
    mx = max(weeks + [1])
    nice = max(4, int(math.ceil(mx / 4.0)) * 4)
    for k in range(5):
        v = nice * k / 4
        y = y1 - (y1 - y0) * k / 4
        out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{C["line"]}" stroke-dasharray="{"" if k==0 else "2 5"}"/>')
        out.append(f'<text x="{x0-10}" y="{y+4:.1f}" text-anchor="end" class="mono" font-size="10.5" fill="{C["dim"]}">{v:g}</text>')
    n = len(weeks)
    pts = [(x0 + (x1 - x0) * i / max(n - 1, 1), y1 - (y1 - y0) * w / nice) for i, w in enumerate(weeks)]
    if pts:
        # smooth path (Catmull-Rom → Bézier)
        def smooth(p):
            d = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
            for i in range(len(p) - 1):
                p0 = p[i - 1] if i else p[i]
                p1, p2 = p[i], p[i + 1]
                p3 = p[i + 2] if i + 2 < len(p) else p2
                c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(y1, p1[1] + (p2[1] - p0[1]) / 6))
                c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(y1, p2[1] - (p3[1] - p1[1]) / 6))
                d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
            return d
        line = smooth(pts)
        out.append(f'<g clip-path="url(#v-reveal)">'
                   f'<path d="{line} L{pts[-1][0]:.1f},{y1} L{pts[0][0]:.1f},{y1}Z" fill="url(#v-area)"/>'
                   f'<path d="{line}" fill="none" stroke="url(#v-stroke)" stroke-width="2.5" stroke-linejoin="round"/>')
        peak = max(range(n), key=lambda i: weeks[i])
        if weeks[peak] > 0:
            px, py = pts[peak]
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{C["bg1"]}" stroke="{C["pink"]}" stroke-width="2.5"/>'
                       f'<text x="{px:.1f}" y="{py-12:.1f}" text-anchor="middle" class="mono" font-size="11" font-weight="700" fill="{C["pink"]}">{weeks[peak]}</text>')
        out.append("</g>")
        # month labels
        seen = set()
        for i in range(0, len(days), 7):
            d = dt.date.fromisoformat(days[i][0])
            key = (d.year, d.month)
            if d.day <= 7 and key not in seen:
                seen.add(key)
                x = x0 + (x1 - x0) * (i // 7) / max(n - 1, 1)
                out.append(f'<text x="{x:.1f}" y="{y1+20}" text-anchor="middle" class="mono" font-size="10.5" fill="{C["dim"]}">{d.strftime("%b")}</text>')

    # right panel
    px = 690
    out.append(f'<line x1="{px-18}" y1="36" x2="{px-18}" y2="{H-36}" stroke="{C["line"]}"/>')
    stats = [("flame", "Current streak", f"{cur} days", "amber"), ("trophy", "Longest streak", f"{longest} days", "pink"),
             ("calendar", "Active days (12 mo)", f"{active}", "cyan"), ("commit", "Contributions (12 mo)", fmt_num(year_total), "violet")]
    for k, (ic, label, val, col) in enumerate(stats):
        cx_ = px + (k % 2) * 148
        cy_ = 46 + (k // 2) * 66
        out.append(f'<g class="fade" style="animation-delay:{.3+k*.1:.2f}s">{icon(ic, cx_, cy_, C[col])}'
                   f'<text x="{cx_+22}" y="{cy_+12}" class="sans" font-size="11.5" fill="{C["muted"]}">{label}</text>'
                   f'<text x="{cx_}" y="{cy_+40}" class="sans" font-size="22" font-weight="800" fill="{C["text"]}">{val}</text></g>')
    # weekday bars
    out.append(f'<text x="{px}" y="204" class="mono" font-size="11" letter-spacing="2" fill="{C["dim"]}">BY WEEKDAY</text>')
    mw = max(wd + [1])
    names = ["M", "T", "W", "T", "F", "S", "S"]
    for k in range(7):
        bx = px + k * 40
        bh = 66 * wd[k] / mw
        col = C["cyan"] if wd[k] == mw else C["violet"]
        out.append(f'<rect x="{bx}" y="{282-66}" width="24" height="66" rx="5" fill="{C["line"]}" fill-opacity=".6"/>')
        out.append(f'<rect x="{bx}" y="{282-bh:.1f}" width="24" height="{max(bh,0.1):.1f}" rx="5" fill="{col}" fill-opacity=".9">'
                   f'<animate attributeName="height" from="0" to="{max(bh,0.1):.1f}" begin="{.4+k*.06:.2f}s" dur=".8s" fill="freeze"/>'
                   f'<animate attributeName="y" from="282" to="{282-bh:.1f}" begin="{.4+k*.06:.2f}s" dur=".8s" fill="freeze"/></rect>')
        out.append(f'<text x="{bx+12}" y="300" text-anchor="middle" class="mono" font-size="10.5" fill="{C["dim"]}">{names[k]}</text>')
    out.append("</svg>")
    return "\n".join(out)


def leetcode_card(lc) -> str:
    W, H = 1000, 270
    total, solved = lc["total"], lc["solved"]
    pct = solved["All"] / max(total["All"], 1) * 100
    out = [svg_open(W, H, f"LeetCode {lc['user']}: {solved['All']} problems solved (Easy {solved['Easy']}, Medium {solved['Medium']}, Hard {solved['Hard']}), global rank {lc['ranking']}"),
           "<defs>", grad_defs("c"),
           f'<linearGradient id="c-ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["amber"]}"/><stop offset="1" stop-color="{C["orange"]}"/></linearGradient>',
           "</defs>"]
    out.append(card_frame(W, H, "c"))
    # logo-ish mark + header
    out.append(f'<g transform="translate(28,24)"><rect width="34" height="34" rx="9" fill="{C["amber"]}" fill-opacity=".14" stroke="{C["amber"]}" stroke-opacity=".5"/>'
               f'<text x="17" y="23" text-anchor="middle" class="mono" font-size="15" font-weight="800" fill="{C["amber"]}">LC</text></g>')
    out.append(f'<text x="74" y="40" class="sans" font-size="17" font-weight="700" fill="{C["text"]}">LeetCode · @{esc(lc["user"])}</text>')
    out.append(f'<text x="74" y="58" class="mono" font-size="11.5" fill="{C["dim"]}">live from leetcode.com · Top 1% problem solver</text>')

    cx, cy = 130, 165
    out.append(ring(cx, cy, 66, pct, "url(#c-ring)", stroke=11, delay=.2, dur=1.8))
    out.append(f'<text x="{cx}" y="{cy+4}" text-anchor="middle" class="sans" font-size="34" font-weight="800" fill="{C["text"]}">{fmt_num(solved["All"])}</text>')
    out.append(f'<text x="{cx}" y="{cy+26}" text-anchor="middle" class="mono" font-size="11" letter-spacing="1" fill="{C["muted"]}">SOLVED</text>')

    bx, bw = 250, 370
    for k, (lvl, col) in enumerate((("Easy", "green"), ("Medium", "amber"), ("Hard", "red"))):
        y = 106 + k * 52
        frac = solved[lvl] / max(total[lvl], 1)
        out.append(f'<text x="{bx}" y="{y}" class="sans" font-size="14" font-weight="700" fill="{C[col]}">{lvl}</text>')
        out.append(f'<text x="{bx+bw}" y="{y}" text-anchor="end" class="mono" font-size="13" fill="{C["muted"]}">'
                   f'<tspan fill="{C["text"]}" font-weight="700">{solved[lvl]}</tspan> / {total[lvl]}</text>')
        out.append(f'<rect x="{bx}" y="{y+10}" width="{bw}" height="9" rx="4.5" fill="{C["line"]}"/>')
        out.append(f'<rect x="{bx}" y="{y+10}" width="0" height="9" rx="4.5" fill="{C[col]}">'
                   f'<animate attributeName="width" from="0" to="{bw*frac:.1f}" begin="{.3+k*.15:.2f}s" dur="1.2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></rect>')

    # right stats
    rx = 672
    out.append(f'<line x1="{rx-22}" y1="36" x2="{rx-22}" y2="{H-36}" stroke="{C["line"]}"/>')
    tiles = [("Global rank", f"#{lc['ranking']:,}", "cyan"), ("Badges earned", str(len(lc["badges"])), "violet")]
    if lc.get("contest") and lc["contest"].get("rating"):
        tiles.append(("Contest rating", f"{lc['contest']['rating']:.0f}", "pink"))
    for k, (label, val, col) in enumerate(tiles[:2]):
        tx = rx + k * 150
        out.append(f'<text x="{tx}" y="96" class="sans" font-size="12" fill="{C["muted"]}">{label}</text>'
                   f'<text x="{tx}" y="126" class="sans" font-size="26" font-weight="800" fill="{C[col]}">{val}</text>')
    # highlight badges: longest streak badges first
    def prio(b):
        m = re.match(r"(\d+) Days", b["displayName"])
        return (0, -int(m.group(1))) if m else ((1, 0) if "Annual" in b["displayName"] else (2, 0))
    seen, picks = set(), []
    for b in sorted(lc["badges"], key=prio):
        key = re.sub(r"\s+20\d\d$", "", b["displayName"])
        if key not in seen:
            seen.add(key)
            picks.append(key)
    out.append(f'<text x="{rx}" y="170" class="mono" font-size="11" letter-spacing="2" fill="{C["dim"]}">TOP BADGES</text>')
    tx, ty = rx, 182
    for k, b in enumerate(picks[:4]):
        s, w = chip(tx, ty, b, ["amber", "violet", "cyan", "pink"][k], size=11.5, h=24)
        if tx + w > W - 24:
            tx, ty = rx, ty + 32
            s, w = chip(tx, ty, b, ["amber", "violet", "cyan", "pink"][k], size=11.5, h=24)
        out.append(s)
        tx += w + 8
    out.append("</svg>")
    return "\n".join(out)


GLYPHS = {
    "fork": '<path d="M9 4v7a3 3 0 0 0 6 0V4M12 4v20M24 4c-3 0-4 4-4 8s1 5 4 5v7" />',
    "chat": '<path d="M4 6h20v13H12l-5 4v-4H4z"/><path d="M9 11h10M9 15h6"/>',
    "phone": '<rect x="8" y="3" width="12" height="22" rx="3"/><path d="M12 21h4"/>',
    "brackets": '<path d="M10 4H7v8l-3 2 3 2v8h3M18 4h3v8l3 2-3 2v8h-3"/>',
    "chart": '<path d="M4 24h20M7 20v-6M12 20V8M17 20v-9M22 20V5"/>',
    "globe": '<circle cx="14" cy="14" r="10"/><path d="M4 14h20M14 4c3 3 4 6.5 4 10s-1 7-4 10c-3-3-4-6.5-4-10s1-7 4-10z"/>',
    "flower": '<circle cx="14" cy="11" r="3"/><path d="M14 8c0-4 4-4 4 0 4 0 4 4 0 4 0 4-4 4-4 0M14 8c0-4-4-4-4 0-4 0-4 4 0 4 0 4 4 4 4 0M14 14v10M14 20c2-2 5-2 6-1"/>',
    "box": '<path d="M4 9l10-5 10 5v10l-10 5-10-5zM4 9l10 5 10-5M14 14v10"/>',
}


def project_card(pr, live) -> str:
    W, H = 495, 212
    col = C[pr.get("color", "violet")]
    out = [svg_open(W, H, f"{pr['name']}: {pr['desc']}"), "<defs>", grad_defs("p"),
           f'<linearGradient id="p-top" x1="0" x2="1"><stop offset="0" stop-color="{col}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>',
           f'<radialGradient id="p-glow" cx="1" cy="0" r="1"><stop offset="0" stop-color="{col}" stop-opacity=".18"/><stop offset=".6" stop-color="{col}" stop-opacity="0"/></radialGradient>',
           "</defs>"]
    out.append(card_frame(W, H, "p"))
    out.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="url(#p-glow)"/>')
    out.append(f'<rect x="24" y="1" width="{W-48}" height="2.5" rx="1" fill="url(#p-top)"/>')
    out.append(f'<g transform="translate(24,24)"><rect width="46" height="46" rx="12" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".5"/>'
               f'<g transform="translate(9,9) scale(1)" fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{GLYPHS.get(pr.get("glyph","box"))}</g></g>')
    out.append(f'<text x="84" y="46" class="sans" font-size="19" font-weight="800" fill="{C["text"]}">{esc(pr["name"])}</text>')
    if pr.get("badge"):
        s, _ = chip(84 + text_w(pr["name"], 19, bold=True) + 10, 30, pr["badge"], pr.get("color", "violet"), size=10, h=19)
        out.append(s)
    meta = "github.com/" + "Mikiyas6/" + pr["repo"] if pr.get("repo") else "professional work · closed source"
    out.append(f'<text x="84" y="65" class="mono" font-size="11" fill="{C["dim"]}">{esc(meta)}</text>')
    for j, ln in enumerate(wrap(pr["desc"], 13.2, W - 50)[:3]):
        out.append(f'<text x="24" y="{98+j*19}" class="sans" font-size="13.2" fill="{C["muted"]}">{esc(ln)}</text>')
    tx = 24
    for t in pr["tags"]:
        s, w = chip(tx, 150, t, pr.get("color", "violet"), size=11, h=21)
        if tx + w > W - 20:
            break
        out.append(s)
        tx += w + 6
    # footer stats
    fy = 194
    if live:
        lang_col = live.get("color") or LANG_COLORS.get(live.get("lang"), C["muted"])
        out.append(f'<circle cx="30" cy="{fy-4}" r="5" fill="{lang_col}"/><text x="41" y="{fy}" class="sans" font-size="12" fill="{C["muted"]}">{esc(live.get("lang") or "—")}</text>')
        out.append(icon("star", W - 140, fy - 13, C["amber"], .85) + f'<text x="{W-122}" y="{fy}" class="mono" font-size="12" fill="{C["text"]}">{live["stars"]}</text>')
        out.append(icon("fork", W - 86, fy - 13, C["muted"], .85) + f'<text x="{W-68}" y="{fy}" class="mono" font-size="12" fill="{C["text"]}">{live["forks"]}</text>')
    else:
        out.append(f'<circle cx="30" cy="{fy-4}" r="4" fill="{C["green"]}" style="animation:pulse 1.8s infinite"/>'
                   f'<text x="41" y="{fy}" class="sans" font-size="12" fill="{C["muted"]}">In production</text>')
    out.append("</svg>")
    return "\n".join(out)


# ════════════════════════════════════════════════════════════════════════════
def main():
    p = load_profile()
    token = env_token()
    gh = None
    try:
        gh = fetch_github_graphql(p["github"], token) if token else fetch_github_public(p["github"])
    except Exception as e:  # noqa: BLE001
        print(f"! GitHub fetch failed ({e!r}); trying public fallback", file=sys.stderr)
        try:
            gh = fetch_github_public(p["github"])
        except Exception as e2:  # noqa: BLE001
            print(f"! public fallback failed too ({e2!r})", file=sys.stderr)
    if gh:
        print(f"GitHub data via {gh['source']}: {len(gh['days'])} days, {len(gh['languages'])} languages")
        write(GENERATED / "stats-overview.svg", overview_card(gh))
        write(GENERATED / "stats-languages.svg", languages_card(gh))
        if gh["days"]:
            write(GENERATED / "stats-activity.svg", activity_card(gh))
    for i, pr in enumerate(p["projects"]):
        live = (gh or {}).get("repos", {}).get(pr.get("repo")) if pr.get("repo") else None
        if pr.get("repo") and not live and (GENERATED / f"project-{i+1}.svg").exists():
            continue  # keep last good card
        write(GENERATED / f"project-{i+1}.svg", project_card(pr, live))
    try:
        write(GENERATED / "leetcode.svg", leetcode_card(fetch_leetcode(p["leetcode"])))
    except Exception as e:  # noqa: BLE001
        print(f"! LeetCode fetch failed ({e!r}); keeping previous card", file=sys.stderr)


if __name__ == "__main__":
    main()
