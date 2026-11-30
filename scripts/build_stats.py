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

from illustrations import ART
from svg_kit import (GENERATED, W, env_token, esc, fmt, header, icon, load_profile, mix,
                     svg_open, text_w, wrap, write_both)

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
# ════════════════════════════════════════════════════════════════════════════
# Rendering
# ════════════════════════════════════════════════════════════════════════════
def weekly(days):
    d = last_year(days)
    return [sum(c for _, c in d[i:i + 7]) for i in range(0, len(d), 7)]


def hero(t, p, g):
    H = 330
    first, last = p["name"]
    out = [svg_open(W, H, f"{' '.join(p['name'])}, {p['title']}, {p['location']}", t)]
    out.append(f'<text x="0" y="13" class="cap">{esc(p["title"].upper())} · {esc(p["location"].upper())}</text>')
    out.append(f'<text x="{W}" y="13" text-anchor="end" class="cap">{esc(p["coords"])}</text>')
    out.append(f'<line x1="0" y1="24.5" x2="{W}" y2="24.5" class="ink"/>')
    out.append(f'<text x="-4" y="112" font-size="80" font-weight="700" letter-spacing="-.04em">{esc(first)}</text>')
    out.append(f'<text x="-4" y="190" font-size="80" font-weight="700" letter-spacing="-.04em">{esc(last)}<tspan class="ac">.</tspan></text>')

    # spec table
    sx, vx, y0, rh = 610, 700, 46, 27
    for k, (label, value) in enumerate(p["spec"]):
        y = y0 + k * rh
        if label:
            out.append(f'<text x="{sx}" y="{y+18}" class="cap">{esc(label)}</text>')
            if k:
                out.append(f'<line x1="{sx}" y1="{y+.5}" x2="{W}" y2="{y+.5}" class="hl"/>')
        out.append(f'<text x="{vx}" y="{y+18}" font-size="14">{esc(value)}</text>')
    out.append(f'<line x1="{sx}" y1="{y0+len(p["spec"])*rh+.5}" x2="{W}" y2="{y0+len(p["spec"])*rh+.5}" class="hl"/>')

    # signal trace: weekly contributions as a digital step waveform
    weeks = weekly(g["days"]) if g and g.get("days") else []
    base, amp, ty = 306, 52, 238
    total = sum(weeks)
    out.append(f'<text x="0" y="{ty}" class="cap">SIGNAL · GITHUB CONTRIBUTIONS PER WEEK · LAST 52 WEEKS</text>')
    out.append(f'<text x="{W}" y="{ty}" text-anchor="end" class="cap">{fmt(total)} TOTAL</text>')
    out.append(f'<line x1="0" y1="{base+.5}" x2="{W}" y2="{base+.5}" class="hl"/>')
    for i in range(0, 53, 4):
        x = i * W / 52
        out.append(f'<line x1="{x:.1f}" y1="{base}" x2="{x:.1f}" y2="{base+5}" class="hl"/>')
    if weeks:
        mx = max(weeks) or 1
        n = len(weeks)
        step = W / n
        d = f"M0,{base}"
        for i, w in enumerate(weeks):
            y = base - amp * (w / mx) ** .75
            d += f" V{y:.1f} H{(i+1)*step:.1f}"
        out.append(f'<path d="{d}" fill="none" stroke="{t["ink"]}" stroke-width="1.5" stroke-linejoin="miter"/>')
        ex, ey = W - 1, base - amp * (weeks[-1] / mx) ** .75
        out.append(f'<circle class="live" cx="{ex-3}" cy="{ey:.1f}" r="3.5" fill="{t["accent"]}"/>')
    out.append(f'<line x1="0" y1="{H-1.5}" x2="{W}" y2="{H-1.5}" class="ink"/>')
    return "\n".join(out + ["</svg>"])


def github_panel(t, g):
    days = last_year(g["days"])
    cur, longest, _ = streaks(g["days"])
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c > 0)
    nums = [(fmt(total), "", "Contributions, 12 mo"), (fmt(g["commits_year"]), "", "Commits, 12 mo"),
            (fmt(g["prs"]), "", "Pull requests"), (str(longest), "d", "Longest streak"), (fmt(g["stars"]), "", "Stars earned")]
    langs = [(n, b) for n, b, _ in g["languages"] if n not in IGNORE_LANGS]
    lt = sum(b for _, b in langs) or 1
    top = [(n, b / lt) for n, b in langs[:6]]
    if len(langs) > 6:
        top.append(("Other", sum(b for _, b in langs[6:]) / lt))

    H = 420
    updated = dt.datetime.utcnow().strftime("%d %b %Y").upper()
    out = [svg_open(W, H, f"GitHub: {total} contributions in the last year, longest streak {longest} days, " +
                    "languages " + ", ".join(f"{n} {v*100:.0f}%" for n, v in top), t),
           header(t, "05", "GitHub", f"updated {updated}")]
    cw = W / len(nums)
    for k, (v, unit, label) in enumerate(nums):
        x = k * cw + (0 if k == 0 else 18)
        if k:
            out.append(f'<line x1="{k*cw:.1f}" y1="44" x2="{k*cw:.1f}" y2="118" class="hl"/>')
        out.append(f'<text x="{x:.1f}" y="84" class="m" font-size="34" font-weight="600" letter-spacing="-.02em">{esc(v)}<tspan class="ac" font-size="22">{unit}</tspan></text>')
        out.append(f'<text x="{x:.1f}" y="108" font-size="12.5" class="mu">{label}</text>')

    # heatmap (GitHub layout: columns = weeks starting Sunday)
    hx, hy, cs, gp = 44, 160, 15, 3
    nz = sorted(c for _, c in days if c > 0)
    q = [nz[int(len(nz) * f)] if nz else 1 for f in (.25, .5, .75)]
    levels = [t["cell"]] + [mix(t["cell"], t["accent"], f) for f in (.32, .55, .78, 1.0)]

    def lvl(c):
        if c == 0:
            return 0
        return 1 if c <= q[0] else 2 if c <= q[1] else 3 if c <= q[2] else 4
    if days:
        start = dt.date.fromisoformat(days[0][0])
        offset = (start.weekday() + 1) % 7  # Sunday = 0
        seen_m = set()
        for i, (d, c) in enumerate(days):
            idx = i + offset
            col, row = divmod(idx, 7)
            x, y = hx + col * (cs + gp), hy + row * (cs + gp)
            out.append(f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="2" fill="{levels[lvl(c)]}"><title>{c} on {d}</title></rect>')
            dd = dt.date.fromisoformat(d)
            if dd.day <= 7 and row == 0 and (dd.year, dd.month) not in seen_m and col < 52:
                seen_m.add((dd.year, dd.month))
                out.append(f'<text x="{x}" y="{hy-9}" class="cap">{dd.strftime("%b").upper()}</text>')
        for r, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
            out.append(f'<text x="0" y="{hy + r*(cs+gp) + 11}" class="cap">{name}</text>')
    ly = hy + 7 * (cs + gp) + 22
    out.append(f'<text x="{hx}" y="{ly}" font-size="12.5" class="mu">{active} active days · current streak {cur}d · longest {longest}d</text>')
    lx = W - 5 * (cs + gp) - 48
    out.append(f'<text x="{lx-10}" y="{ly}" text-anchor="end" class="cap">LESS</text>')
    for k, c in enumerate(levels):
        out.append(f'<rect x="{lx + k*(cs+gp)}" y="{ly-12}" width="{cs}" height="{cs}" rx="2" fill="{c}"/>')
    out.append(f'<text x="{W}" y="{ly}" text-anchor="end" class="cap">MORE</text>')

    # languages: one stacked bar
    by = ly + 34
    out.append(f'<line x1="0" y1="{by-16.5}" x2="{W}" y2="{by-16.5}" class="hl"/>')
    out.append(f'<text x="0" y="{by+4}" class="cap">LANGUAGES</text>')
    bx0, bx1 = 120, W
    x = bx0
    shades = [t["accent"]] + [mix(t["page"], t["ink"], f) for f in (.9, .68, .5, .36, .25, .16)]
    for k, (n, f) in enumerate(top):
        w = (bx1 - bx0) * f
        out.append(f'<rect x="{x:.1f}" y="{by-6}" width="{max(w-2,1):.1f}" height="10" fill="{shades[k]}"/>')
        x += w
    x = bx0
    for k, (n, f) in enumerate(top):
        label = f"{n} {f*100:.1f}%"
        out.append(f'<rect x="{x:.1f}" y="{by+19}" width="8" height="8" fill="{shades[k]}"/>'
                   f'<text x="{x+14:.1f}" y="{by+27}" font-size="12.5">{esc(n)} <tspan class="m mu" font-size="11.5">{f*100:.1f}%</tspan></text>')
        x += text_w(label, 12.5) + 36
    return "\n".join(out + ["</svg>"])


def leetcode_panel(t, lc):
    total, solved = lc["total"], lc["solved"]
    H = 176
    out = [svg_open(W, H, f"LeetCode: {solved['All']} problems solved; Easy {solved['Easy']}, Medium {solved['Medium']}, Hard {solved['Hard']}; global rank {lc['ranking']}", t),
           header(t, "06", "Problem solving", f"leetcode.com/{lc['user']}")]
    out.append(f'<text x="-3" y="114" class="m" font-size="68" font-weight="600" letter-spacing="-.04em">{fmt(solved["All"])}</text>')
    out.append(f'<text x="0" y="142" font-size="13.5" font-weight="600">problems solved <tspan class="mu" font-weight="400">of {fmt(total["All"])}</tspan></text>')
    out.append(f'<text x="0" y="164" font-size="12.5" class="mu">Global rank <tspan class="m" fill="{t["ink"]}">#{lc["ranking"]:,}</tspan>'
               f'  ·  <tspan class="m" fill="{t["ink"]}">{len(lc["badges"])}</tspan> badges  ·  top 1% (A2SV)</text>')
    out.append(f'<line x1="400.5" y1="44" x2="400.5" y2="{H-4}" class="hl"/>')
    bx, bw = 520, 340
    for k, lvl in enumerate(("Easy", "Medium", "Hard")):
        y = 66 + k * 38
        frac = solved[lvl] / max(total[lvl], 1)
        out.append(f'<text x="432" y="{y+4}" class="cap">{lvl.upper()}</text>')
        out.append(f'<rect x="{bx}" y="{y-4}" width="{bw}" height="8" fill="{t["faint"]}"/>')
        out.append(f'<rect x="{bx}" y="{y-4}" width="{bw*frac:.1f}" height="8" fill="{t["accent"] if lvl=="Hard" else t["ink"]}"/>')
        out.append(f'<text x="{W}" y="{y+4}" text-anchor="end" class="m" font-size="12.5">{solved[lvl]}<tspan class="mu"> / {total[lvl]}</tspan></text>')
    return "\n".join(out + ["</svg>"])


def _art_bg(t, x, y, w, h, cid):
    return (f'<defs><pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse">'
            f'<circle cx="1" cy="1" r=".9" fill="{t["rule"]}"/></pattern>'
            f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath></defs>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#dots)"/>')


def _tech_row(t, x, y, pr, size=17):
    out = []
    for slug in pr["icons"]:
        out.append(icon(slug, x, y, size, t["muted"]))
        x += size + 14
    for tag in pr.get("tags", []):
        out.append(f'<text x="{x}" y="{y+size-4}" class="cap">{esc(tag)}</text>')
        x += text_w(tag, 11.5, True) * 1.2 + 14
    return "".join(out)


def featured_card(t, i, pr):
    Wc, H, split = 1000, 300, 400
    out = [svg_open(Wc, H, f"{pr['name']}: {pr['tagline']}", t)]
    out.append(_art_bg(t, split, 1, Wc - split - 1, H - 2, "art"))
    out.append(f'<g clip-path="url(#art)">{ART[pr["art"]](t, split, 0, Wc - split, H)}</g>')
    out.append(f'<line x1="{split-.5}" y1="0" x2="{split-.5}" y2="{H}" class="hl"/>')
    out.append(f'<rect x=".5" y=".5" width="{Wc-1}" height="{H-1}" rx="6" fill="none" stroke="{t["rule"]}"/>')
    out.append(f'<text x="28" y="40" class="cap">P.{i:02d}</text>')
    out.append(f'<rect x="76" y="31" width="8" height="8" fill="{t["accent"]}"/><text x="92" y="40" class="cap ac">{esc(pr["status"])}</text>')
    out.append(f'<text x="26" y="92" font-size="36" font-weight="700" letter-spacing="-.03em">{esc(pr["name"])}</text>')
    for j, ln in enumerate(wrap(pr["tagline"], 15, split - 60)[:2]):
        out.append(f'<text x="28" y="{122+j*21}" font-size="15" class="mu">{esc(ln)}</text>')
    fy = 176
    for k, (lab, val) in enumerate(pr["facts"]):
        y = fy + k * 26
        out.append(f'<line x1="28" y1="{y-17.5}" x2="{split-28}" y2="{y-17.5}" class="hl"/>')
        out.append(f'<text x="28" y="{y}" class="cap">{esc(lab)}</text><text x="120" y="{y}" font-size="13">{esc(val)}</text>')
    out.append(_tech_row(t, 28, H - 42, pr, 18))
    return "\n".join(out + ["</svg>"])


def project_card(t, i, pr, live):
    Wc, H, ah = 495, 280, 176
    out = [svg_open(Wc, H, f"{pr['name']}: {pr['tagline']}", t)]
    out.append(_art_bg(t, 1, 1, Wc - 2, ah - 1, "art"))
    out.append(f'<g clip-path="url(#art)">{ART[pr["art"]](t, 0, 0, Wc, ah)}</g>')
    out.append(f'<line x1="0" y1="{ah-.5}" x2="{Wc}" y2="{ah-.5}" class="hl"/>')
    out.append(f'<rect x=".5" y=".5" width="{Wc-1}" height="{H-1}" rx="6" fill="none" stroke="{t["rule"]}"/>')
    out.append(f'<text x="20" y="{ah+30}" font-size="18" font-weight="600" letter-spacing="-.01em">{esc(pr["name"])}</text>')
    if pr.get("status"):
        label = pr.get("linklabel") or pr["status"]
        lw = len(label) * 11.5 * .722
        out.append(f'<rect x="{Wc-20-lw-14:.1f}" y="{ah+20}" width="7" height="7" fill="{t["accent"]}"/>'
                   f'<text x="{Wc-20}" y="{ah+29}" text-anchor="end" class="cap ac">{esc(label)}</text>')
    else:
        stat = f"   ★ {live['stars']}" if live is not None else ""
        out.append(f'<text x="{Wc-20}" y="{ah+29}" text-anchor="end" class="cap">P.{i:02d}{stat}</text>')
    out.append(f'<text x="20" y="{ah+52}" font-size="13.5" class="mu">{esc(pr["tagline"])}</text>')
    out.append(_tech_row(t, 20, H - 34, pr, 16))
    return "\n".join(out + ["</svg>"])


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
        write_both(GENERATED, "hero", hero, p, gh)
        if gh["days"]:
            write_both(GENERATED, "github", github_panel, gh)
    elif not (GENERATED / "hero-dark.svg").exists():
        write_both(GENERATED, "hero", hero, p, None)
    for i, pr in enumerate(p["projects"], 1):
        live = (gh or {}).get("repos", {}).get(pr.get("repo")) if pr.get("repo") else None
        if pr.get("repo") and live is None and (GENERATED / f"project-{i}-dark.svg").exists():
            continue  # keep last good card
        if pr.get("featured"):
            write_both(GENERATED, f"project-{i}", featured_card, i, pr)
        else:
            write_both(GENERATED, f"project-{i}", project_card, i, pr, live)
    try:
        write_both(GENERATED, "leetcode", leetcode_panel, fetch_leetcode(p["leetcode"]))
    except Exception as e:  # noqa: BLE001
        print(f"! LeetCode fetch failed ({e!r}); keeping previous card", file=sys.stderr)


if __name__ == "__main__":
    main()
