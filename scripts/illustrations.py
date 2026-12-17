"""Line-art illustrations for project cards.

Each function draws inside the box (x, y, w, h) using the theme `t`:
ink strokes on the page colour, one orange accent, no gradients.
"""
from __future__ import annotations

import math

from svg_kit import mix


def _g(t, body, sw=1.5):
    return (f'<g fill="none" stroke="{t["ink"]}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round">{body}</g>')


def _soft(t):
    return mix(t["page"], t["ink"], .14)


def phone(t, x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{t["page"]}"/>'
            f'<line x1="{x+w*.36}" y1="{y+11}" x2="{x+w*.64}" y2="{y+11}" stroke-width="3"/>')


def browser(t, x, y, w, h):
    dots = "".join(f'<circle cx="{x+12+i*10}" cy="{y+10}" r="2.6"/>' for i in range(3))
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{t["page"]}"/>'
            f'<line x1="{x}" y1="{y+20}" x2="{x+w}" y2="{y+20}"/>{dots}')


def bar(x, y, length, color, sw=3):
    return f'<line x1="{x}" y1="{y}" x2="{x+length}" y2="{y}" stroke="{color}" stroke-width="{sw}"/>'


def star(cx, cy, r, fill, stroke):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * .45
        pts.append(f"{cx + rr*math.cos(a):.1f},{cy + rr*math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'


def mountain(t, x, y, w, h, sun=True):
    out = f'<path d="M{x+4} {y+h-4} L{x+w*.38} {y+h*.42} L{x+w*.58} {y+h*.68} L{x+w*.72} {y+h*.52} L{x+w-4} {y+h-4}Z" fill="{_soft(t)}"/>'
    if sun:
        out += f'<circle cx="{x+w*.74}" cy="{y+h*.28}" r="{min(w,h)*.1:.1f}" fill="{t["accent"]}" stroke="{t["accent"]}"/>'
    return out


def arrow(x1, y, x2):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}"/><path d="M{x2-6} {y-5} L{x2} {y} L{x2-6} {y+5}"/>'


# ── featured ────────────────────────────────────────────────────────────────
def rateat(t, x, y, w, h):
    ink, mu, ac, soft = t["ink"], t["muted"], t["accent"], _soft(t)
    b = []
    bx, by = x + 40, y + 48
    b.append(browser(t, bx, by, 340, 212))
    # filters sidebar
    for i, k in enumerate((.7, .35, .55)):
        yy = by + 50 + i * 42
        b.append(bar(bx + 14, yy - 14, 40, soft, 3))
        b.append(f'<line x1="{bx+14}" y1="{yy}" x2="{bx+90}" y2="{yy}" stroke="{soft}" stroke-width="2"/>')
        b.append(f'<line x1="{bx+14}" y1="{yy}" x2="{bx+14+76*k}" y2="{yy}" stroke="{ac if i==0 else ink}" stroke-width="2"/>')
        b.append(f'<circle cx="{bx+14+76*k}" cy="{yy}" r="5" fill="{ac if i==0 else t["page"]}" stroke="{ac if i==0 else ink}"/>')
    b.append(f'<line x1="{bx+106}" y1="{by+20}" x2="{bx+106}" y2="{by+212}" stroke="{soft}"/>')
    # restaurant rows
    for i, rating in enumerate((5, 4, 4)):
        yy = by + 34 + i * 58
        b.append(f'<rect x="{bx+120}" y="{yy}" width="42" height="42" rx="4" fill="{soft}" stroke="none"/>')
        b.append(f'<circle cx="{bx+141}" cy="{yy+21}" r="12" stroke="{ink}"/><circle cx="{bx+141}" cy="{yy+21}" r="6" stroke="{ink}" stroke-width="1"/>')
        b.append(bar(bx + 176, yy + 10, 96 - i * 14, ink, 3))
        b.append(bar(bx + 176, yy + 22, 60, soft, 3))
        for s in range(5):
            b.append(star(bx + 180 + s * 13, yy + 36, 5, ac if s < rating else "none", ac if s < rating else soft))
        b.append(f'<text x="{bx+326}" y="{yy+14}" text-anchor="end" class="m" font-size="10.5" fill="{mu}" stroke="none">{["$","$$","$"][i]}</text>')
    # phone
    px, py = x + 410, y + 26
    b.append(phone(t, px, py, 140, 300))
    cx, cy = px + 70, py + 92
    circ = 2 * math.pi * 36
    b.append(f'<circle cx="{cx}" cy="{cy}" r="36" stroke="{soft}" stroke-width="6"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="36" stroke="{ac}" stroke-width="6" stroke-linecap="butt" stroke-dasharray="{circ*.92:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>')
    b.append(f'<text x="{cx}" y="{cy+5}" text-anchor="middle" class="m" font-size="15" font-weight="600" stroke="none">92%</text>')
    b.append(f'<text x="{cx}" y="{cy+56}" text-anchor="middle" class="cap" style="font-size:10px" stroke="none">MATCH</text>')
    b.append(bar(px + 22, cy + 80, 96, ink, 3))
    b.append(bar(px + 22, cy + 94, 64, soft, 3))
    b.append(f'<rect x="{px+18}" y="{py+230}" width="104" height="28" rx="14" fill="{ac}" stroke="none"/>')
    b.append(f'<text x="{px+70}" y="{py+248}" text-anchor="middle" class="m" font-size="10.5" font-weight="600" fill="{t["page"]}" stroke="none">LET\'S EAT</text>')
    return _g(t, "".join(b))


def chat(t, x, y, w, h):
    ink, ac, soft = t["ink"], t["accent"], _soft(t)
    b = []
    px, py = x + 40, y + 26
    b.append(phone(t, px, py, 150, 300))
    b.append(f'<rect x="{px+14}" y="{py+34}" width="96" height="28" rx="12"/>' + bar(px + 26, py + 48, 60, soft, 3))
    b.append(f'<rect x="{px+46}" y="{py+72}" width="90" height="28" rx="12" fill="{soft}" stroke="none"/>' + bar(px + 58, py + 86, 54, ink, 3))
    b.append(f'<rect x="{px+14}" y="{py+110}" width="80" height="28" rx="12"/>' + bar(px + 26, py + 124, 44, soft, 3))
    b.append(f'<rect x="{px+40}" y="{py+148}" width="96" height="80" rx="10" fill="{t["page"]}"/>')
    b.append(mountain(t, px + 40, py + 148, 96, 80))
    b.append(f'<rect x="{px+40}" y="{py+148}" width="96" height="80" rx="10"/>')
    # pipeline
    yy = y + 150
    boxes = [("PROMPT", x + 236, 96), ("MODEL", x + 370, 96), ("IMAGE", x + 504, 70)]
    for i, (label, bx, bw) in enumerate(boxes):
        b.append(f'<text x="{bx}" y="{yy-38}" class="cap" style="font-size:10px" stroke="none">{label}</text>')
        b.append(f'<rect x="{bx}" y="{yy-28}" width="{bw}" height="56" rx="6" fill="{t["page"]}"/>')
        if i < 2:
            b.append(arrow(bx + bw + 8, yy, boxes[i + 1][1] - 8))
    b.append(bar(x + 248, yy - 8, 64, ink, 3) + bar(x + 248, yy + 6, 44, soft, 3))
    nodes_l = [(x + 392, yy - 14 + i * 14) for i in range(3)]
    nodes_r = [(x + 444, yy - 7 + i * 14) for i in range(2)]
    for a in nodes_l:
        for c in nodes_r:
            b.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{c[0]}" y2="{c[1]}" stroke="{soft}" stroke-width="1"/>')
    for (nx, ny) in nodes_l + nodes_r:
        b.append(f'<circle cx="{nx}" cy="{ny}" r="4" fill="{t["page"]}"/>')
    b.append(f'<circle cx="{nodes_r[0][0]}" cy="{nodes_r[0][1]}" r="4" fill="{ac}" stroke="{ac}"/>')
    b.append(mountain(t, x + 508, yy - 24, 62, 48))
    return _g(t, "".join(b))


# ── cards ───────────────────────────────────────────────────────────────────
def lesson(t, x, y, w, h):
    ink, ac, soft = t["ink"], t["accent"], _soft(t)
    b = [phone(t, x + 70, y + 22, 130, 200)]
    code = [(0, 70), (1, 54), (2, 62), (2, 40), (1, 30), (0, 46), (1, 58)]
    for i, (ind, ln) in enumerate(code):
        col = ac if i == 2 else (ink if i % 3 == 0 else soft)
        b.append(bar(x + 88 + ind * 12, y + 50 + i * 15, ln, col, 3))
    for i in range(4):
        yy = y + 36 + i * 26
        done = i < 2
        b.append(f'<rect x="{x+250}" y="{yy}" width="14" height="14" rx="3" fill="{ac if done else "none"}" stroke="{ac if done else ink}"/>')
        if done:
            b.append(f'<path d="M{x+253} {yy+7} l3 3 l6 -6" stroke="{t["page"]}" stroke-width="2"/>')
        b.append(bar(x + 276, yy + 7, [110, 80, 130, 96][i], ink if not done else soft, 3))
    b.append(f'<line x1="{x+250}" y1="{y+148}" x2="{x+430}" y2="{y+148}" stroke="{soft}" stroke-width="4"/>')
    b.append(f'<line x1="{x+250}" y1="{y+148}" x2="{x+362}" y2="{y+148}" stroke="{ac}" stroke-width="4"/>')
    b.append(f'<text x="{x+430}" y="{y+138}" text-anchor="end" class="cap" style="font-size:10px" stroke="none">62% COMPLETE</text>')
    return _g(t, "".join(b))


def graph(t, x, y, w, h):
    ac, soft = t["accent"], _soft(t)
    pts = {"s": (60, 92), "a": (140, 40), "b": (150, 130), "c": (232, 78), "d": (250, 146), "e": (322, 40),
           "f": (340, 112), "g": (410, 70), "t": (440, 140)}
    edges = [("s", "a"), ("s", "b"), ("a", "c"), ("b", "c"), ("b", "d"), ("c", "e"), ("c", "f"), ("d", "f"),
             ("e", "g"), ("f", "g"), ("f", "t"), ("g", "t"), ("a", "e")]
    path = [("s", "b"), ("b", "c"), ("c", "f"), ("f", "t")]
    on = {n for e in path for n in e}
    b = []
    for u, v in edges:
        hot = (u, v) in path
        (x1, y1), (x2, y2) = pts[u], pts[v]
        b.append(f'<line x1="{x+x1}" y1="{y+y1}" x2="{x+x2}" y2="{y+y2}" stroke="{ac if hot else soft}" stroke-width="{2.5 if hot else 1.5}"/>')
    for n, (px, py) in pts.items():
        hot = n in on
        b.append(f'<circle cx="{x+px}" cy="{y+py}" r="{8 if n in "st" else 6}" fill="{ac if hot else t["page"]}" stroke="{ac if hot else t["ink"]}"/>')
    b.append(f'<text x="{x+60}" y="{y+120}" text-anchor="middle" class="cap" style="font-size:10px" stroke="none">S</text>')
    b.append(f'<text x="{x+440}" y="{y+166}" text-anchor="middle" class="cap" style="font-size:10px" stroke="none">T</text>')
    b.append(f'<text x="{x+w-20}" y="{y+24}" text-anchor="end" class="m" font-size="11" fill="{t["muted"]}" stroke="none">O(E log V)</text>')
    return _g(t, "".join(b))


def _iso(cx, cy, a, b):
    return f"{cx-a:.1f},{cy:.1f} {cx:.1f},{cy-b:.1f} {cx+a:.1f},{cy:.1f} {cx:.1f},{cy+b:.1f}"


def building(t, x, y, w, h):
    """Isometric stack of floors with one highlighted level and an orbiting camera."""
    ink, ac, soft, mu = t["ink"], t["accent"], _soft(t), t["muted"]
    cx, base, A, B, gap = x + 250, y + 232, 116, 58, 32
    levels = ["B1", "G", "L1", "L2", "L3"]
    hot = 3
    b = []
    b.append(f'<path d="M{cx-212} {base-80} A212 74 0 0 1 {cx+212} {base-80}" stroke="{soft}" stroke-dasharray="3 6"/>')
    for i, lv in enumerate(levels):
        cy = base - i * gap
        top = cy - gap
        fl = f"{cx-A},{cy} {cx},{cy+B} {cx},{top+B} {cx-A},{top}"
        fr = f"{cx},{cy+B} {cx+A},{cy} {cx+A},{top} {cx},{top+B}"
        fill_l = mix(t["page"], ac, .22) if i == hot else t["page"]
        fill_r = mix(t["page"], ac, .12) if i == hot else t["page"]
        stroke = ac if i == hot else ink
        b.append(f'<polygon points="{fl}" fill="{fill_l}" stroke="{stroke}"/>')
        b.append(f'<polygon points="{fr}" fill="{fill_r}" stroke="{stroke}"/>')
        for k in range(1, 6):
            fx = cx - A + k * A / 6
            fy = cy + k * B / 6
            b.append(f'<line x1="{fx:.1f}" y1="{fy-10:.1f}" x2="{fx:.1f}" y2="{fy-gap+12:.1f}" stroke="{stroke if i == hot else soft}" stroke-width="2"/>')
            gx = cx + k * A / 6
            gy = cy + B - k * B / 6
            b.append(f'<line x1="{gx:.1f}" y1="{gy-10:.1f}" x2="{gx:.1f}" y2="{gy-gap+12:.1f}" stroke="{stroke if i == hot else soft}" stroke-width="2"/>')
        lx = cx + A + 40
        ly = cy - gap / 2 + 4
        b.append(f'<line x1="{cx+A+6}" y1="{cy-gap/2:.1f}" x2="{lx-8}" y2="{cy-gap/2:.1f}" stroke="{ac if i == hot else soft}" stroke-width="1"/>')
        label = f"{lv} · ROOMS" if i == hot else lv
        b.append(f'<text x="{lx}" y="{ly:.1f}" class="cap{" ac" if i == hot else ""}" stroke="none">{label}</text>')
    roof = base - len(levels) * gap
    b.append(f'<polygon points="{_iso(cx, roof, A, B)}" fill="{t["page"]}"/>')
    b.append(f'<polygon points="{_iso(cx, roof, A*.45, B*.45)}" fill="{soft}" stroke="none"/>')
    b.append(f'<path d="M{cx-212} {base-80} A212 74 0 0 0 {cx+212} {base-80}" stroke="{mu}" stroke-dasharray="3 6"/>')
    camx, camy = cx - 150, base - 80 + 52
    b.append(f'<rect x="{camx-10}" y="{camy-7}" width="20" height="14" rx="3" fill="{ac}" stroke="{ac}"/>'
             f'<path d="M{camx+10} {camy-3} l7 -4 v14 l-7 -4z" fill="{ac}" stroke="{ac}"/>')
    b.append(f'<line x1="{camx+8}" y1="{camy-8}" x2="{cx-30}" y2="{base-3*gap-gap/2}" stroke="{ac}" stroke-width="1" stroke-dasharray="2 4"/>')
    return _g(t, "".join(b))


def booking(t, x, y, w, h):
    """Date grid + hourly slots, one picked."""
    ink, ac, soft = t["ink"], t["accent"], _soft(t)
    b = []
    gx, gy, cs = x + 40, y + 34, 26
    b.append(bar(gx, gy - 12, 70, ink, 3) + f'<path d="M{gx+170} {gy-16} l-4 4 l4 4 M{gx+182} {gy-16} l4 4 l-4 4"/>')
    for r in range(5):
        for c in range(7):
            n = r * 7 + c
            cx, cy = gx + c * cs + 8, gy + 12 + r * 24
            if n < 2 or n > 31:
                continue
            past = n < 9
            picked = n == 17
            full = n in (12, 23)
            if picked:
                b.append(f'<circle cx="{cx}" cy="{cy}" r="10" fill="{ac}" stroke="{ac}"/>')
            else:
                b.append(f'<circle cx="{cx}" cy="{cy}" r="2.4" fill="{soft if (past or full) else ink}" stroke="none"/>')
                if full:
                    b.append(f'<line x1="{cx-6}" y1="{cy+6}" x2="{cx+6}" y2="{cy-6}" stroke="{soft}" stroke-width="1"/>')
    sx = x + 290
    b.append(f'<line x1="{sx-26}" y1="{y+20}" x2="{sx-26}" y2="{y+160}" stroke="{soft}" stroke-width="1"/>')
    for k, (slot, state) in enumerate((("09:00", "taken"), ("10:00", "free"), ("11:00", "pick"), ("12:00", "free"), ("13:00", "taken"))):
        yy = y + 22 + k * 28
        if state == "pick":
            b.append(f'<rect x="{sx}" y="{yy}" width="160" height="22" rx="11" fill="{ac}" stroke="{ac}"/>')
        else:
            b.append(f'<rect x="{sx}" y="{yy}" width="160" height="22" rx="11" stroke="{soft if state == "taken" else ink}"/>')
        fill = t["page"] if state == "pick" else (t["muted"] if state == "taken" else ink)
        deco = ' text-decoration="line-through"' if state == "taken" else ""
        b.append(f'<text x="{sx+16}" y="{yy+15}" class="m" font-size="11" fill="{fill}" stroke="none"{deco}>{slot}</text>')
        tag = "BOOKED" if state == "taken" else ("1 HR" if state == "pick" else "")
        b.append(f'<text x="{sx+144}" y="{yy+15}" text-anchor="end" class="m" font-size="10" fill="{fill}" stroke="none">{tag}</text>')
    return _g(t, "".join(b))


def admin(t, x, y, w, h):
    """Front-desk dashboard: occupancy trace + bookings table with status pills."""
    ink, ac, soft = t["ink"], t["accent"], _soft(t)
    bx, by, bw = x + 40, y + 22, 415
    b = [browser(t, bx, by, bw, 200)]
    b.append(f'<line x1="{bx+70}" y1="{by+20}" x2="{bx+70}" y2="{by+200}" stroke="{soft}"/>')
    for k in range(5):
        b.append(bar(bx + 14, by + 38 + k * 18, [40, 32, 44, 28, 36][k], ac if k == 1 else soft, 3))
    pts = [30, 44, 38, 58, 52, 70, 64, 46]
    d = f"M{bx+86} {by+78}"
    for i, v in enumerate(pts):
        d += f" V{by+78-v*.6:.1f} H{bx+86+(i+1)*40}"
    b.append(f'<path d="{d}" stroke="{ink}" stroke-width="1.5"/>')
    b.append(f'<line x1="{bx+86}" y1="{by+78.5}" x2="{bx+bw-12}" y2="{by+78.5}" stroke="{soft}" stroke-width="1"/>')
    rows = [("BOOKED", False), ("IN USE", True), ("DONE", False)]
    for k, (st, hot) in enumerate(rows):
        yy = by + 98 + k * 26
        b.append(bar(bx + 86, yy + 9, 80, ink, 3) + bar(bx + 180, yy + 9, 54, soft, 3))
        if hot:
            b.append(f'<rect x="{bx+254}" y="{yy}" width="70" height="18" rx="9" fill="{ac}" stroke="{ac}"/>')
        else:
            b.append(f'<rect x="{bx+254}" y="{yy}" width="70" height="18" rx="9" stroke="{ink}" stroke-width="1"/>')
        b.append(f'<text x="{bx+289}" y="{yy+13}" text-anchor="middle" class="m" font-size="9.5" fill="{t["page"] if hot else ink}" stroke="none">{st}</text>')
        b.append(bar(bx + 340, yy + 9, 48, soft, 3))
    return _g(t, "".join(b))


def ride(t, x, y, w, h):
    """Ops map: street grid, one live trip in orange, trip list with an SOS row."""
    ink, ac, soft, page = t["ink"], t["accent"], _soft(t), t["page"]
    b = []
    mx, my = x + 30, y + 18
    for yy in (40, 78, 118, 150):
        b.append(f'<line x1="{mx}" y1="{y+yy}" x2="{mx+275}" y2="{y+yy}" stroke="{soft}" stroke-width="4"/>')
    for xx in (60, 120, 190, 260):
        b.append(f'<line x1="{x+xx}" y1="{my}" x2="{x+xx}" y2="{y+170}" stroke="{soft}" stroke-width="4"/>')
    b.append(f'<line x1="{mx}" y1="{y+168}" x2="{mx+270}" y2="{my+4}" stroke="{soft}" stroke-width="5"/>')
    b.append(f'<path d="M{x+60} {y+150} V{y+78} H{x+190} V{y+40} H{x+252}" stroke="{ac}" stroke-width="3"/>')
    b.append(f'<circle cx="{x+60}" cy="{y+150}" r="6" fill="{page}" stroke="{ac}" stroke-width="2.5"/>')
    px, py = x + 260, y + 40
    b.append(f'<path d="M{px} {py+2} c-9 -11 -10 -14 -10 -18 a10 10 0 0 1 20 0 c0 4 -1 7 -10 18z" fill="{ac}" stroke="{ac}"/>'
             f'<circle cx="{px}" cy="{py-16}" r="3.2" fill="{page}" stroke="none"/>')
    b.append(f'<circle cx="{x+140}" cy="{y+78}" r="11" stroke="{ac}" stroke-width="1"/>'
             f'<circle cx="{x+140}" cy="{y+78}" r="5" fill="{ac}" stroke="{ac}"/>')
    for dx, dy in ((190, 118), (262, 150), (96, 40), (232, 78), (120, 128)):
        b.append(f'<circle cx="{x+dx}" cy="{y+dy}" r="3.2" fill="{ink}" stroke="none"/>')
    sx, sy, sw = x + 322, y + 18, 146
    b.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="146" rx="6" fill="{page}"/>')
    b.append(bar(sx + 14, sy + 20, 54, ink, 3) + f'<line x1="{sx}" y1="{sy+34}" x2="{sx+sw}" y2="{sy+34}" stroke="{soft}" stroke-width="1"/>')
    rows = [("ON TRIP", "live"), ("SOS", "sos"), ("WAITING", ""), ("DONE", "")]
    for k, (st, kind) in enumerate(rows):
        yy = sy + 46 + k * 24
        dot = ac if kind == "live" else (soft if kind == "" else ink)
        b.append(f'<circle cx="{sx+18}" cy="{yy+8}" r="3.5" fill="{dot}" stroke="none"/>')
        b.append(bar(sx + 30, yy + 8, 38, ink if kind else soft, 3))
        pw = 58
        if kind == "sos":
            b.append(f'<rect x="{sx+sw-pw-12}" y="{yy}" width="{pw}" height="16" rx="8" fill="{ink}" stroke="{ink}"/>')
        else:
            b.append(f'<rect x="{sx+sw-pw-12}" y="{yy}" width="{pw}" height="16" rx="8" stroke="{ink if kind else soft}" stroke-width="1"/>')
        fill = page if kind == "sos" else (ink if kind else t["muted"])
        b.append(f'<text x="{sx+sw-pw/2-12}" y="{yy+11.5}" text-anchor="middle" class="m" font-size="8.5" style="fill:{fill}" stroke="none">{st}</text>')
    return _g(t, "".join(b))


def studio(t, x, y, w, h):
    """Landing page: headline, the app "herd" marquee, a tilted 3D phone on an orbit."""
    ink, ac, soft, page = t["ink"], t["accent"], _soft(t), t["page"]
    bx, by, bw = x + 30, y + 16, w - 60
    b = [browser(t, bx, by, bw, 190)]
    b.append(bar(bx + 24, by + 48, 150, ink, 7) + bar(bx + 24, by + 66, 112, ink, 7) + bar(bx + 24, by + 84, 132, soft, 3))
    b.append(f'<rect x="{bx+24}" y="{by+98}" width="84" height="20" rx="10" fill="{ac}" stroke="{ac}"/>'
             f'<text x="{bx+66}" y="{by+111.5}" text-anchor="middle" class="m" font-size="8.5" fill="{page}" stroke="none">EARLY ACCESS</text>')
    for k in range(6):
        b.append(f'<rect x="{bx+24+k*30}" y="{by+132}" width="20" height="20" rx="5" fill="{soft if k != 2 else page}" stroke="{soft if k != 2 else ink}" stroke-width="1"/>')
    cx, cy = bx + bw - 105, by + 88
    b.append(f'<ellipse cx="{cx}" cy="{cy+8}" rx="88" ry="26" transform="rotate(-10 {cx} {cy+8})" stroke="{ink}" stroke-width="1" stroke-dasharray="2 5"/>')
    ph = [f'<rect x="-34" y="-62" width="68" height="124" rx="12" fill="{page}" stroke="{ink}" stroke-width="1.5"/>',
          f'<line x1="-10" y1="-53" x2="10" y2="-53" stroke="{ink}" stroke-width="3"/>']
    for r in range(3):
        for c in range(3):
            hot = (r, c) == (1, 1)
            ph.append(f'<rect x="{-25+c*18}" y="{-38+r*18}" width="13" height="13" rx="3.5" fill="{ac if hot else soft}" stroke="none"/>')
    ph.append(bar(-24, 28, 48, soft, 3) + bar(-24, 38, 30, soft, 3))
    b.append(f'<g transform="translate({cx} {cy}) rotate(12) skewY(-6)">{"".join(ph)}</g>')
    b.append(f'<circle cx="{cx+86}" cy="{cy-8}" r="4" fill="{ac}" stroke="{ac}"/>')
    return _g(t, "".join(b))


def riders(t, x, y, w, h):
    """Rider phone (map, route, services) and driver phone (request, PIN, GO) joined by the live API."""
    ink, ac, soft, page, mu = t["ink"], t["accent"], _soft(t), t["page"], t["muted"]
    b = []
    px, dx, py = x + 50, x + 400, y + 30
    for lx, lab in ((px, "RIDER"), (dx, "DRIVER")):
        b.append(f'<text x="{lx+2}" y="{py-10}" class="cap" style="font-size:10px" stroke="none">{lab}</text>')
    # rider
    b.append(phone(t, px, py, 150, 300))
    for yy in (52, 92, 132):
        b.append(f'<line x1="{px+8}" y1="{py+yy}" x2="{px+142}" y2="{py+yy}" stroke="{soft}" stroke-width="3"/>')
    for xx in (34, 80, 118):
        b.append(f'<line x1="{px+xx}" y1="{py+24}" x2="{px+xx}" y2="{py+166}" stroke="{soft}" stroke-width="3"/>')
    b.append(f'<path d="M{px+34} {py+150} V{py+92} H{px+80} V{py+52} H{px+112}" stroke="{ac}" stroke-width="3"/>')
    b.append(f'<circle cx="{px+34}" cy="{py+150}" r="5" fill="{page}" stroke="{ac}" stroke-width="2.5"/>')
    qx, qy = px + 118, py + 52
    b.append(f'<path d="M{qx} {qy+2} c-8 -10 -9 -12 -9 -16 a9 9 0 0 1 18 0 c0 4 -1 6 -9 16z" fill="{ac}" stroke="{ac}"/>'
             f'<circle cx="{qx}" cy="{qy-14}" r="3" fill="{page}" stroke="none"/>')
    for cx_, cy_ in ((px+58, py+132), (px+118, py+112), (px+80, py+70)):
        b.append(f'<circle cx="{cx_}" cy="{cy_}" r="3" fill="{ink}" stroke="none"/>')
    b.append(f'<line x1="{px}" y1="{py+172}" x2="{px+150}" y2="{py+172}"/>')
    b.append(f'<rect x="{px+12}" y="{py+184}" width="126" height="24" rx="12"/>' + bar(px + 26, py + 196, 52, soft, 3))
    for r in range(2):
        for c in range(3):
            hot = (r, c) == (0, 0)
            b.append(f'<rect x="{px+14+c*42}" y="{py+220+r*34}" width="36" height="26" rx="6" '
                     f'fill="{ac if hot else page}" stroke="{ac if hot else soft}" stroke-width="1"/>')
    # driver
    b.append(phone(t, dx, py, 150, 300))
    b.append(f'<rect x="{dx+12}" y="{py+28}" width="126" height="118" rx="10"/>')
    rx_, ry_ = dx + 38, py + 56
    circ = 2 * 3.1416 * 14
    b.append(f'<circle cx="{rx_}" cy="{ry_}" r="14" stroke="{soft}" stroke-width="3"/>'
             f'<circle cx="{rx_}" cy="{ry_}" r="14" stroke="{ac}" stroke-width="3" stroke-dasharray="{circ*.65:.1f} {circ:.1f}" transform="rotate(-90 {rx_} {ry_})"/>'
             f'<text x="{rx_}" y="{ry_+4}" text-anchor="middle" class="m" font-size="11" stroke="none">12</text>')
    b.append(bar(dx + 62, ry_ - 5, 60, ink, 3) + bar(dx + 62, ry_ + 7, 40, soft, 3))
    b.append(f'<circle cx="{dx+26}" cy="{py+96}" r="3.5" fill="{page}"/><line x1="{dx+26}" y1="{py+100}" x2="{dx+26}" y2="{py+116}" stroke-dasharray="2 3"/>'
             f'<rect x="{dx+22.5}" y="{py+118}" width="7" height="7" fill="{ink}"/>')
    b.append(bar(dx + 40, py + 96, 70, ink, 3) + bar(dx + 40, py + 121, 54, ink, 3))
    for k, dgt in enumerate("4821"):
        bx_ = dx + 20 + k * 29
        b.append(f'<rect x="{bx_}" y="{py+158}" width="24" height="28" rx="5"/>'
                 f'<text x="{bx_+12}" y="{py+177}" text-anchor="middle" class="m" font-size="13" stroke="none">{dgt}</text>')
    gx, gy = dx + 75, py + 238
    b.append(f'<circle cx="{gx}" cy="{gy}" r="36" stroke="{soft}" stroke-width="1"/>'
             f'<circle cx="{gx}" cy="{gy}" r="28" fill="{ink}" stroke="{ink}"/>'
             f'<text x="{gx}" y="{gy+5}" text-anchor="middle" font-size="14" font-weight="700" style="fill:{page}" stroke="none">GO</text>')
    # live link
    ax, ay = x + 262, y + 150
    b.append(f'<line x1="{px+158}" y1="{ay}" x2="{ax-6}" y2="{ay}" stroke-dasharray="2 4"/>'
             f'<line x1="{ax+82}" y1="{ay}" x2="{dx-8}" y2="{ay}" stroke-dasharray="2 4"/>')
    b.append(f'<path d="M{ax-12} {ay-5} L{ax-6} {ay} L{ax-12} {ay+5} M{dx-14} {ay-5} L{dx-8} {ay} L{dx-14} {ay+5}"/>')
    b.append(f'<rect x="{ax}" y="{ay-18}" width="76" height="36" rx="6" fill="{page}"/>'
             f'<text x="{ax+38}" y="{ay+4}" text-anchor="middle" class="m" font-size="10.5" stroke="none">GO API</text>'
             f'<circle cx="{ax+76}" cy="{ay-18}" r="4" fill="{ac}" stroke="{ac}"/>')
    b.append(f'<text x="{ax+38}" y="{ay-30}" text-anchor="middle" class="cap" style="font-size:9.5px" stroke="none">LIVE TRIP</text>')
    return _g(t, "".join(b))


ART = {"rateat": rateat, "chat": chat, "building": building, "booking": booking, "admin": admin,
       "lesson": lesson, "graph": graph, "ride": ride, "studio": studio, "riders": riders}
