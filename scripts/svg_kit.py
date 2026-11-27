"""Shared design tokens and SVG helpers for the profile assets.

Everything here is stdlib-only so the GitHub Action needs no installs.
SVGs are rendered by GitHub through <img>, so: no JS, no external fonts,
no external images. CSS animations + SMIL are fine.
"""
from __future__ import annotations

import json
import math
import os
from html import escape as _escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
GENERATED = ASSETS / "generated"

# ── Design tokens ────────────────────────────────────────────────────────────
C = {
    "bg0": "#070A14",
    "bg1": "#0B1020",
    "bg2": "#111833",
    "panel": "#0F152B",
    "line": "#1E2A4A",
    "line2": "#2A3866",
    "text": "#E6EDF7",
    "muted": "#8D9AC0",
    "dim": "#5B6890",
    "violet": "#A78BFA",
    "indigo": "#6366F1",
    "cyan": "#22D3EE",
    "pink": "#F472B6",
    "green": "#34D399",
    "amber": "#FBBF24",
    "orange": "#FB923C",
    "red": "#F87171",
}
ACCENTS = ["violet", "cyan", "pink", "green", "amber", "orange", "indigo"]

SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', SFMono-Regular, Consolas, 'Liberation Mono', Menlo, monospace"


def esc(s) -> str:
    return _escape(str(s), quote=True)


def load_profile() -> dict:
    return json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))


def write(path: Path, svg: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg.strip() + "\n", encoding="utf-8")
    print(f"  wrote {path.relative_to(ROOT)}  ({len(svg):,} bytes)")


def text_w(s: str, size: float, mono: bool = False, bold: bool = False) -> float:
    """Rough text width estimate (no font metrics available server-side)."""
    if mono:
        return len(s) * size * 0.61
    narrow = set("iljtf.,:;'|!I ()[]")
    wide = set("mwMW@%&")
    w = 0.0
    for ch in s:
        if ch in narrow:
            w += 0.32
        elif ch in wide:
            w += 0.86
        elif ch.isupper() or ch.isdigit():
            w += 0.64
        else:
            w += 0.54
    return w * size * (1.06 if bold else 1.0)


def wrap(s: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if text_w(trial, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fmt_num(n: int | float | None) -> str:
    if n is None:
        return "—"
    n = int(n)
    if n >= 10_000:
        return f"{n/1000:.1f}k".replace(".0k", "k")
    return f"{n:,}"


# ── Reusable SVG fragments ──────────────────────────────────────────────────
def svg_open(w: int, h: int, title: str, extra_css: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">
<title id="t">{esc(title)}</title>
<style>
  .sans{{font-family:{SANS}}}
  .mono{{font-family:{MONO}}}
  .fade{{opacity:0;animation:fadeUp .8s cubic-bezier(.2,.7,.2,1) forwards}}
  @keyframes fadeUp{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
  @keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
  @keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
  @media (prefers-reduced-motion: reduce){{*{{animation:none!important}} .fade{{opacity:1}}}}
  {extra_css}
</style>"""


def grad_defs(uid: str = "g") -> str:
    """Brand gradients: `{uid}-brand` (violet→cyan→pink), shimmer variant, card bg."""
    return f"""
<linearGradient id="{uid}-brand" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{C['violet']}"/><stop offset=".5" stop-color="{C['cyan']}"/><stop offset="1" stop-color="{C['pink']}"/>
</linearGradient>
<linearGradient id="{uid}-card" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{C['bg2']}"/><stop offset="1" stop-color="{C['bg0']}"/>
</linearGradient>
<linearGradient id="{uid}-edge" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{C['violet']}" stop-opacity=".55"/>
  <stop offset=".45" stop-color="{C['line']}" stop-opacity=".9"/>
  <stop offset="1" stop-color="{C['cyan']}" stop-opacity=".45"/>
</linearGradient>
<pattern id="{uid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">
  <circle cx="1.2" cy="1.2" r="1.2" fill="#FFFFFF" fill-opacity=".05"/>
</pattern>"""


def card_frame(w: int, h: int, uid: str = "g", r: int = 18, dots: bool = True) -> str:
    out = f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-card)"/>'
    if dots:
        out += f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-dots)"/>'
    out += f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="none" stroke="url(#{uid}-edge)" stroke-width="1.5"/>'
    return out


def chip(x: float, y: float, label: str, color: str = "violet", size: float = 13, h: int = 26, lead: float = 0) -> tuple[str, float]:
    """Pill with tinted background; `lead` reserves room for an icon. Returns (svg, width)."""
    col = C.get(color, color)
    w = text_w(label, size, bold=True) + 24 + lead
    svg = (
        f'<g transform="translate({x:.1f},{y:.1f})">'
        f'<rect width="{w:.1f}" height="{h}" rx="{h/2}" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".45"/>'
        f'<text x="{(w+lead)/2:.1f}" y="{h/2+size*0.36:.1f}" text-anchor="middle" class="sans" font-size="{size}" font-weight="600" fill="{col}">{esc(label)}</text>'
        f"</g>"
    )
    return svg, w


def section_label(x: float, y: float, kicker: str, title: str, uid: str = "g") -> str:
    return (
        f'<text x="{x}" y="{y}" class="mono" font-size="13" letter-spacing="3" fill="{C["cyan"]}">{esc(kicker.upper())}</text>'
        f'<text x="{x}" y="{y+30}" class="sans" font-size="24" font-weight="700" fill="{C["text"]}">{esc(title)}</text>'
    )


def ring(cx, cy, r, pct, color, stroke=9, delay=0.0, track=None, dur=1.6) -> str:
    """Animated progress ring starting at 12 o'clock."""
    circ = 2 * math.pi * r
    target = circ * (1 - max(0, min(pct, 100)) / 100)
    track = track or C["line"]
    col = C.get(color, color)
    return f"""<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{stroke}"/>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="{stroke}" stroke-linecap="round"
  stroke-dasharray="{circ:.2f}" stroke-dashoffset="{circ:.2f}" transform="rotate(-90 {cx} {cy})">
  <animate attributeName="stroke-dashoffset" from="{circ:.2f}" to="{target:.2f}" dur="{dur}s" begin="{delay}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/>
</circle>"""


def env_token() -> str | None:
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
