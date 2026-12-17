"""Resume-driven figures (impact, experience, stack, education, section headers).

    python3 scripts/build_static.py
"""
from __future__ import annotations

import datetime as dt

from svg_kit import (ASSETS, W, esc, header, icon, icon_title, load_profile, svg_open,
                     write_both)

TODAY = dt.date.today()


# ── 01 Impact: six big numerals ─────────────────────────────────────────────
def impact(t, p):
    items = p["impact"]["items"]
    H = 132
    cw = W / len(items)
    out = [svg_open(W, H, "Impact: " + "; ".join(f"{i.get('pre','')}{i['value']}{i['unit']} {i['label']}" for i in items), t),
           header(t, "03", "Impact", p["impact"]["caption"])]
    for k, it in enumerate(items):
        x = k * cw + (0 if k == 0 else 18)
        if k:
            out.append(f'<line x1="{k*cw:.1f}" y1="48" x2="{k*cw:.1f}" y2="{H-4}" class="hl"/>')
        pre = f'<tspan font-size="18" class="mu" font-weight="400">{esc(it["pre"])}</tspan>' if it.get("pre") else ""
        out.append(f'<text x="{x:.1f}" y="96" font-size="44" font-weight="600" letter-spacing="-.02em" class="m">'
                   f'{pre}{esc(it["value"])}<tspan class="ac" font-size="28">{esc(it["unit"])}</tspan></text>')
        out.append(f'<text x="{x:.1f}" y="124" font-size="13.5" font-weight="600">{esc(it["label"])}</text>')
    return "\n".join(out + ["</svg>"])


# ── 02 Experience: Gantt over a time axis ───────────────────────────────────
def months(s: str) -> int:
    y, m = s.split("-")
    return int(y) * 12 + int(m) - 1


def fmt_month(s):
    if not s:
        return "now"
    y, m = s.split("-")
    return dt.date(int(y), int(m), 1).strftime("%b %Y")


def experience(t, p):
    rows = p["experience"]
    first_year = min(int(r["start"][:4]) for r in rows)
    a0 = first_year * 12
    a1 = (TODAY.year + 1) * 12
    x0, x1 = 448, W - 2
    top, rh = 70, 56
    H = top + len(rows) * rh + 8
    now_m = TODAY.year * 12 + TODAY.month - 1 + TODAY.day / 31

    def X(m):
        return x0 + (m - a0) / (a1 - a0) * (x1 - x0)

    out = [svg_open(W, H, "Experience: " + "; ".join(f"{r['role']}, {r['org']} ({fmt_month(r['start'])} to {fmt_month(r['end'])})" for r in rows), t),
           header(t, "04", "Experience", f"{first_year} — now")]
    for y in range(first_year, TODAY.year + 2):
        gx = X(y * 12)
        out.append(f'<line x1="{gx:.1f}" y1="44" x2="{gx:.1f}" y2="{H-6}" class="hl" stroke-dasharray="2 4"/>')
        if y <= TODAY.year:
            out.append(f'<text x="{gx+6:.1f}" y="54" class="cap">{y}</text>')
    nx = X(now_m)
    out.append(f'<line x1="{nx:.1f}" y1="40" x2="{nx:.1f}" y2="{H-6}" stroke="{t["accent"]}" stroke-width="1"/>')
    out.append(f'<text x="{nx-6:.1f}" y="54" text-anchor="end" class="cap ac">NOW</text>')

    for k, r in enumerate(rows):
        y = top + k * rh
        cur = r["end"] is None
        out.append(f'<text x="0" y="{y+16}" font-size="14.5" font-weight="600">{esc(r["role"])}</text>')
        out.append(f'<text x="0" y="{y+35}" font-size="12.5" class="mu">{esc(r["org"])} · {esc(r["where"])}</text>')
        out.append(f'<text x="{x0-28}" y="{y+35}" text-anchor="end" class="m mu" font-size="11">'
                   f'{fmt_month(r["start"])} – {fmt_month(r["end"])}</text>')
        bx0 = X(months(r["start"]))
        bx1 = nx if cur else X(months(r["end"]) + 1)
        bw = max(bx1 - bx0, 4)
        col = t["accent"] if cur else t["ink"]
        out.append(f'<rect x="{bx0:.1f}" y="{y+18}" width="{bw:.1f}" height="8" fill="{col}"/>')
        if k < len(rows) - 1:
            out.append(f'<line x1="0" y1="{y+rh-6.5}" x2="{x0-28}" y2="{y+rh-6.5}" class="hl"/>')
    return "\n".join(out + ["</svg>"])


# ── 02 Stack: logo grid ─────────────────────────────────────────────────────
def stack(t, p):
    rows, daily, labels = p["stack"], set(p["daily"]), p.get("labels", {})
    lx, top, rh = 150, 34, 92
    per = max(len(r[1]) for r in rows)
    cw = (W - lx) / per
    H = top + len(rows) * rh
    out = [svg_open(W, H, "Stack: " + ", ".join(icon_title(i) for _, items in rows for i in items), t),
           header(t, "02", "Stack", "")]
    # legend in caption slot
    out.append(f'<rect x="{W-118}" y="5" width="8" height="8" fill="{t["accent"]}"/><text x="{W}" y="13" text-anchor="end" class="cap">DAILY DRIVER</text>')
    for r, (cat, items) in enumerate(rows):
        y = top + r * rh
        out.append(f'<text x="0" y="{y+rh/2+2:.0f}" class="cap">{esc(cat.upper())}</text>')
        for k, slug in enumerate(items):
            cx = lx + k * cw + cw / 2
            col = t["accent"] if slug in daily else t["ink"]
            out.append(icon(slug, cx - 17, y + 16, 34, col))
            out.append(f'<text x="{cx:.1f}" y="{y+72}" text-anchor="middle" class="cap" style="font-size:10.5px">'
                       f'{esc(labels.get(slug, icon_title(slug)).upper())}</text>')
        if r < len(rows) - 1:
            out.append(f'<line x1="0" y1="{y+rh-.5}" x2="{W}" y2="{y+rh-.5}" class="hl"/>')
    return "\n".join(out + ["</svg>"])


# ── 04 Work: header only (cards are generated with live stars) ──────────────
def work_header(t, p):
    n_prod = sum(1 for x in p["projects"] if x.get("status") and not x["status"].startswith("IN BUILD"))
    n_build = sum(1 for x in p["projects"] if x.get("status", "").startswith("IN BUILD"))
    n_open = sum(1 for x in p["projects"] if x.get("repo"))
    out = [svg_open(W, 34, "Selected work", t),
           header(t, "01", "Selected work", f"{n_prod} shipped · {n_build} in build · {n_open} open source")]
    return "\n".join(out + ["</svg>"])


def main():
    p = load_profile()
    print("Building static figures…")
    write_both(ASSETS, "impact", impact, p)
    write_both(ASSETS, "experience", experience, p)
    write_both(ASSETS, "stack", stack, p)
    write_both(ASSETS, "work", work_header, p)


if __name__ == "__main__":
    main()
