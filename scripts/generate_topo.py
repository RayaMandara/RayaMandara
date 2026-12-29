#!/usr/bin/env python3
"""Render the public GitHub contribution calendar in light and dark."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import json
import re
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
THEME = CONFIG["theme"]

WEEKDAYS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MEI", "JUN", "JUL", "AGU", "SEP", "OKT", "NOV", "DES"]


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


def fetch_contributions(username: str, start: date, end: date) -> tuple[dict[date, int], bool]:
    url = f"https://github.com/users/{username}/contributions?from={start}&to={end}"
    req = urllib.request.Request(url, headers={"User-Agent": "RayaMandara-StampCard/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            page = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return {}, False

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
    if len(counts) < 300:
        return {}, False
    return counts, True


def level(n: int) -> int:
    return 0 if n == 0 else (1 if n <= 2 else (2 if n <= 5 else (3 if n <= 9 else 4)))


def render_card(counts: dict[date, int], live: bool, now: datetime, theme: str) -> str:
    pal = THEME[theme]
    weeks = int(CONFIG["topo_weeks"])
    today = now.date()
    grid_start = today - timedelta(days=today.weekday() + (weeks - 1) * 7)
    total = sum(counts.get(today - timedelta(days=i), 0) for i in range(365))
    summary = f"{total:,} kontribusi dalam 365 hari" if live else "Data GitHub belum tersedia"
    marks = []

    if live:
        for week in range(weeks):
            column_start = grid_start + timedelta(weeks=week)
            x = 94 + 44 * week
            if week == 0 or column_start.month != (column_start - timedelta(weeks=1)).month:
                month = MONTHS[column_start.month - 1].title()
                marks.append(f'<text x="{x}" y="106" fill="{pal["muted"]}">{month}</text>')
            for row in range(7):
                day = column_start + timedelta(days=row)
                if day > today:
                    break
                count = counts.get(day, 0)
                y = 119 + row * 24
                fill = pal["acc"] if count else pal["sticker"]
                opacity = (1, .38, .57, .78, 1)[level(count)]
                outline = pal["ink"] if day == today else "none"
                marks.append(
                    f'<rect x="{x}" y="{y}" width="37" height="18" fill="{fill}" '
                    f'fill-opacity="{opacity}" stroke="{outline}"><title>{day}: {count} kontribusi</title></rect>'
                )

        for row in (0, 2, 4, 6):
            marks.append(f'<text x="32" y="{134 + row * 24}" fill="{pal["muted"]}">{WEEKDAYS[row]}</text>')
    else:
        marks.append(f'<text x="32" y="181" fill="{pal["muted"]}">Grafik tampil setelah data berhasil dimuat.</text>')

    detail = f"{weeks} minggu · diperbarui {today:%d-%m-%Y}" if live else "Cek kalender kontribusi di profil GitHub."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="768" height="328" viewBox="0 0 768 328" role="img">
  <title>{escape(summary)}</title>
  <rect width="768" height="328" fill="{pal["bg"]}"/>
  <path d="M32 76H736M32 281H736" stroke="{pal["line"]}"/>
  <g font-family="Arial, sans-serif" fill="{pal["ink"]}">
    <text x="32" y="55" font-size="33" font-weight="700">{escape(summary)}</text>
    <g font-size="19">{"".join(marks)}</g>
    <text x="32" y="312" font-size="20" fill="{pal["muted"]}">{escape(detail)}</text>
  </g>
  <path d="M717 39H736V58H717Z" fill="{pal["acc"]}"/>
</svg>
'''



def main() -> None:
    now = get_local_now()
    today = now.date()
    counts, live = fetch_contributions(CONFIG["username"], today - timedelta(days=364), today)
    out_dir = ROOT / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (out_dir / f"topo-{theme}.svg").write_text(render_card(counts, live, now, theme), encoding="utf-8")
    state = f"live ({sum(counts.values())} kontribusi 365 hari)" if live else "offline fallback"
    print(f"Generated topo-light.svg and topo-dark.svg [{state}]")


if __name__ == "__main__":
    main()
