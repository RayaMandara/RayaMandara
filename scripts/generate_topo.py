#!/usr/bin/env python3
"""Generate the contribution stamp-card SVGs (light + dark) from live GitHub data."""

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

MONO = "'Courier New', ui-monospace, monospace"
DISPLAY = "'Arial Black', 'Arial Bold', Arial, sans-serif"

WEEKDAYS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MEI", "JUN", "JUL", "AGU", "SEP", "OKT", "NOV", "DES"]

# grid geometry
START_X, PITCH_X = 110, 58
ROW0_Y, PITCH_Y = 186, 44
LEGEND_X = 960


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


def compute_streaks(counts: dict[date, int], today: date) -> tuple[int, int]:
    active = {d for d, c in counts.items() if c > 0}
    cursor = today if today in active else (today - timedelta(days=1) if today - timedelta(days=1) in active else None)
    cur = 0
    while cursor and cursor in active:
        cur += 1
        cursor -= timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(counts):
        run = run + 1 if (counts[d] > 0 and prev == d - timedelta(days=1)) else (1 if counts[d] > 0 else 0)
        best = max(best, run)
        prev = d
    return cur, best


def level(n: int) -> int:
    return 0 if n == 0 else (1 if n <= 2 else (2 if n <= 5 else (3 if n <= 9 else 4)))


def rotation(ds: str) -> int:
    """Deterministic per-day rotation so stamps look hand-pressed, stable across runs."""
    return (sum(ord(ch) for ch in ds) % 29) - 14


def asterisk(cx: float, cy: float, rot: int, stroke: str, width: float, opacity: float, scale: float = 1.0) -> str:
    r = 9 * scale
    dx = 7.8 * scale
    dy = 4.5 * scale
    lines = (
        f'<line x1="0" y1="{-r}" x2="0" y2="{r}"/>'
        f'<line x1="{-dx}" y1="{-dy}" x2="{dx}" y2="{dy}"/>'
        f'<line x1="{-dx}" y1="{dy}" x2="{dx}" y2="{-dy}"/>'
    )
    return (
        f'<g transform="translate({cx} {cy}) rotate({rot})" stroke="{stroke}" stroke-width="{width}" '
        f'stroke-opacity="{opacity}" stroke-linecap="round" fill="none">{lines}</g>'
    )


def render_card(counts: dict[date, int], live: bool, now: datetime, theme: str) -> str:
    pal = THEME[theme]
    weeks = int(CONFIG.get("topo_weeks", 14))
    today = now.date()
    grid_start = today - timedelta(days=today.weekday()) - timedelta(days=(weeks - 1) * 7)
    total = sum(counts.get(today - timedelta(days=i), 0) for i in range(365))
    cur_streak, best_streak = compute_streaks(counts, today)

    streak_dates: set[str] = set()
    cursor = today if counts.get(today, 0) > 0 else (
        today - timedelta(days=1) if counts.get(today - timedelta(days=1), 0) > 0 else None)
    while cursor and counts.get(cursor, 0) > 0:
        streak_dates.add(cursor.isoformat())
        cursor -= timedelta(days=1)

    parts: list[str] = []

    # month labels above columns
    for w in range(weeks):
        mon = grid_start + timedelta(days=w * 7)
        prev = grid_start + timedelta(days=(w - 1) * 7)
        if w == 0 or mon.month != prev.month:
            cx = START_X + w * PITCH_X
            parts.append(
                f'<text x="{cx}" y="150" text-anchor="middle" font-family="{MONO}" font-size="11" '
                f'font-weight="700" letter-spacing="0.8" fill="{pal["muted"]}">{MONTHS[mon.month - 1]}</text>')

    # weekday labels + stamps
    for r in range(7):
        cy = ROW0_Y + r * PITCH_Y
        parts.append(
            f'<text x="92" y="{cy + 4}" text-anchor="end" font-family="{MONO}" font-size="11" '
            f'font-weight="700" fill="{pal["muted"]}">{WEEKDAYS[r]}</text>')
        for w in range(weeks):
            day = grid_start + timedelta(days=w * 7 + r)
            cx = START_X + w * PITCH_X
            if day > today:
                continue  # future days stay empty
            cnt = counts.get(day, 0)
            ds = day.isoformat()
            if cnt == 0:
                parts.append(
                    f'<circle cx="{cx}" cy="{cy}" r="11" fill="none" stroke="{pal["muted"]}" '
                    f'stroke-width="1.6" stroke-dasharray="4 4" stroke-opacity="0.75"/>')
                continue
            if day == today or ds in streak_dates:
                stroke, width, op = pal["sky"], 4.6, 1.0
            else:
                lv = level(cnt)
                stroke = pal["ink"]
                width = (2.6, 3.2, 3.9, 4.6)[lv - 1]
                op = (0.58, 0.74, 0.88, 1.0)[lv - 1]
            tip = f"{cnt} kontribusi {ds}"
            parts.append(f'<g><title>{escape(tip)}</title>' + asterisk(cx, cy, rotation(ds), stroke, width, op) + "</g>")
            if day == today:
                parts.append(
                    f'<circle cx="{cx}" cy="{cy}" r="19" fill="none" stroke="{pal["sky"]}" '
                    f'stroke-width="2" stroke-dasharray="5 4"/>')

    # legend (right panel)
    parts.append(
        f'<text x="{LEGEND_X}" y="150" font-family="{MONO}" font-size="10" font-weight="700" '
        f'letter-spacing="2.6" fill="{pal["acc"]}">LEGENDA</text>')
    items: list[tuple[str, str]] = [
        ("zero", "0"), ("lv1", "1-2 kontribusi"), ("lv2", "3-5"), ("lv3", "6-9"),
        ("lv4", "10+"), ("sky", "streak aktif"), ("ring", "hari ini"),
    ]
    for i, (kind, label) in enumerate(items):
        y = 178 + i * 27
        if kind == "zero":
            glyph = (f'<circle cx="{LEGEND_X + 8}" cy="{y - 4}" r="9" fill="none" stroke="{pal["muted"]}" '
                     f'stroke-width="1.6" stroke-dasharray="4 4" stroke-opacity="0.75"/>')
        elif kind == "ring":
            glyph = (f'<circle cx="{LEGEND_X + 8}" cy="{y - 4}" r="13" fill="none" stroke="{pal["sky"]}" '
                     f'stroke-width="1.8" stroke-dasharray="5 4"/>')
        elif kind == "sky":
            glyph = asterisk(LEGEND_X + 8, y - 4, -6, pal["sky"], 4.2, 1.0, 0.85)
        else:
            lv = int(kind[-1])
            glyph = asterisk(LEGEND_X + 8, y - 4, -6, pal["ink"],
                             (2.4, 3.0, 3.6, 4.2)[lv - 1], (0.58, 0.74, 0.88, 1.0)[lv - 1], 0.85)
        parts.append(glyph)
        parts.append(
            f'<text x="{LEGEND_X + 28}" y="{y}" font-family="{MONO}" font-size="11" font-weight="700" '
            f'fill="{pal["muted"]}">{escape(label)}</text>')

    # stats
    total_lbl, cur_lbl, best_lbl = (f"{total:,}", f"{cur_streak} hari", f"{best_streak} hari") if live else ("N/A", "N/A", "N/A")
    stats = [
        (850, "TERBAIK", best_lbl, pal["ink"]),
        (1000, "STREAK SEKARANG", cur_lbl, pal["sky"]),
        (1152, "TOTAL 365 HARI", total_lbl, pal["ink"]),
    ]
    for x, label, value, color in stats:
        parts.append(
            f'<text x="{x}" y="58" text-anchor="end" font-family="{MONO}" font-size="9" font-weight="700" '
            f'letter-spacing="1.6" fill="{pal["muted"]}">{label}</text>')
        parts.append(
            f'<text x="{x}" y="90" text-anchor="end" font-family="{DISPLAY}" font-size="25" fill="{color}">{escape(value)}</text>')

    status = "DATA LANGSUNG DARI GITHUB" if live else "OFFLINE (ANGKA TIDAK TERSEDIA)"
    stamp_time = now.strftime(f"%d {MONTHS[now.month - 1]} %Y %H:%M {CONFIG['timezone_label']}")
    title = f"{CONFIG['username']} kartu stempel kontribusi ({weeks} minggu, {theme})"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="560" viewBox="0 0 1200 560" role="img">
  <title>{escape(title)}</title>
  <defs>
    <clipPath id="tClip"><rect width="1200" height="560" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#tClip)">
    <rect width="1200" height="560" fill="{pal["bg"]}"/>

    <!-- header -->
    <text x="48" y="56" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="2.6" fill="{pal["acc"]}">KARTU STEMPEL</text>
    <text x="46" y="92" font-family="{DISPLAY}" font-size="26" letter-spacing="-0.5" fill="{pal["ink"]}">KONTRIBUSI {weeks} MINGGU</text>
    <line x1="48" y1="116" x2="1152" y2="116" stroke="{pal["line"]}" stroke-width="2.5"/>

    {"".join(parts)}

    <!-- footer -->
    <line x1="48" y1="512" x2="1152" y2="512" stroke="{pal["muted"]}" stroke-width="1.5" stroke-dasharray="6 5" stroke-opacity="0.7"/>
    <text x="48" y="540" font-family="{MONO}" font-size="11" fill="{pal["muted"]}">angka asli dari github &#183; di-update tiap kali profile di-generate</text>
    <text x="1152" y="540" text-anchor="end" font-family="{MONO}" font-size="11" font-weight="700" fill="{pal["ink"]}">{escape(status)} &#183; {escape(stamp_time)}</text>
  </g>
  <rect x="0.75" y="0.75" width="1198.5" height="558.5" rx="18" fill="none" stroke="{pal["line"]}" stroke-width="1.5"/>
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
