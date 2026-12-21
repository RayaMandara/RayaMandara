#!/usr/bin/env python3
"""Generate the paper-zine profile header SVGs (light + dark)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import json

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
THEME = CONFIG["theme"]

BUL = ["JAN", "FEB", "MAR", "APR", "MEI", "JUN", "JUL", "AGU", "SEP", "OKT", "NOV", "DES"]

MONO = "'Courier New', ui-monospace, monospace"
DISPLAY = "'Arial Black', 'Arial Bold', Arial, sans-serif"
SANS = "system-ui, -apple-system, 'Segoe UI', Arial, sans-serif"


def get_local_now() -> datetime:
    try:
        tz = ZoneInfo(CONFIG["timezone"])
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=int(CONFIG.get("timezone_offset_hours", 8))))
    return datetime.now(tz)


def clock_label(now: datetime) -> str:
    return f"{now.day} {BUL[now.month - 1]} \u00b7 {now.strftime('%H:%M')} {CONFIG['timezone_label']}"


def sticker(x: int, y: int, w: int, h: int, rot: float, cx: int, cy: int, pal: dict,
            cap: str, value: str, value_size: int = 16) -> str:
    """A paper sticker: hard offset shadow, ink border, rotated."""
    tx = f' transform="rotate({rot} {cx} {cy})"'
    return (
        f'<g{tx}>'
        f'<rect x="{x + 3}" y="{y + 4}" width="{w}" height="{h}" rx="10" fill="{pal["ink"]}" fill-opacity="0.16"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{pal["sticker"]}" stroke="{pal["ink"]}" stroke-width="2"/>'
        f'<text x="{x + 16}" y="{y + 25}" font-family="{MONO}" font-size="10" font-weight="700" '
        f'letter-spacing="2" fill="{pal["acc"]}">{escape(cap.upper())}</text>'
        f'<text x="{x + 16}" y="{y + 25 + value_size + 8}" font-family="{MONO}" font-size="{value_size}" '
        f'font-weight="700" fill="{pal["ink"]}">{escape(value)}</text>'
        f"</g>"
    )


def build_svg(now: datetime, theme: str) -> str:
    pal = THEME[theme]
    name = escape(CONFIG["display_name"])
    user = escape(CONFIG["username"])
    upper = name.upper()
    first, _, rest = upper.partition(" ")

    eyebrow = f"PROFIL GITHUB / @{user}"
    tagline = "bikin ide kasar jadi web yang jalan"
    sub = "student yang ngoding web app dari Indonesia, kerja pakai waktu WITA."
    links = f"repositories   \u00b7   instagram @{user.lower()}"
    focus = "Web apps, UI & automation"

    # Stickers, right column (x 860..1160)
    s1 = sticker(872, 52, 254, 66, -4, 999, 85, pal, "sekarang", clock_label(now), 17)
    s2 = sticker(886, 148, 254, 74, 3, 1013, 185, pal, "lagi fokus", focus, 15)
    s3 = (
        '<g transform="rotate(-7 966 302)">'
        f'<circle cx="969" cy="306" r="50" fill="{pal["ink"]}" fill-opacity="0.16"/>'
        f'<circle cx="966" cy="302" r="50" fill="{pal["sticker"]}" stroke="{pal["ink"]}" stroke-width="2" stroke-dasharray="6 5"/>'
        f'<text x="966" y="298" text-anchor="middle" font-family="{DISPLAY}" font-size="17" fill="{pal["ink"]}">PPLG</text>'
        f'<text x="966" y="320" text-anchor="middle" font-family="{DISPLAY}" font-size="17" fill="{pal["sky"]}">\u201924</text>'
        "</g>"
    )

    title = f"{name} - Paper Zine profile header ({theme})"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="430" viewBox="0 0 1200 430" role="img">
  <title>{escape(title)}</title>
  <defs>
    <clipPath id="hClip"><rect width="1200" height="430" rx="18"/></clipPath>
    <pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{pal["ink"]}" fill-opacity="0.10"/>
    </pattern>
  </defs>
  <g clip-path="url(#hClip)">
    <rect width="1200" height="430" fill="{pal["bg"]}"/>
    <rect width="1200" height="430" fill="url(#dots)"/>

    <!-- washi tape: purpose = collage layer that separates header from page -->
    <rect x="-30" y="-8" width="180" height="28" fill="{pal["tape"]}" fill-opacity="0.5" transform="rotate(-3 60 6)"/>
    <rect x="1050" y="-8" width="150" height="28" fill="{pal["tape"]}" fill-opacity="0.32" transform="rotate(4 1125 6)"/>

    <!-- left column -->
    <text x="48" y="74" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="3.4" fill="{pal["acc"]}">{escape(eyebrow)}</text>
    <text x="46" y="152" font-family="{DISPLAY}" font-size="62" letter-spacing="-1.5" fill="{pal["sky"]}">{escape(first)}</text>
    <text x="46" y="210" font-family="{DISPLAY}" font-size="62" letter-spacing="-1.5" fill="{pal["sky"]}">{escape(rest)}</text>
    <path d="M48 233 C 112 225, 176 241, 236 232 S 356 228, 420 234" fill="none" stroke="{pal["sky"]}" stroke-width="5" stroke-linecap="round"/>
    <text x="48" y="274" font-family="{MONO}" font-size="17" font-weight="700" fill="{pal["acc"]}">{escape(tagline)}</text>
    <text x="48" y="308" font-family="{SANS}" font-size="15" fill="{pal["muted"]}">{escape(sub)}</text>
    <text x="48" y="352" font-family="{MONO}" font-size="14" font-weight="700" fill="{pal["ink"]}">{escape(links)}</text>

    <!-- right column: stickers -->
    {s1}
    {s2}
    {s3}
  </g>
  <rect x="0.75" y="0.75" width="1198.5" height="428.5" rx="18" fill="none" stroke="{pal["line"]}" stroke-width="1.5"/>
</svg>
'''


def main() -> None:
    now = get_local_now()
    out_dir = ROOT / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (out_dir / f"hero-{theme}.svg").write_text(build_svg(now, theme), encoding="utf-8")
    print(f"Generated hero-light.svg and hero-dark.svg ({now.strftime('%Y-%m-%d %H:%M %Z')})")


if __name__ == "__main__":
    main()
