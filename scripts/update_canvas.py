#!/usr/bin/env python3
"""Multiplayer 8x6 pixel canvas updater, SVG renderer, and README control injector."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import argparse
import json
import re

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
THEME = CONFIG["theme"]
DATA_FILE = ROOT / "data" / "canvas.json"
SVG_FILE = ROOT / "assets" / "canvas.svg"
README_FILE = ROOT / "README.md"
START_MARKER = "<!-- PIXEL_CANVAS:START -->"
END_MARKER = "<!-- PIXEL_CANVAS:END -->"

PAINT_RE = re.compile(r"^paint\|x=(\d{1,2})\|y=(\d{1,2})\|color=([a-zA-Z0-9_<>/-]+)$")
USER_RE = re.compile(r"^[A-Za-z0-9_-]{1,39}$")


def get_local_now() -> datetime:
    try:
        tz = ZoneInfo(CONFIG["timezone"])
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=int(CONFIG.get("timezone_offset_hours", 8))))
    return datetime.now(tz)


def parse_paint_command(title: str) -> tuple[int, int, str] | tuple[None, None, str]:
    c_cfg = CONFIG["canvas"]
    palette = c_cfg["palette"]
    w, h = int(c_cfg["width"]), int(c_cfg["height"])

    match = PAINT_RE.fullmatch(title.strip())
    if not match:
        return None, None, "Invalid format. Use: `paint|x=0..7|y=0..5|color=cyan`"
    x, y, color = int(match.group(1)), int(match.group(2)), match.group(3).lower()
    if not (0 <= x < w and 0 <= y < h):
        return None, None, f"Out of bounds. Allowed coordinates: x=0..{w - 1}, y=0..{h - 1}."
    if color not in palette:
        return None, None, f"Invalid color. Allowed palette: {', '.join(palette.keys())}."
    return x, y, color


def render_canvas_svg(data: dict) -> str:
    pal = THEME["light"]
    c_cfg = CONFIG["canvas"]
    palette: dict[str, str] = c_cfg["palette"]
    w, h = int(c_cfg["width"]), int(c_cfg["height"])
    cell, gap = 74, 8
    pad_x, pad_y = 66, 86
    svg_w = pad_x * 2 + w * cell + (w - 1) * gap
    svg_h = pad_y + h * cell + (h - 1) * gap + 78

    recent = data.get("recent", [])
    latest = recent[0] if recent else None
    tiles: list[str] = []

    for x in range(w):
        cx = pad_x + x * (cell + gap) + cell // 2
        tiles.append(f'<text x="{cx}" y="{pad_y - 14}" text-anchor="middle" class="mono" font-size="11" fill="{pal["muted"]}">{x}</text>')
    for y in range(h):
        cy = pad_y + y * (cell + gap) + cell // 2 + 4
        tiles.append(f'<text x="{pad_x - 20}" y="{cy}" text-anchor="end" class="mono" font-size="11" fill="{pal["muted"]}">{y}</text>')

    grid = data["grid"]
    for y in range(h):
        for x in range(w):
            color_name = grid[y][x] if grid[y][x] in palette else "obsidian"
            hex_col = palette[color_name]
            px = pad_x + x * (cell + gap)
            py = pad_y + y * (cell + gap)
            is_last = bool(latest and latest.get("x") == x and latest.get("y") == y)
            stroke = pal["sky"] if is_last else pal["ink"]
            sw = "2.5" if is_last else "1.5"
            cls = ' class="latest"' if is_last else ""
            tip = escape(f"({x},{y}) = {color_name} ({hex_col})")
            tiles.append(
                f'<rect{cls} x="{px}" y="{py}" width="{cell}" height="{cell}" rx="10" '
                f'fill="{hex_col}" stroke="{stroke}" stroke-width="{sw}"><title>{tip}</title></rect>'
            )

    ticker_parts = [f"@{escape(r['user'])} ({r['x']},{r['y']} {escape(r['color'])})" for r in recent[:5]]
    ticker = "  |  ".join(ticker_parts) if ticker_parts else "No painters yet. Claim the first pixel!"
    footer_y = pad_y + h * cell + (h - 1) * gap + 42

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}" role="img">
  <title>{escape(CONFIG['username'])} Live Multiplayer Pixel Canvas ({w}x{h})</title>
  <defs>
    <clipPath id="cClip"><rect width="{svg_w}" height="{svg_h}" rx="16"/></clipPath>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace; }}
      .latest {{ animation: ping 2s ease-in-out infinite; }}
      @keyframes ping {{ 0%, 100% {{ stroke-opacity: 1; }} 50% {{ stroke-opacity: 0.35; }} }}
      @media (prefers-reduced-motion: reduce) {{ .latest {{ animation: none; }} }}
    </style>
  </defs>
  <g clip-path="url(#cClip)">
    <rect width="{svg_w}" height="{svg_h}" fill="{pal["bg"]}"/>
    <text x="{pad_x}" y="42" class="mono" font-size="13" font-weight="700" fill="{pal["acc"]}" letter-spacing="1.4">KANVAS BERSAMA ({w}x{h})</text>
    <text x="{svg_w - pad_x}" y="42" text-anchor="end" class="mono" font-size="11" fill="{pal["ink"]}">DI-GERAKKAN OLEH GITHUB ISSUES</text>
    <line x1="{pad_x}" y1="56" x2="{svg_w - pad_x}" y2="56" stroke="{pal["muted"]}" stroke-width="1.4"/>
    {''.join(tiles)}
    <rect x="{pad_x}" y="{footer_y - 22}" width="{svg_w - pad_x * 2}" height="38" rx="8" fill="{pal["sticker"]}" stroke="{pal["ink"]}" stroke-width="1.4"/>
    <text x="{pad_x + 16}" y="{footer_y + 1}" class="mono" font-size="11" fill="{pal["muted"]}">TERAKHIR: {ticker}</text>
  </g>
  <rect x="0.75" y="0.75" width="{svg_w - 1.5}" height="{svg_h - 1.5}" rx="16" fill="none" stroke="{pal["line"]}" stroke-width="1.5"/>
</svg>'''


def issue_url(x: int, y: int, color: str) -> str:
    repo = CONFIG["repo"]
    title = f"paint|x={x}|y={y}|color={color}"
    body = "Click+Submit+to+paint+this+pixel+on+my+profile!"
    return f"https://github.com/{repo}/issues/new?title={quote(title, safe='|=')}&body={body}"


def build_readme_block() -> str:
    c_cfg = CONFIG["canvas"]
    palette: dict[str, str] = c_cfg["palette"]
    w, h = int(c_cfg["width"]), int(c_cfg["height"])
    swatch_line = " &nbsp; ".join(f"`{name}` (`{hx}`)" for name, hx in palette.items())
    rows = [
        "| " + " | ".join(
            f"[`{x},{y}`]({issue_url(x, y, ['cyan','emerald','amber','rose','violet','white','slate','obsidian'][x % len(palette)])})"
            for x in range(w)
        ) + " |"
        for y in range(h)
    ]
    header = "| " + " | ".join(f"x={x}" for x in range(w)) + " |"
    sep = "| " + " | ".join(":---:" for _ in range(w)) + " |"
    color_links = " · ".join(
        f"[**{col}**]({issue_url(2, 3, col)})" for col in palette
    )

    return "\n".join([
        START_MARKER,
        '<div align="center"><img src="assets/canvas.svg" width="100%" alt="Kanvas piksel 8x6 barengan" /></div>',
        "",
        "<details><summary><strong>Catat satu piksel (buka GitHub Issue yang sudah terisi)</strong></summary>",
        "",
        f"**Palet:** {swatch_line}",
        f"**Pilih warna cepat di `(2,3)`:** {color_links}",
        "",
        "**Atau klik koordinat mana pun untuk membuka Issue siap kirim (ubah `color=` dulu):**",
        "", header, sep, *rows, "", "</details>", END_MARKER,
    ])


def inject_readme(block: str) -> None:
    if not README_FILE.exists():
        return
    content = README_FILE.read_text(encoding="utf-8")
    if START_MARKER not in content or END_MARKER not in content:
        return
    pattern = re.compile(re.escape(START_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER))
    updated = pattern.sub(block, content, count=1)
    README_FILE.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", default="")
    parser.add_argument("--user", default="")
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--result-file", default="")
    args = parser.parse_args()

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    result = {"ok": True, "message": "Rendered canvas."}

    if not args.render_only:
        x, y, info = parse_paint_command(args.title)
        if x is None or y is None:
            result = {"ok": False, "message": info}
        else:
            safe_user = args.user if USER_RE.fullmatch(args.user) else "visitor"
            data["grid"][y][x] = info
            entry = {"user": safe_user, "x": x, "y": y, "color": info, "timestamp": get_local_now().isoformat(timespec="seconds")}
            max_recent = int(CONFIG["canvas"].get("max_recent", 5))
            data["recent"] = ([entry] + data.get("recent", []))[:max_recent]
            DATA_FILE.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            result = {"ok": True, "message": f"Painted pixel `({x},{y})` with `{info}` for @{safe_user}!"}

    SVG_FILE.parent.mkdir(parents=True, exist_ok=True)
    SVG_FILE.write_text(render_canvas_svg(data), encoding="utf-8")
    inject_readme(build_readme_block())

    if args.result_file:
        Path(args.result_file).write_text(json.dumps(result), encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
