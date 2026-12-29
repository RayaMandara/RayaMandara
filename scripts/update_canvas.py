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
    c_cfg = CONFIG["canvas"]
    palette = c_cfg["palette"]
    w, h = int(c_cfg["width"]), int(c_cfg["height"])
    cell, pitch = 65, 74
    left, top = 74, 53
    svg_w = left + w * pitch + 27
    svg_h = top + h * pitch + 27
    recent = data.get("recent", [])
    latest = recent[0] if recent else None
    tiles = []

    for y, row in enumerate(data["grid"]):
        for x, color in enumerate(row):
            color = color if color in palette else "obsidian"
            px, py = left + x * pitch, top + y * pitch
            is_latest = latest and latest.get("x") == x and latest.get("y") == y
            tiles.append(
                f'<rect x="{px}" y="{py}" width="{cell}" height="{cell}" fill="{palette[color]}">'
                f'<title>({x},{y}) · {escape(color)}</title></rect>'
            )
            if is_latest:
                tiles.append(
                    f'<path d="M{px + 45} {py + 7}h13v13Z" fill="#FFF" stroke="#251B18" stroke-width="2"/>'
                )

    labels = [
        f'<text x="{left + x * pitch + cell / 2}" y="35">{x}</text>'
        for x in range(w)
    ] + [
        f'<text x="38" y="{top + y * pitch + 42}">{y}</text>'
        for y in range(h)
    ]
    title = f"Kanvas bersama {w} × {h}"
    if latest:
        title += f" · Terakhir diwarnai oleh @{latest['user']} ({latest['x']},{latest['y']})"

    light, dark = THEME["light"], THEME["dark"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}" role="img">
  <title>{escape(title)}</title>
  <style>
    .surface {{ fill: {light["bg"]}; }}
    .coordinates {{ fill: {light["ink"]}; }}
    @media (prefers-color-scheme: dark) {{
      .surface {{ fill: {dark["bg"]}; }}
      .coordinates {{ fill: {dark["ink"]}; }}
    }}
  </style>
  <rect class="surface" width="{svg_w}" height="{svg_h}"/>
  <g class="coordinates" text-anchor="middle" font-family="Arial, sans-serif" font-size="24">{"".join(labels)}</g>
  {"".join(tiles)}
</svg>
'''


def issue_url(x: int, y: int, color: str) -> str:
    repo = CONFIG["repo"]
    title = f"paint|x={x}|y={y}|color={color}"
    body = "Perintah untuk menggambar satu piksel berisi koordinat dan warna di judul Issue."
    return f"https://github.com/{repo}/issues/new?title={quote(title, safe='')}&body={quote(body)}"


def build_readme_block() -> str:
    c_cfg = CONFIG["canvas"]
    colors = tuple(c_cfg["palette"])
    w, h = int(c_cfg["width"]), int(c_cfg["height"])
    quick_x, quick_y = w // 2 - 1, h // 2
    color_links = " · ".join(f"[{color}]({issue_url(quick_x, quick_y, color)})" for color in colors)
    rows = []
    for y in range(h):
        links = " · ".join(f"[{x},{y}]({issue_url(x, y, colors[0])})" for x in range(w))
        rows.append(f"**Baris {y}** · {links}")

    return "\n".join([
        START_MARKER,
        f'<img src="assets/canvas.svg" width="100%" alt="Papan piksel {w} kolom dan {h} baris. Sudut putih menandai piksel terakhir.">',
        "",
        f"Coba kotak **({quick_x},{quick_y})** · {color_links}",
        "",
        "<details>",
        "<summary>Pilih koordinat lain</summary>",
        "",
        "Klik koordinat, lalu ubah nilai `color` di judul Issue sebelum mengirimnya.",
        "",
        "Warna yang tersedia · " + ", ".join(f"`{color}`" for color in colors),
        "",
        "\n\n".join(rows),
        "",
        "</details>",
        END_MARKER,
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
