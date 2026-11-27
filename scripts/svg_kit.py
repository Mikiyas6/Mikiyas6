"""Design system for the profile figures.

Datasheet aesthetic: transparent backgrounds that sit on GitHub's own page
colour, GitHub's native font stacks, 1px hairlines, monochrome ink and a
single signal-orange accent. Every figure is rendered twice (light + dark)
and swapped with <picture> in the README.
"""
from __future__ import annotations

import json
import os
from html import escape as _escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
GENERATED = ASSETS / "generated"

THEMES = {
    "dark": {"ink": "#E6EDF3", "muted": "#8B949E", "rule": "#30363D", "faint": "#21262D",
             "cell": "#161B22", "accent": "#FF6B2C", "page": "#0D1117"},
    "light": {"ink": "#1F2328", "muted": "#59636E", "rule": "#D0D7DE", "faint": "#EAEEF2",
              "cell": "#EFF2F5", "accent": "#E4530F", "page": "#FFFFFF"},
}

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
W = 1000


def esc(s) -> str:
    return _escape(str(s), quote=True)


def load_profile() -> dict:
    return json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))


def write(path: Path, svg: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg.strip() + "\n", encoding="utf-8")
    print(f"  wrote {path.relative_to(ROOT)}")


def write_both(folder: Path, name: str, fn, *args) -> None:
    for mode, t in THEMES.items():
        write(folder / f"{name}-{mode}.svg", fn(t, *args))


def mix(a: str, b: str, t: float) -> str:
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def text_w(s: str, size: float, mono: bool = False, weight: int = 400) -> float:
    if mono:
        return len(s) * size * 0.602
    narrow, wide = set("iljtfr.,:;'|!I ()[]·"), set("mwMW@%&")
    w = 0.0
    for ch in s:
        w += 0.30 if ch in narrow else 0.84 if ch in wide else 0.63 if (ch.isupper() or ch.isdigit()) else 0.53
    return w * size * (1.05 if weight >= 600 else 1.0)


def wrap(s: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if text_w(trial, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def fmt(n) -> str:
    return "—" if n is None else f"{int(n):,}"


def svg_open(w: int, h: int, title: str, t: dict, css: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">
<title>{esc(title)}</title>
<style>
  text{{font-family:{SANS};fill:{t['ink']}}}
  .m{{font-family:{MONO};font-variant-numeric:tabular-nums}}
  .mu{{fill:{t['muted']}}}
  .ac{{fill:{t['accent']}}}
  .cap{{font-family:{MONO};font-size:11.5px;letter-spacing:.12em;fill:{t['muted']}}}
  .hl{{stroke:{t['rule']};stroke-width:1;shape-rendering:crispEdges}}
  .ink{{stroke:{t['ink']};stroke-width:1;shape-rendering:crispEdges}}
  .live{{animation:live 1.6s ease-in-out infinite}}
  @keyframes live{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
  {css}
</style>"""


def header(t: dict, num: str, label: str, caption: str = "", w: int = W, y: int = 0) -> str:
    """Datasheet section header: index + label left, caption right, ink rule under."""
    return (f'<rect x="0" y="{y+5}" width="8" height="8" fill="{t["accent"]}"/>'
            f'<text x="18" y="{y+13}" class="m" font-size="12" letter-spacing=".14em" font-weight="600">{esc(num)}</text>'
            f'<text x="{18+text_w(num,12,True)+16:.0f}" y="{y+13}" class="m" font-size="12" letter-spacing=".14em">{esc(label.upper())}</text>'
            f'<text x="{w}" y="{y+13}" text-anchor="end" class="cap">{esc(caption.upper())}</text>'
            f'<line x1="0" y1="{y+24.5}" x2="{w}" y2="{y+24.5}" class="ink"/>')


def env_token() -> str | None:
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")


_ICONS = None


def icon(slug: str, x: float, y: float, size: float, color: str) -> str:
    """Simple Icons logo (CC0) as a filled path at (x, y), `size` px square."""
    global _ICONS
    if _ICONS is None:
        _ICONS = json.loads((ROOT / "data" / "icons.json").read_text(encoding="utf-8"))
    ic = _ICONS[slug]
    return (f'<path transform="translate({x:.1f},{y:.1f}) scale({size/24:.4f})" d="{ic["d"]}" fill="{color}">'
            f'<title>{esc(ic["title"])}</title></path>')


def icon_title(slug: str) -> str:
    global _ICONS
    if _ICONS is None:
        _ICONS = json.loads((ROOT / "data" / "icons.json").read_text(encoding="utf-8"))
    return _ICONS[slug]["title"]
