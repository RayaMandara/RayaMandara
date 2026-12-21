#!/usr/bin/env python3
"""Generate 3D isometric contribution topography SVGs (dark + light)."""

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

PALETTES = {
    "dark": {
        "bg": "#0B0F17", "panel": "#111827", "border": "#1E293B",
        "ink": "#F8FAFC", "muted": "#94A3B8", "accent": "#22D3EE",
        "top": ["#1E293B", "#0E7490", "#0891B2", "#06B6D4", "#34D399"],
        "left": ["#0F172A", "#155E75", "#0E7490", "#0891B2", "#059669"],
        "right": ["#111827", "#164E63", "#155E75", "#0E7490", "#047857"],
        "stroke": "#0B0F17", "glow": "#34D399",
    },
    "light": {
        "bg": "#F8FAFC", "panel": "#FFFFFF", "border": "#CBD5E1",
        "ink": "#0C4A6E", "muted": "#475569", "accent": "#0284C7",
        "top": ["#E2E8F0", "#BAE6FD", "#7DD3FC", "#38BDF8", "#0284C7"],
        "left": ["#CBD5E1", "#7DD3FC", "#38BDF8", "#0EA5E9", "#0369A1"],
        "right": ["#94A3B8", "#38BDF8", "#0EA5E9", "#0284C7", "#0C4A6E"],
        "stroke": "#F8FAFC", "glow": "#0284C7",
    },
}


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
    req = urllib.request.Request(url, headers={"User-Agent": "RayaMandara-Topo/1.0"})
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
        if dm := re.search(r'data-count=["\'](\d+)["\']', block, re.I):
            count = int(dm.group(1))
        elif cid := re.search(r'id=["\']([^"\']+)["\']', block, re.I):
            if cid.group(1) in tips:
                count = parse_count(tips[cid.group(1)])
        if count is None:
            lvl = re.search(r'data-level=["\'](\d+)["\']', block, re.I)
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


def render_topo(counts: dict[date, int], live: bool, now: datetime, theme: str) -> str:
    pal = PALETTES[theme]
    today, year_start = now.date(), now.date() - timedelta(days=364)
    weeks = int(CONFIG.get("topo_weeks", 14))
    span_days = weeks * 7
    grid_start = today - timedelta(days=span_days - 1)
    grid_start -= timedelta(days=(grid_start.weekday() + 1) % 7)
    total = sum(counts.get(year_start + timedelta(days=i), 0) for i in range(365))
    cur_streak, best_streak = compute_streaks(counts, today)
    peak = max((counts.get(grid_start + timedelta(days=i), 0) for i in range(span_days + 7)), default=0)

    tw, th = 22, 11  # isometric tile half-width / half-height
    ox, oy = 310, 275
    prisms: list[str] = []

    for col in range(weeks):
        for row in range(7):
            day = grid_start + timedelta(days=col * 7 + row)
            cnt = counts.get(day, 0) if day <= today else 0
            lvl = 0 if cnt == 0 else (1 if cnt <= 2 else (2 if cnt <= 5 else (3 if cnt <= 9 else 4)))
            h = 6 if cnt == 0 else min(112, 14 + int((cnt / max(peak, 1)) * 98))
            cx = ox + (col - row) * tw
            cy = oy + (col + row) * th

            # Top, left, right polygon points
            top_pts = f"{cx},{cy - h - th} {cx + tw},{cy - h} {cx},{cy - h + th} {cx - tw},{cy - h}"
            left_pts = f"{cx - tw},{cy - h} {cx},{cy - h + th} {cx},{cy + th} {cx - tw},{cy}"
            right_pts = f"{cx},{cy - h + th} {cx + tw},{cy - h} {cx + tw},{cy} {cx},{cy + th}"
            tip = escape(f"{cnt} contribution{'s' if cnt != 1 else ''} on {day.isoformat()}")
            prisms.append(
                f'<g><title>{tip}</title>'
                f'<polygon points="{left_pts}" fill="{pal["left"][lvl]}" stroke="{pal["stroke"]}" stroke-width="0.6"/>'
                f'<polygon points="{right_pts}" fill="{pal["right"][lvl]}" stroke="{pal["stroke"]}" stroke-width="0.6"/>'
                f'<polygon points="{top_pts}" fill="{pal["top"][lvl]}" stroke="{pal["stroke"]}" stroke-width="0.6"/>'
                f'</g>'
            )

    tz_lbl = escape(CONFIG["timezone_label"])
    stamp = escape(now.strftime(f"%Y-%m-%d %H:%M {tz_lbl}"))
    status_txt = "LIVE GITHUB CALENDAR" if live else "OFFLINE FALLBACK (NO DATA)"
    total_lbl, cur_lbl, best_lbl = (f"{total:,}", f"{cur_streak}d", f"{best_streak}d") if live else ("N/A", "N/A", "N/A")
    title_lbl = escape(f"{CONFIG['username']} 3D Contribution Topography ({theme})")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="470" viewBox="0 0 1200 470" role="img">
  <title>{title_lbl}</title>
  <defs>
    <clipPath id="tClip"><rect width="1200" height="470" rx="16"/></clipPath>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace; }}
      .sans {{ font-family: system-ui, -apple-system, 'Segoe UI', Arial, sans-serif; }}
    </style>
  </defs>
  <g clip-path="url(#tClip)">
    <rect width="1200" height="470" fill="{pal['bg']}"/>
    <!-- Header HUD -->
    <text x="40" y="46" class="mono" font-size="12" font-weight="700" fill="{pal['accent']}" letter-spacing="1.6">02 / CONTRIBUTION TOPOGRAPHY ({weeks}W ISOMETRIC)</text>
    <text x="1160" y="46" text-anchor="end" class="mono" font-size="11" fill="{pal['muted']}">{escape(status_txt)}</text><line x1="40" y1="62" x2="1160" y2="62" stroke="{pal['border']}" stroke-width="1.2"/>
    <g transform="translate(30, -32)">{''.join(prisms)}</g>

    <!-- Right-side HUD stats panel -->
    <rect x="868" y="88" width="292" height="318" rx="14" fill="{pal['panel']}" stroke="{pal['border']}" stroke-width="1.5"/>
    <text x="894" y="122" class="mono" font-size="11" font-weight="700" fill="{pal['muted']}" letter-spacing="1.2">365-DAY TOTAL COMMITS</text>
    <text x="894" y="164" class="sans" font-size="44" font-weight="800" fill="{pal['ink']}">{escape(total_lbl)}</text>
    <line x1="894" y1="184" x2="1134" y2="184" stroke="{pal['border']}" stroke-width="1"/>
    <text x="894" y="216" class="mono" font-size="11" font-weight="700" fill="{pal['muted']}" letter-spacing="1.2">CURRENT STREAK</text><text x="894" y="252" class="sans" font-size="32" font-weight="800" fill="{pal['accent']}">{escape(cur_lbl)}</text>
    <text x="1032" y="216" class="mono" font-size="11" font-weight="700" fill="{pal['muted']}" letter-spacing="1.2">LONGEST</text><text x="1032" y="252" class="sans" font-size="32" font-weight="800" fill="{pal['ink']}">{escape(best_lbl)}</text>
    <line x1="894" y1="274" x2="1134" y2="274" stroke="{pal['border']}" stroke-width="1"/>
    <text x="894" y="304" class="mono" font-size="10" fill="{pal['muted']}">ELEVATION SCALE</text>
    <rect x="894" y="316" width="20" height="12" rx="2" fill="{pal['top'][0]}"/><rect x="920" y="316" width="20" height="12" rx="2" fill="{pal['top'][1]}"/><rect x="946" y="316" width="20" height="12" rx="2" fill="{pal['top'][2]}"/><rect x="972" y="316" width="20" height="12" rx="2" fill="{pal['top'][3]}"/><rect x="998" y="316" width="20" height="12" rx="2" fill="{pal['top'][4]}"/><text x="1028" y="326" class="mono" font-size="10" fill="{pal['muted']}">HIGH</text>
    <text x="894" y="364" class="mono" font-size="10" fill="{pal['muted']}">LAST UPDATED ({tz_lbl})</text><text x="894" y="384" class="mono" font-size="12" font-weight="700" fill="{pal['ink']}">{stamp}</text>

    <!-- Bottom caption -->
    <text x="40" y="446" class="mono" font-size="10" fill="{pal['muted']}">Each prism represents 1 day. Hover on raw SVG to inspect exact daily commit counts.</text>
  </g>
  <rect x="0.75" y="0.75" width="1198.5" height="468.5" rx="16" fill="none" stroke="{pal['border']}" stroke-width="1.5"/>
</svg>'''


def main() -> None:
    now = get_local_now()
    today = now.date()
    counts, live = fetch_contributions(CONFIG["username"], today - timedelta(days=364), today)
    out_dir = ROOT / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (out_dir / f"topo-{theme}.svg").write_text(render_topo(counts, live, now, theme), encoding="utf-8")
    state = f"live ({sum(counts.values())} commits)" if live else "offline fallback"
    print(f"Generated topo-dark.svg and topo-light.svg [{state}]")


if __name__ == "__main__":
    main()
