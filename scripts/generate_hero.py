#!/usr/bin/env python3
"""Render the profile cover in both GitHub color schemes."""

from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def build_svg(theme: str) -> str:
    pal = CONFIG["theme"][theme]
    first, _, rest = escape(CONFIG["display_name"]).partition(" ")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="372" viewBox="0 0 960 372" role="img">
  <title>{first} {rest} | Bengkel Web</title>
  <rect width="960" height="372" fill="{pal["bg"]}"/>
  <path d="M36 62H924M36 315H924" stroke="{pal["line"]}"/>
  <g font-family="Arial, sans-serif" font-size="26" font-weight="700" fill="{pal["ink"]}">
    <text x="36" y="45">Bengkel Web</text>
    <text x="924" y="45" text-anchor="end">@{escape(CONFIG["username"])}</text>
    <text x="36" y="352">PPLG 2024</text>
    <text x="924" y="352" text-anchor="end">{escape(CONFIG["location"])} · {escape(CONFIG["timezone_label"])}</text>
  </g>
  <g fill="{pal["ink"]}" font-family="Georgia, 'Times New Roman', serif" font-size="121" font-weight="700" letter-spacing="-6">
    <text x="31" y="168">{first}</text>
    <text x="31" y="282">{rest}</text>
  </g>
  <g transform="translate(647 78)">
    <path d="M32 0H276V216H0V32Z" fill="{pal["sticker"]}"/>
    <path d="M0 184H32V152H64V120H96V88H128V56H160V24H192V56H224V88H256V216H0Z" fill="{pal["acc"]}"/>
    <path d="M32 184H64V216H32ZM96 152H128V184H96ZM160 120H192V152H160ZM224 88H256V120H224Z" fill="{pal["bg"]}"/>
    <path d="M0 32H32V0M244 0H276V32M276 184V216H244" fill="none" stroke="{pal["line"]}" stroke-width="2"/>
    <rect x="224" y="24" width="32" height="32" fill="{pal["ink"]}"/>
  </g>
</svg>
'''


def main() -> None:
    for theme in CONFIG["theme"]:
        (ROOT / "assets" / f"hero-{theme}.svg").write_text(build_svg(theme), encoding="utf-8")


if __name__ == "__main__":
    main()
