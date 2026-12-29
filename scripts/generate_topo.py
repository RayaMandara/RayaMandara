#!/usr/bin/env python3
"""Draw a rolling isometric city from public GitHub contributions."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from math import log2
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import json
import re
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
MONTHS = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def get_local_now() -> datetime:
    try:
        tz = ZoneInfo(CONFIG["timezone"])
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=int(CONFIG.get("timezone_offset_hours", 8))))
    return datetime.now(tz)


def parse_count(text: str) -> int | None:
    if re.search(r"\bno\s+contributions?\b", text, re.I):
        return 0
    m = re.search(r"([\d,]+)\s+contributions?", text, re.I)
    return int(m.group(1).replace(",", "")) if m else None


def fetch_year(username: str, year: int) -> dict[date, int]:
    url = f"https://github.com/users/{username}/contributions?from={year}-01-01&to={year}-12-31"
    req = urllib.request.Request(url, headers={"User-Agent": "RayaMandara-Profile/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            page = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return {}

    tips = {}
    for m in re.finditer(r"<tool-tip\b[^>]*for=[\"']([^\"']+)[\"'][^>]*>([\s\S]*?)</tool-tip>", page, re.I):
        tips[m.group(1)] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(2))).strip()

    counts: dict[date, int] = {}
    for m in re.finditer(r"<td\b[^>]*data-date=[\"']([^\"']+)[\"'][\s\S]*?</td>", page, re.I):
        try:
            day = date.fromisoformat(m.group(1)[:10])
        except ValueError:
            continue
        block = m.group(0)
        count = None
        if dm := re.search(r"data-count=[\"'](\d+)[\"']", block, re.I):
            count = int(dm.group(1))
        elif cid := re.search(r"id=[\"']([^\"']+)[\"']", block, re.I):
            if cid.group(1) in tips:
                count = parse_count(tips[cid.group(1)])
        if count is None:
            lvl = re.search(r"data-level=[\"'](\d+)[\"']", block, re.I)
            count = 0 if (lvl and lvl.group(1) == "0") else parse_count(re.sub(r"<[^>]+>", " ", block))
        if count is not None:
            counts[day] = count
    return counts


def tower(day: date, count: int, x: int, y: int) -> str:
    height = 0 if not count else 9 + round(22 * log2(count + 1))
    roof = "#afd9f6"
    faces = ""
    if count:
        roof = "#ffe487" if count >= 10 else "#f7fcff"
        windows = " ".join(f"M-22 {row}l18 9 M4 {row+9}l18 -5" for row in range(6, height-2, 7))
        faces = f"""
    <path d="M-26 0l26 12v{height}l-26 -12Z" fill="#57a6ed"/>
    <path d="M0 12l26 -7v{height}l-26 7Z" fill="#296cba"/>
    <path d="{windows}" stroke="#f3fcff" stroke-width="2" stroke-dasharray="3 3" opacity=".85"/>"""
    return f"""  <g transform="translate({x} {y-height})">
    <title>{day}: {count} kontribusi</title>{faces}
    <path d="M-26 0l26 -7 26 12 -26 7Z" fill="{roof}"/>
  </g>"""


def label(day: date) -> str:
    return f"{day.day} {MONTHS[day.month-1]} {day.year}"


def render_city(counts: dict[date, int], today: date, weeks: int) -> str:
    start = today - timedelta(days=weeks * 7 - 1)
    days = [start + timedelta(days=i) for i in range(weeks * 7)]
    total = sum(counts[day] for day in days)
    active = sum(counts[day] > 0 for day in days)
    peak = max(counts[day] for day in days)
    origin = 88 + round(22 * log2(peak + 1))
    width = 30 * (weeks + 8)
    height = origin + 8 * (weeks - 1) + 14 * 6 + 40
    blocks = []
    for index, day in enumerate(days):
        week, row = divmod(index, 7)
        x = 225 + 30 * (week - row)
        y = origin + 8 * week + 14 * row
        blocks.append(tower(day, counts[day], x, y))
    period = f"{label(start)} sampai {label(today)}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
  <title>{total} kontribusi dalam {active} hari aktif</title>
  <desc>{period}. Satu petak per hari, gedung lebih tinggi berarti lebih banyak kontribusi.</desc>
  <defs>
    <linearGradient id="sky" x2="0" y2="1">
      <stop stop-color="#95d4ff"/>
      <stop offset=".62" stop-color="#e6f6ff"/>
      <stop offset="1" stop-color="#f6fbff"/>
    </linearGradient>
    <path id="cloud" d="M0 0a25 25 0 0 1 28 -25a42 42 0 0 1 80 -4a29 29 0 0 1 31 29Z"/>
  </defs>
  <rect width="{width}" height="{height}" rx="24" fill="url(#sky)"/>
  <g fill="#fff" opacity=".82">
    <use href="#cloud" transform="translate(12 140) scale(.86)"/>
    <use href="#cloud" transform="translate(758 223) scale(1.3)"/>
    <use href="#cloud" transform="translate(491 132) scale(.56)"/>
  </g>
  <path d="M30 80Q87 31 151 58C210 84 217 23 191 32S215 106 313 47" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-dasharray="8 10"/>
  <g stroke="#3179bf" stroke-width="3" stroke-linejoin="round">
    <path d="M315 41L388 18 341 70 337 50Z" fill="#fffdf3"/>
    <path d="M337 50L388 18 347 55 341 70Z" fill="#b4dcff"/>
  </g>
  {"".join(blocks)}
  <g font-family="Arial, sans-serif" fill="#123d72">
    <g text-anchor="end" transform="translate({width-32} 0)">
      <text y="56" font-size="42" font-weight="700">{total} kontribusi</text>
      <text y="91" font-size="25">{active} hari aktif</text>
    </g>
    <text x="32" y="{height-58}" font-size="27" font-weight="700">{weeks} minggu terakhir</text>
    <text x="32" y="{height-24}" font-size="23" fill="#245b90">{period}</text>
  </g>
</svg>
'''


def main() -> None:
    today = get_local_now().date()
    weeks = int(CONFIG["topo_weeks"])
    start = today - timedelta(days=weeks * 7 - 1)
    counts = {}
    for year in range(start.year, today.year + 1):
        counts.update(fetch_year(CONFIG["username"], year))
    if any(start + timedelta(days=i) not in counts for i in range(weeks * 7)):
        raise SystemExit("Data GitHub belum lengkap. Kalender terakhir tetap tersimpan.")
    city = render_city(counts, today, weeks)
    (ROOT / "assets" / "city.svg").write_text(city, encoding="utf-8")


if __name__ == "__main__":
    main()
