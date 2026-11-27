"""Build the hand-designed (resume-driven) SVGs from data/profile.json.

    python3 scripts/build_static.py
"""
from __future__ import annotations

import math

from svg_kit import (ASSETS, C, MONO, card_frame, chip, esc, grad_defs, load_profile, ring,
                     svg_open, text_w, wrap, write)

W = 1000


# ════════════════════════════════════════════════════════════════════════════
# HERO
# ════════════════════════════════════════════════════════════════════════════
def hero(p: dict) -> str:
    H = 330
    roles = p["roles"]
    per, cycle = 3.6, 3.6 * len(roles)
    fs, x0, y_role = 22, 86, 196
    css = """
    .blob{mix-blend-mode:screen}
    .b1{animation:drift1 16s ease-in-out infinite alternate}
    .b2{animation:drift2 19s ease-in-out infinite alternate}
    .b3{animation:drift3 23s ease-in-out infinite alternate}
    @keyframes drift1{to{transform:translate(140px,60px) scale(1.15)}}
    @keyframes drift2{to{transform:translate(-120px,40px) scale(.9)}}
    @keyframes drift3{to{transform:translate(80px,-70px) scale(1.2)}}
    .live{animation:pulse 1.6s ease-in-out infinite}
    .cur{animation:blink 1s step-end infinite}
    .star{animation:pulse 3s ease-in-out infinite}
    """
    out = [svg_open(W, H, f"{p['name']}: {', '.join(roles)}", css), "<defs>", grad_defs("h")]
    out.append(f"""
<linearGradient id="h-bg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#0A0F22"/><stop offset=".55" stop-color="#0B1024"/><stop offset="1" stop-color="#140B2E"/>
</linearGradient>
<linearGradient id="h-shimmer" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="700" y2="0" spreadMethod="repeat">
  <stop offset="0" stop-color="{C['violet']}"/><stop offset=".33" stop-color="{C['cyan']}"/>
  <stop offset=".66" stop-color="{C['pink']}"/><stop offset="1" stop-color="{C['violet']}"/>
  <animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="700 0" dur="7s" repeatCount="indefinite"/>
</linearGradient>
<filter id="h-blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="55"/></filter>
<filter id="h-glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<pattern id="h-grid" width="36" height="36" patternUnits="userSpaceOnUse"><path d="M36 0H0V36" fill="none" stroke="#FFFFFF" stroke-opacity=".045"/></pattern>
<radialGradient id="h-fade" cx=".3" cy=".45" r=".75"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<mask id="h-gridmask"><rect width="{W}" height="{H}" fill="url(#h-fade)"/></mask>
<clipPath id="h-clip"><rect x="0" y="0" width="{W}" height="{H}" rx="22"/></clipPath>
<radialGradient id="h-core" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{C['violet']}" stop-opacity=".55"/><stop offset="1" stop-color="{C['violet']}" stop-opacity="0"/></radialGradient>
""")
    # typing clip rects (one per role) — SMIL keeps it working in every browser
    kt_all, xs_all = [], []
    for i, role in enumerate(roles):
        txt_w = len(role) * fs * 0.61 + 4
        s = i * per / cycle
        a = (i * per + 1.1) / cycle
        b = (i * per + per - 0.55) / cycle
        e = (i * per + per - 0.1) / cycle
        kts = sorted({0.0, s, a, b, e, 1.0})
        vals = {0.0: 0, s: 0, a: txt_w, b: txt_w, e: 0, 1.0: 0}
        out.append(
            f'<clipPath id="h-r{i}"><rect x="{x0}" y="{y_role-fs}" height="{fs+10}" width="0">'
            f'<animate attributeName="width" dur="{cycle}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{k:.4f}" for k in kts)}" values="{";".join(f"{vals[k]:.1f}" for k in kts)}"/>'
            f"</rect></clipPath>"
        )
        for k, v in ((s, 0), (a, txt_w), (b, txt_w), (e, 0)):
            kt_all.append(k)
            xs_all.append(x0 + v)
    out.append("</defs>")

    out.append('<g clip-path="url(#h-clip)">')
    out.append(f'<rect width="{W}" height="{H}" fill="url(#h-bg)"/>')
    out.append(f'<g filter="url(#h-blur)" opacity=".9">'
               f'<circle class="blob b1" cx="180" cy="80" r="150" fill="{C["violet"]}" fill-opacity=".38"/>'
               f'<circle class="blob b2" cx="760" cy="250" r="170" fill="{C["cyan"]}" fill-opacity=".26"/>'
               f'<circle class="blob b3" cx="520" cy="40" r="120" fill="{C["pink"]}" fill-opacity=".22"/></g>')
    out.append(f'<rect width="{W}" height="{H}" fill="url(#h-grid)" mask="url(#h-gridmask)"/>')
    # twinkling stars
    import random
    rnd = random.Random(7)
    for _ in range(38):
        x, y = rnd.uniform(20, W - 20), rnd.uniform(14, H - 14)
        out.append(f'<circle class="star" cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice([0.8,1,1.3])}" fill="#fff" '
                   f'fill-opacity="{rnd.uniform(.25,.7):.2f}" style="animation-delay:{rnd.uniform(0,3):.1f}s"/>')
    out.append("</g>")

    # ── left: identity
    out.append(f'<g class="fade" style="animation-delay:.1s">'
               f'<text x="60" y="78" class="mono" font-size="15" fill="{C["muted"]}">'
               f'<tspan fill="{C["green"]}">mikiyas@kigali</tspan><tspan fill="{C["dim"]}">:</tspan>'
               f'<tspan fill="{C["cyan"]}">~</tspan><tspan fill="{C["dim"]}">$</tspan> whoami</text></g>')
    out.append(f'<g class="fade" style="animation-delay:.25s">'
               f'<text x="58" y="145" class="sans" font-size="56" font-weight="800" letter-spacing="-1" fill="url(#h-shimmer)">{esc(p["name"])}</text></g>')
    # role typer
    out.append(f'<text x="60" y="{y_role}" class="mono" font-size="{fs}" font-weight="700" fill="{C["violet"]}">❯</text>')
    for i, role in enumerate(roles):
        out.append(f'<text x="{x0}" y="{y_role}" class="mono" font-size="{fs}" fill="{C["text"]}" clip-path="url(#h-r{i})">{esc(role)}</text>')
    pairs = sorted(zip(kt_all, xs_all))
    kts = [0.0] + [k for k, _ in pairs] + [1.0]
    xs = [x0] + [x for _, x in pairs] + [x0]
    # dedupe identical keyTimes (keep last)
    ded_k, ded_x = [], []
    for k, x in zip(kts, xs):
        if ded_k and abs(ded_k[-1] - k) < 1e-9:
            ded_x[-1] = x
        else:
            ded_k.append(k); ded_x.append(x)
    out.append(f'<rect class="cur" x="{x0}" y="{y_role-fs+3}" width="11" height="{fs+2}" fill="{C["cyan"]}">'
               f'<animate attributeName="x" dur="{cycle}s" repeatCount="indefinite" '
               f'keyTimes="{";".join(f"{k:.4f}" for k in ded_k)}" values="{";".join(f"{x:.1f}" for x in ded_x)}"/></rect>')

    # chips
    cx = 60
    chip_colors = ["cyan", "violet", "green"]
    parts = []
    for i, label in enumerate(p["chips"]):
        last = i == len(p["chips"]) - 1
        svg, w = chip(cx, 232, label, chip_colors[i % 3], size=13, h=28, lead=16 if last else 0)
        parts.append(svg)
        if last:
            parts.append(f'<circle class="live" cx="{cx+16}" cy="246" r="4.5" fill="{C["green"]}" filter="url(#h-glow)"/>')
        cx += w + 10
    out.append(f'<g class="fade" style="animation-delay:.5s">{"".join(parts)}</g>')
    out.append(f'<g class="fade" style="animation-delay:.7s"><text x="60" y="298" class="sans" font-size="14" fill="{C["muted"]}">'
               f'Fullstack Mobile &amp; Web Engineer  ·  Project Leader  ·  Mentor to 140+ engineers in 26 countries</text></g>')

    # ── right: orbit system
    ox, oy = 840, 165
    rings_ = [(62, 26, "violet", 1), (98, 40, "cyan", -1), (134, 60, "pink", 1)]
    out.append(f'<circle cx="{ox}" cy="{oy}" r="120" fill="url(#h-core)"/>')
    labels = [("Flutter", "cyan"), ("FastAPI", "green"), ("React", "violet"), ("C++", "pink"), ("Go", "amber"), ("Docker", "cyan")]
    li = 0
    for r, dur, col, d in rings_:
        out.append(f'<circle cx="{ox}" cy="{oy}" r="{r}" fill="none" stroke="{C[col]}" stroke-opacity=".28" stroke-dasharray="3 7"/>')
        g = [f'<g><animateTransform attributeName="transform" type="rotate" from="0 {ox} {oy}" to="{360*d} {ox} {oy}" dur="{dur}s" repeatCount="indefinite"/>']
        n = 2 if r < 100 else 2
        for k in range(n):
            ang = (k * 360 / n + r) * math.pi / 180
            px, py = ox + r * math.cos(ang), oy + r * math.sin(ang)
            lab, lc = labels[li % len(labels)]
            li += 1
            bw = text_w(lab, 11, bold=True) + 16
            # counter-rotate label so it stays upright
            g.append(f'<g transform="translate({px:.1f},{py:.1f})"><g>'
                     f'<animateTransform attributeName="transform" type="rotate" from="0" to="{-360*d}" dur="{dur}s" repeatCount="indefinite"/>'
                     f'<rect x="{-bw/2:.1f}" y="-11" width="{bw:.1f}" height="22" rx="11" fill="#0B1020" stroke="{C[lc]}" stroke-opacity=".8"/>'
                     f'<text y="4" text-anchor="middle" class="mono" font-size="11" font-weight="700" fill="{C[lc]}">{lab}</text></g></g>')
        g.append("</g>")
        out.append("".join(g))
    # core hexagon
    hexpts = " ".join(f"{ox+34*math.cos(math.radians(60*k-30)):.1f},{oy+34*math.sin(math.radians(60*k-30)):.1f}" for k in range(6))
    out.append(f'<polygon points="{hexpts}" fill="#0B1020" stroke="url(#h-brand)" stroke-width="2.5" filter="url(#h-glow)"/>')
    out.append(f'<text x="{ox}" y="{oy+7}" text-anchor="middle" class="mono" font-size="20" font-weight="800" fill="url(#h-shimmer)">&lt;/&gt;</text>')

    out.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22" fill="none" stroke="url(#h-edge)" stroke-width="1.5"/>')
    out.append("</svg>")
    return "\n".join(out)


# ════════════════════════════════════════════════════════════════════════════
# ABOUT — IDE window with syntax-highlighted Python
# ════════════════════════════════════════════════════════════════════════════
def about(p: dict) -> str:
    a = p["about"]
    kw, cls, fn, st, op, cm, at = C["pink"], C["amber"], C["cyan"], C["green"], C["muted"], C["dim"], C["violet"]
    lines: list[str] = []
    lines.append(f'<tspan fill="{kw}">class</tspan> <tspan fill="{cls}">{esc(a["class"])}</tspan><tspan fill="{op}">(</tspan><tspan fill="{cls}">{esc(a["base"])}</tspan><tspan fill="{op}">):</tspan>')
    lines.append(f'    <tspan fill="{cm}" font-style="italic">"""Fullstack engineer, project leader, mentor."""</tspan>')
    lines.append("")
    lines.append(f'    <tspan fill="{kw}">def</tspan> <tspan fill="{fn}">__init__</tspan><tspan fill="{op}">(</tspan><tspan fill="{at}">self</tspan><tspan fill="{op}">):</tspan>')
    pad = max(len(k) for k, _ in a["fields"])
    for k, v in a["fields"]:
        val = esc(v)
        # colour strings vs lists
        if v.startswith("["):
            inner = v[1:-1]
            items = [f'<tspan fill="{st}">{esc(x.strip())}</tspan>' for x in inner.split(",")]
            val = f'<tspan fill="{op}">[</tspan>' + f'<tspan fill="{op}">, </tspan>'.join(items) + f'<tspan fill="{op}">]</tspan>'
        else:
            val = f'<tspan fill="{st}">{val}</tspan>'
        lines.append(f'        <tspan fill="{at}">self</tspan><tspan fill="{op}">.</tspan><tspan fill="{C["text"]}">{esc(k.ljust(pad))}</tspan> <tspan fill="{op}">=</tspan> {val}')
    lines.append("")
    lines.append(f'    <tspan fill="{kw}">def</tspan> <tspan fill="{fn}">{esc(a["method"])}</tspan><tspan fill="{op}">(</tspan><tspan fill="{at}">self</tspan><tspan fill="{op}">) -&gt;</tspan> <tspan fill="{cls}">str</tspan><tspan fill="{op}">:</tspan>')
    lines.append(f'        <tspan fill="{kw}">return</tspan> <tspan fill="{st}">{esc(a["returns"])}</tspan>')

    lh, top, fs = 25, 92, 15
    H = top + len(lines) * lh + 34
    out = [svg_open(W, H, "About Mikiyas, written as a Python class"), "<defs>", grad_defs("a"), "</defs>"]
    out.append(card_frame(W, H, "a", dots=False))
    # title bar
    out.append(f'<path d="M1 19a18 18 0 0 1 18-18h{W-38}a18 18 0 0 1 18 18v31H1z" fill="#0A0F1F"/>')
    out.append(f'<line x1="1" y1="50" x2="{W-1}" y2="50" stroke="{C["line"]}"/>')
    for i, col in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        out.append(f'<circle cx="{28+i*20}" cy="26" r="6" fill="{col}"/>')
    out.append(f'<rect x="100" y="12" width="{text_w(a["file"],13,mono=True)+44:.0f}" height="38" rx="8" fill="{C["bg2"]}" stroke="{C["line"]}"/>')
    out.append(f'<rect x="100" y="12" width="{text_w(a["file"],13,mono=True)+44:.0f}" height="2.5" fill="url(#a-brand)"/>')
    out.append(f'<text x="114" y="36" class="mono" font-size="13" fill="{C["amber"]}">py</text>'
               f'<text x="136" y="36" class="mono" font-size="13" fill="{C["text"]}">{esc(a["file"])}</text>')
    out.append(f'<text x="{W-28}" y="31" text-anchor="end" class="mono" font-size="12" fill="{C["dim"]}">UTF-8 · Python 3.13 · ● main</text>')
    # gutter
    out.append(f'<rect x="1" y="51" width="52" height="{H-52}" fill="#0A0F1F" fill-opacity=".6"/>')
    for i, ln in enumerate(lines):
        y = top + i * lh
        d = 0.15 + i * 0.09
        out.append(f'<g class="fade" style="animation-delay:{d:.2f}s">'
                   f'<text x="38" y="{y}" text-anchor="end" class="mono" font-size="13" fill="{C["dim"]}">{i+1}</text>'
                   f'<text x="72" y="{y}" class="mono" font-size="{fs}" fill="{C["text"]}" xml:space="preserve">{ln}</text></g>')
    last_y = top + (len(lines) - 1) * lh
    end_x = 72 + text_w("        return " + a["returns"], fs, mono=True) + 4
    out.append(f'<rect class="cur" x="{end_x:.0f}" y="{last_y-14}" width="9" height="18" fill="{C["cyan"]}" style="animation-delay:{0.15+len(lines)*0.09:.2f}s"/>')
    out.append("</svg>")
    return "\n".join(out)


# ════════════════════════════════════════════════════════════════════════════
# IMPACT — 6 animated ring tiles
# ════════════════════════════════════════════════════════════════════════════
def impact(p: dict) -> str:
    items = p["impact"]
    cols, tw, th, gap = 3, 322, 132, 16
    rows = math.ceil(len(items) / cols)
    H = 24 + rows * th + (rows - 1) * gap + 24
    x_start = 1
    out = [svg_open(W, H, "Impact in numbers: " + "; ".join(f"{i['value']} {i['label']}" for i in items)), "<defs>", grad_defs("i")]
    for k, it in enumerate(items):
        col = C[it["color"]]
        out.append(f'<linearGradient id="i-t{k}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{col}" stop-opacity=".16"/><stop offset=".6" stop-color="{C["bg1"]}" stop-opacity="0"/></linearGradient>')
    out.append("</defs>")
    for k, it in enumerate(items):
        r_, c_ = divmod(k, cols)
        x = x_start + c_ * (tw + gap)
        y = 24 + r_ * (th + gap)
        col = it["color"]
        d = 0.1 + k * 0.12
        out.append(f'<g class="fade" style="animation-delay:{d:.2f}s"><g transform="translate({x:.1f},{y})">')
        out.append(f'<rect width="{tw}" height="{th}" rx="16" fill="url(#i-card)"/>')
        out.append(f'<rect width="{tw}" height="{th}" rx="16" fill="url(#i-t{k})"/>')
        out.append(f'<rect x=".75" y=".75" width="{tw-1.5}" height="{th-1.5}" rx="16" fill="none" stroke="{C[col]}" stroke-opacity=".35"/>')
        out.append(ring(66, th / 2, 38, it["pct"], col, stroke=8, delay=d + 0.2))
        out.append(f'<text x="66" y="{th/2+5}" text-anchor="middle" class="mono" font-size="13" font-weight="700" fill="{C[col]}">{it["pct"]}%</text>' if it["pct"] < 100
                   else f'<circle cx="66" cy="{th/2}" r="5" fill="{C[col]}" class="live" style="animation:pulse 2s infinite"/>')
        vs = 38 if len(it["value"]) <= 4 else 32
        out.append(f'<text x="124" y="{th/2-6}" class="sans" font-size="{vs}" font-weight="800" fill="{C["text"]}">{esc(it["value"])}</text>')
        out.append(f'<text x="125" y="{th/2+20}" class="sans" font-size="15" font-weight="600" fill="{C[col]}">{esc(it["label"])}</text>')
        out.append(f'<text x="125" y="{th/2+40}" class="sans" font-size="12.5" fill="{C["muted"]}">{esc(it["sub"])}</text>')
        out.append("</g></g>")
    out.append("</svg>")
    return "\n".join(out)


# ════════════════════════════════════════════════════════════════════════════
# EXPERIENCE TIMELINE
# ════════════════════════════════════════════════════════════════════════════
def experience(p: dict) -> str:
    items = p["experience"]
    lx = 210   # timeline x
    cx0 = 250  # content x
    top = 36
    # dynamic row heights: title + org + wrapped summary + tags
    heights = []
    for e in items:
        n = min(len(wrap(e["summary"], 13.5, W - cx0 - 48)), 2)
        heights.append(66 + n * 19 + 21 + 34)
    ys = [top]
    for h_ in heights[:-1]:
        ys.append(ys[-1] + h_)
    H = ys[-1] + heights[-1] - 4
    css = ".pring{animation:ping 2s cubic-bezier(0,0,.2,1) infinite;transform-box:fill-box;transform-origin:center}" \
          "@keyframes ping{0%{transform:scale(1);opacity:.8}80%,100%{transform:scale(2.6);opacity:0}}"
    out = [svg_open(W, H, "Experience timeline: " + "; ".join(f"{e['role']} at {e['org']} ({e['when']})" for e in items), css),
           "<defs>", grad_defs("e"),
           f'<linearGradient id="e-line" gradientUnits="userSpaceOnUse" x1="0" y1="{top}" x2="0" y2="{H}"><stop offset="0" stop-color="{C["cyan"]}"/><stop offset=".5" stop-color="{C["violet"]}"/><stop offset="1" stop-color="{C["pink"]}" stop-opacity=".2"/></linearGradient>',
           "</defs>"]
    out.append(card_frame(W, H, "e"))
    # main line + travelling glow
    y1, y2 = top + 10, ys[-1] + 14
    out.append(f'<line x1="{lx}" y1="{y1}" x2="{lx}" y2="{y2}" stroke="url(#e-line)" stroke-width="2.5" stroke-linecap="round"/>')
    out.append(f'<circle cx="{lx}" r="3.5" fill="#fff"><animate attributeName="cy" from="{y1}" to="{y2}" dur="5s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values="0;1;1;0" dur="5s" repeatCount="indefinite"/></circle>')
    palette = ["cyan", "violet", "amber", "pink", "green", "orange"]
    for k, e in enumerate(items):
        y = ys[k]
        col = palette[k % len(palette)]
        d = 0.1 + k * 0.15
        out.append(f'<g class="fade" style="animation-delay:{d:.2f}s">')
        # date (left of line)
        out.append(f'<text x="{lx-24}" y="{y+18}" text-anchor="end" class="mono" font-size="13" font-weight="700" fill="{C[col]}">{esc(e["when"].split(" — ")[0])}</text>')
        out.append(f'<text x="{lx-24}" y="{y+37}" text-anchor="end" class="mono" font-size="12" fill="{C["muted"]}">→ {esc(e["when"].split(" — ")[1])}</text>')
        out.append(f'<text x="{lx-24}" y="{y+56}" text-anchor="end" class="sans" font-size="11.5" fill="{C["dim"]}">{esc(e["where"])}</text>')
        # node
        if e.get("now"):
            out.append(f'<circle class="pring" cx="{lx}" cy="{y+14}" r="7" fill="{C[col]}"/>')
        out.append(f'<circle cx="{lx}" cy="{y+14}" r="8" fill="{C["bg1"]}" stroke="{C[col]}" stroke-width="3"/>')
        out.append(f'<circle cx="{lx}" cy="{y+14}" r="3" fill="{C[col]}"/>')
        # content
        out.append(f'<text x="{cx0}" y="{y+20}" class="sans" font-size="19" font-weight="700" fill="{C["text"]}">{esc(e["role"])}</text>')
        rw = text_w(e["role"], 19, bold=True)
        if e.get("now"):
            s, _ = chip(cx0 + rw + 12, y + 3, "NOW", "green", size=10.5, h=20)
            out.append(s)
        out.append(f'<text x="{cx0}" y="{y+43}" class="sans" font-size="14.5" font-weight="600" fill="{C[col]}">@ {esc(e["org"])}</text>')
        lines = wrap(e["summary"], 13.5, W - cx0 - 48)
        for j, ln in enumerate(lines[:2]):
            out.append(f'<text x="{cx0}" y="{y+66+j*19}" class="sans" font-size="13.5" fill="{C["muted"]}">{esc(ln)}</text>')
        tx = cx0
        ty = y + 66 + min(len(lines), 2) * 19 - 6
        for t in e["tags"]:
            s, w = chip(tx, ty, t, col, size=11, h=21)
            out.append(s)
            tx += w + 7
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


# ════════════════════════════════════════════════════════════════════════════
# SKILLS — radar chart + categorised stack
# ════════════════════════════════════════════════════════════════════════════
def skills(p: dict) -> str:
    axes = p["radar"]["axes"]
    stack = p["stack"]
    H = 470
    cx, cy, R = 238, 250, 128
    n = len(axes)
    out = [svg_open(W, H, "Skills: " + "; ".join(f"{c}: {', '.join(v)}" for c, v in stack)), "<defs>", grad_defs("s"),
           f'<radialGradient id="s-area" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{C["cyan"]}" stop-opacity=".55"/><stop offset="1" stop-color="{C["violet"]}" stop-opacity=".35"/></radialGradient>',
           "</defs>"]
    out.append(card_frame(W, H, "s"))
    out.append(f'<text x="{cx}" y="44" text-anchor="middle" class="mono" font-size="12.5" letter-spacing="3" fill="{C["cyan"]}">{esc(p["radar"]["title"].upper())}</text>')

    def pt(i, v):
        ang = -math.pi / 2 + i * 2 * math.pi / n
        return cx + R * v / 100 * math.cos(ang), cy + R * v / 100 * math.sin(ang)

    for lvl in (25, 50, 75, 100):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, lvl) for i in range(n)))
        out.append(f'<polygon points="{pts}" fill="none" stroke="{C["line2"]}" stroke-opacity="{.4 if lvl<100 else .9}"/>')
    for i, (label, _) in enumerate(axes):
        x, y = pt(i, 100)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{C["line2"]}" stroke-opacity=".5"/>')
        lx, ly = pt(i, 122)
        anchor = "middle" if abs(lx - cx) < 10 else ("start" if lx > cx else "end")
        out.append(f'<text x="{lx:.1f}" y="{ly+4:.1f}" text-anchor="{anchor}" class="sans" font-size="12.5" font-weight="600" fill="{C["muted"]}">{esc(label)}</text>')
    full = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, v) for i, (_, v) in enumerate(axes)))
    zero = " ".join(f"{cx},{cy}" for _ in axes)
    out.append(f'<polygon points="{zero}" fill="url(#s-area)" stroke="{C["cyan"]}" stroke-width="2" stroke-linejoin="round">'
               f'<animate attributeName="points" from="{zero}" to="{full}" dur="1.4s" begin=".2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></polygon>')
    for i, (_, v) in enumerate(axes):
        x, y = pt(i, v)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{C["bg1"]}" stroke="{C["cyan"]}" stroke-width="2" opacity="0">'
                   f'<animate attributeName="opacity" from="0" to="1" begin="1.5s" dur=".4s" fill="freeze"/></circle>')

    # stack columns
    sx, sy = 500, 40
    out.append(f'<line x1="470" y1="36" x2="470" y2="{H-36}" stroke="{C["line"]}"/>')
    palette = ["violet", "green", "cyan", "amber", "pink", "orange"]
    y = sy
    for k, (cat, items) in enumerate(stack):
        col = palette[k % len(palette)]
        d = 0.15 + k * 0.12
        out.append(f'<g class="fade" style="animation-delay:{d:.2f}s">')
        out.append(f'<rect x="{sx}" y="{y-11}" width="4" height="14" rx="2" fill="{C[col]}"/>')
        out.append(f'<text x="{sx+12}" y="{y+1}" class="mono" font-size="12" letter-spacing="2" font-weight="700" fill="{C[col]}">{esc(cat.upper())}</text>')
        tx, ty = sx, y + 12
        for it in items:
            w = text_w(it, 12, bold=True) + 22
            if tx + w > W - 30:
                tx, ty = sx, ty + 29
            out.append(f'<g transform="translate({tx:.1f},{ty})"><rect width="{w:.1f}" height="23" rx="7" fill="{C["bg2"]}" stroke="{C["line2"]}"/>'
                       f'<text x="{w/2:.1f}" y="16" text-anchor="middle" class="sans" font-size="12" font-weight="600" fill="{C["text"]}">{esc(it)}</text></g>')
            tx += w + 6
        out.append("</g>")
        y = ty + 23 + 30
    out.append("</svg>")
    return "\n".join(out).replace(f'height="{H}" viewBox="0 0 {W} {H}"', f'height="{max(H, y-6)}" viewBox="0 0 {W} {max(H, y-6)}"')


# ════════════════════════════════════════════════════════════════════════════
# EDUCATION + VOLUNTEERING
# ════════════════════════════════════════════════════════════════════════════
def education(p: dict) -> str:
    H = 276
    out = [svg_open(W, H, "Education and community: " + "; ".join(f"{e['title']}, {e['org']}" for e in p["education"] + p["volunteering"])),
           "<defs>", grad_defs("d"), "</defs>"]
    cw, gap = 491, 16
    groups = [("EDUCATION", p["education"], "violet", 0), ("COMMUNITY", p["volunteering"], "green", cw + gap)]
    for gi, (kicker, items, col, gx) in enumerate(groups):
        out.append(f'<g class="fade" style="animation-delay:{.1+gi*.15:.2f}s"><g transform="translate({gx+1},4)">')
        out.append(f'<rect width="{cw}" height="{H-8}" rx="16" fill="url(#d-card)"/><rect width="{cw}" height="{H-8}" rx="16" fill="url(#d-dots)"/>')
        out.append(f'<rect x=".75" y=".75" width="{cw-1.5}" height="{H-9.5}" rx="16" fill="none" stroke="{C[col]}" stroke-opacity=".35"/>')
        out.append(f'<text x="26" y="38" class="mono" font-size="12.5" letter-spacing="3" font-weight="700" fill="{C[col]}">{kicker}</text>')
        for k, e in enumerate(items):
            y = 70 + k * 112
            out.append(f'<rect x="26" y="{y}" width="3" height="88" rx="1.5" fill="{C[col]}" fill-opacity=".6"/>')
            out.append(f'<text x="42" y="{y+18}" class="sans" font-size="16" font-weight="700" fill="{C["text"]}">{esc(e["title"])}</text>')
            out.append(f'<text x="42" y="{y+40}" class="sans" font-size="13.5" font-weight="600" fill="{C[col]}">{esc(e["org"])}</text>')
            out.append(f'<text x="{cw-24}" y="{y+40}" text-anchor="end" class="mono" font-size="12" fill="{C["muted"]}">{esc(e["when"])}</text>')
            for j, ln in enumerate(wrap(e["note"], 13, cw - 70)[:2]):
                out.append(f'<text x="42" y="{y+63+j*18}" class="sans" font-size="13" fill="{C["muted"]}">{esc(ln)}</text>')
        out.append("</g></g>")
    out.append("</svg>")
    return "\n".join(out)


# ════════════════════════════════════════════════════════════════════════════
# SECTION TITLES, DIVIDER, FOOTER
# ════════════════════════════════════════════════════════════════════════════
def title(num: str, kicker: str, text: str, col: str = "cyan") -> str:
    H = 74
    css = ".sweep{animation:sweep 3.5s ease-in-out infinite}@keyframes sweep{0%{transform:translateX(-120px)}100%{transform:translateX(1000px)}}"
    out = [svg_open(W, H, f"{kicker}: {text}", css), "<defs>", grad_defs("t"),
           f'<linearGradient id="t-l" x1="0" x2="1"><stop offset="0" stop-color="{C[col]}"/><stop offset=".35" stop-color="{C["violet"]}" stop-opacity=".6"/><stop offset="1" stop-color="{C["line"]}" stop-opacity="0"/></linearGradient>',
           f'<linearGradient id="t-s" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
           f'<clipPath id="t-c"><rect x="0" y="62" width="{W}" height="2"/></clipPath>',
           "</defs>"]
    out.append(f'<text x="4" y="22" class="mono" font-size="13" letter-spacing="3" fill="{C[col]}">{esc(num)} ── {esc(kicker.upper())}</text>')
    out.append(f'<text x="2" y="52" class="sans" font-size="28" font-weight="800" fill="{C["text"]}">{esc(text)}</text>')
    out.append(f'<rect x="0" y="62" width="{W}" height="2" rx="1" fill="url(#t-l)"/>')
    out.append(f'<g clip-path="url(#t-c)"><rect class="sweep" x="0" y="62" width="120" height="2" fill="url(#t-s)"/></g>')
    out.append("</svg>")
    return "\n".join(out)


def footer(p: dict) -> str:
    H = 200
    css = ".w1{animation:wave 9s ease-in-out infinite alternate}.w2{animation:wave 13s ease-in-out infinite alternate-reverse}" \
          "@keyframes wave{to{transform:translateX(-160px)}}"
    out = [svg_open(W, H, f"“{p['quote']}”: {p['name']}", css), "<defs>", grad_defs("f"),
           f'<linearGradient id="f-w1" x1="0" x2="1"><stop offset="0" stop-color="{C["violet"]}" stop-opacity=".55"/><stop offset="1" stop-color="{C["cyan"]}" stop-opacity=".35"/></linearGradient>',
           f'<linearGradient id="f-w2" x1="0" x2="1"><stop offset="0" stop-color="{C["pink"]}" stop-opacity=".35"/><stop offset="1" stop-color="{C["violet"]}" stop-opacity=".45"/></linearGradient>',
           f'<clipPath id="f-c"><rect width="{W}" height="{H}" rx="22"/></clipPath>', "</defs>"]
    out.append(f'<g clip-path="url(#f-c)"><rect width="{W}" height="{H}" fill="url(#f-card)"/>')

    def wave(amp, base, period):
        d = f"M0 {base}"
        for x in range(0, W + 400, 20):
            d += f" L{x} {base + amp*math.sin(x/period*2*math.pi):.1f}"
        return d + f" L{W+400} {H} L0 {H}Z"
    out.append(f'<path class="w2" d="{wave(12,140,320)}" fill="url(#f-w2)"/>')
    out.append(f'<path class="w1" d="{wave(10,155,260)}" fill="url(#f-w1)"/>')
    out.append("</g>")
    out.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22" fill="none" stroke="url(#f-edge)" stroke-width="1.5"/>')
    out.append(f'<g class="fade" style="animation-delay:.2s"><text x="{W/2}" y="66" text-anchor="middle" class="sans" font-size="24" font-weight="700" fill="{C["text"]}">“{esc(p["quote"])}”</text></g>')
    out.append(f'<g class="fade" style="animation-delay:.5s"><text x="{W/2}" y="98" text-anchor="middle" class="mono" font-size="13.5" fill="{C["muted"]}">'
               f'— {esc(p["name"])} · {esc(p["location"])}</text></g>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    p = load_profile()
    print("Building static assets…")
    write(ASSETS / "hero.svg", hero(p))
    write(ASSETS / "about.svg", about(p))
    write(ASSETS / "impact.svg", impact(p))
    write(ASSETS / "experience.svg", experience(p))
    write(ASSETS / "skills.svg", skills(p))
    write(ASSETS / "education.svg", education(p))
    write(ASSETS / "footer.svg", footer(p))
    titles = [
        ("01", "about", "Who I am", "cyan"),
        ("02", "impact", "Impact by the numbers", "violet"),
        ("03", "experience", "Where I've built", "pink"),
        ("04", "stack", "Tools of the trade", "green"),
        ("05", "projects", "Things I've shipped", "amber"),
        ("06", "analytics", "GitHub, by the numbers", "cyan"),
        ("07", "problem solving", "Competitive programming", "orange"),
        ("08", "education", "Learning & giving back", "violet"),
    ]
    for num, kicker, text, col in titles:
        write(ASSETS / "titles" / f"{num}-{kicker.replace(' ', '-')}.svg", title(num, kicker, text, col))


if __name__ == "__main__":
    main()
