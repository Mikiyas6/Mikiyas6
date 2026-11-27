"""Resume-driven figures (impact, experience, stack, education, section headers).

    python3 scripts/build_static.py
"""
from __future__ import annotations

import datetime as dt

from svg_kit import (ASSETS, W, esc, header, load_profile, svg_open, text_w,
                     write_both)

TODAY = dt.date.today()


# ── 01 Impact: six big numerals ─────────────────────────────────────────────
def impact(t, p):
    items = p["impact"]["items"]
    H = 150
    cw = W / len(items)
    out = [svg_open(W, H, "Impact: " + "; ".join(f"{i.get('pre','')}{i['value']}{i['unit']} {i['label']}" for i in items), t),
           header(t, "01", "Impact", p["impact"]["caption"])]
    for k, it in enumerate(items):
        x = k * cw + (0 if k == 0 else 18)
        if k:
            out.append(f'<line x1="{k*cw:.1f}" y1="48" x2="{k*cw:.1f}" y2="{H-4}" class="hl"/>')
        pre = f'<tspan font-size="18" class="mu" font-weight="400">{esc(it["pre"])}</tspan>' if it.get("pre") else ""
        out.append(f'<text x="{x:.1f}" y="96" font-size="44" font-weight="600" letter-spacing="-.02em" class="m">'
                   f'{pre}{esc(it["value"])}<tspan class="ac" font-size="28">{esc(it["unit"])}</tspan></text>')
        out.append(f'<text x="{x:.1f}" y="124" font-size="13.5" font-weight="600">{esc(it["label"])}</text>')
        out.append(f'<text x="{x:.1f}" y="142" font-size="12" class="mu">{esc(it["sub"])}</text>')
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
           header(t, "02", "Experience", f"{first_year} — now")]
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


# ── 03 Stack: typeset table ─────────────────────────────────────────────────
def stack(t, p):
    rows = p["stack"]
    lx, rh, top = 190, 40, 30
    lines = []
    for cat, items, n_primary in rows:
        x, y_off, segs = lx, 0, []
        for i, it in enumerate(items):
            primary = i < n_primary
            w = text_w(it, 14.5, weight=600 if primary else 400)
            if x + w > W:
                x, y_off = lx, y_off + 22
            segs.append((x, y_off, it, primary))
            x += w + 26
        lines.append((cat, segs, y_off))
    H = top + sum(rh + yo for _, _, yo in lines) + 4
    out = [svg_open(W, H, "Stack: " + "; ".join(f"{c}: {', '.join(i)}" for c, i, _ in rows), t),
           header(t, "03", "Stack", "bold = daily drivers")]
    y = top
    for k, (cat, segs, yo) in enumerate(lines):
        out.append(f'<text x="0" y="{y+26}" class="cap">{esc(cat.upper())}</text>')
        for i, (x, dy, it, primary) in enumerate(segs):
            if i and dy == segs[i - 1][1]:
                out.append(f'<text x="{x-15:.1f}" y="{y+26+dy}" font-size="14.5" class="mu" opacity=".5">/</text>')
            attr = 'font-weight="600"' if primary else 'class="mu"'
            out.append(f'<text x="{x:.1f}" y="{y+26+dy}" font-size="14.5" {attr}>{esc(it)}</text>')
        y += rh + yo
        if k < len(lines) - 1:
            out.append(f'<line x1="0" y1="{y+.5}" x2="{W}" y2="{y+.5}" class="hl"/>')
    return "\n".join(out + ["</svg>"])


# ── 04 Work: header only (cards are generated with live stars) ──────────────
def work_header(t, p):
    n_prod = sum(1 for x in p["projects"] if x.get("status"))
    out = [svg_open(W, 34, "Selected work", t),
           header(t, "04", "Selected work", f"{len(p['projects'])} projects · {n_prod} in production")]
    return "\n".join(out + ["</svg>"])


# ── 07 Education & community ────────────────────────────────────────────────
def education(t, p):
    cols = [("Education", p["education"]), ("Community", p["community"])]
    cw, gap = 480, 40
    H = 58 + max(len(c[1]) for c in cols) * 58
    out = [svg_open(W, H, "Education and community: " + "; ".join(f"{e['title']}, {e['org']}" for _, es in cols for e in es), t),
           header(t, "07", "Education & community", "")]
    for ci, (label, entries) in enumerate(cols):
        x = ci * (cw + gap)
        out.append(f'<text x="{x}" y="52" class="cap">{label.upper()}</text>')
        for k, e in enumerate(entries):
            y = 62 + k * 58
            out.append(f'<text x="{x}" y="{y+18}" font-size="14.5" font-weight="600">{esc(e["title"])}</text>')
            out.append(f'<text x="{x}" y="{y+37}" font-size="12.5" class="mu">{esc(e["org"])}</text>')
            out.append(f'<text x="{x+cw}" y="{y+18}" text-anchor="end" class="m mu" font-size="11.5">{esc(e["when"])}</text>')
            if k < len(entries) - 1:
                out.append(f'<line x1="{x}" y1="{y+50.5}" x2="{x+cw}" y2="{y+50.5}" class="hl"/>')
    return "\n".join(out + ["</svg>"])


def main():
    p = load_profile()
    print("Building static figures…")
    write_both(ASSETS, "impact", impact, p)
    write_both(ASSETS, "experience", experience, p)
    write_both(ASSETS, "stack", stack, p)
    write_both(ASSETS, "work", work_header, p)
    write_both(ASSETS, "education", education, p)


if __name__ == "__main__":
    main()
