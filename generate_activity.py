#!/usr/bin/env python3
"""Generate dual-theme (light + dark) editorial GitHub activity SVGs.

Source: https://github.com/users/<login>/contributions
This is GitHub's public HTML fragment, not a documented API. The parser is
intentionally defensive and fails rather than publishing fabricated numbers.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import os
import re
import sys
import urllib.error
import urllib.request

USERNAME = os.getenv("GITHUB_USERNAME", "RayaMandara")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Makassar")
OUTPUT_DIR = Path("assets")

THEMES: dict[str, dict[str, str | list[str]]] = {
    "light": {
        "bg": "#F4F1EA",
        "ink": "#111110",
        "muted": "#57534E",
        "rule": "#CBC4B8",
        "accent": "#D9480F",
        "accent_text": "#B83B0A",
        "grid": ["#E6E1D6", "#F7C5A8", "#F1925C", "#E05A20", "#9E2E06"],
    },
    "dark": {
        "bg": "#0E0E0D",
        "ink": "#F4F1EA",
        "muted": "#A8A29E",
        "rule": "#2B2825",
        "accent": "#FF5A1F",
        "accent_text": "#FF6B35",
        "grid": ["#1C1A18", "#4D2312", "#8A3615", "#D9480F", "#FF6B35"],
    },
}


def attrs_from_tag(tag: str) -> dict[str, str]:
    """Extract HTML attributes from a single opening tag."""
    return {
        key.lower(): (v1 or v2 or v3)
        for key, v1, v2, v3 in re.findall(
            r'([:\w-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))',
            tag,
        )
    }


def parse_count(text: str) -> int | None:
    if re.search(r"\bno\s+contributions?\b", text, re.I):
        return 0
    match = re.search(r"([\d,]+)\s+contributions?", text, re.I)
    if match:
        return int(match.group(1).replace(",", ""))
    return None


def parse_tooltips(html: str) -> dict[str, str]:
    """Map <tool-tip for="element-id"> text to its target cell ID."""
    tooltips: dict[str, str] = {}
    for match in re.finditer(r"<tool-tip\b([^>]*)>([\s\S]*?)</tool-tip>", html, re.I):
        attrs = attrs_from_tag(match.group(1))
        target_id = attrs.get("for", "")
        if target_id:
            clean_text = re.sub(r"<[^>]+>", " ", match.group(2))
            tooltips[target_id] = re.sub(r"\s+", " ", clean_text).strip()
    return tooltips


def parse_calendar(html: str) -> dict[date, int]:
    """Parse both current GitHub table + <tool-tip> markup and older SVG rect markup."""
    result: dict[date, int] = {}
    tooltips_by_id = parse_tooltips(html)

    for match in re.finditer(r"<td\b[^>]*data-date=[\"'][^\"']+[\"'][\s\S]*?</td>", html, re.I):
        block = match.group(0)
        opening = re.search(r"<td\b[^>]*>", block, re.I)
        if not opening:
            continue
        attrs = attrs_from_tag(opening.group(0))
        raw_date = attrs.get("data-date", "")
        if not raw_date:
            continue
        try:
            day = date.fromisoformat(raw_date[:10])
        except ValueError:
            continue

        count = None
        for key in ("data-count", "aria-label", "title"):
            if attrs.get(key):
                if key == "data-count" and attrs[key].isdigit():
                    count = int(attrs[key])
                else:
                    count = parse_count(attrs[key])
                if count is not None:
                    break

        if count is None:
            cell_id = attrs.get("id", "")
            if cell_id and cell_id in tooltips_by_id:
                count = parse_count(tooltips_by_id[cell_id])

        if count is None:
            visible_text = re.sub(r"<[^>]+>", " ", block)
            visible_text = re.sub(r"\s+", " ", visible_text)
            count = parse_count(visible_text)

        if count is None:
            level = attrs.get("data-level", "0")
            if level == "0":
                count = 0
            else:
                raise RuntimeError(
                    f"Could not read exact tooltip count for {day}; "
                    "GitHub may have changed its contribution markup."
                )
        result[day] = count

    if not result:
        for tag_match in re.finditer(r"<rect\b[^>]*>", html, re.I):
            attrs = attrs_from_tag(tag_match.group(0))
            raw_date = attrs.get("data-date", "")
            raw_count = attrs.get("data-count", "")
            if not raw_date or not raw_count.isdigit():
                continue
            try:
                result[date.fromisoformat(raw_date[:10])] = int(raw_count)
            except ValueError:
                continue

    if len(result) < 300:
        raise RuntimeError(
            f"Expected roughly one year of daily contribution data, parsed {len(result)} days. "
            "GitHub may have changed its markup or returned an incomplete page."
        )
    return result


def fetch_calendar(username: str, start: date, end: date) -> dict[date, int]:
    url = (
        f"https://github.com/users/{username}/contributions"
        f"?from={start.isoformat()}&to={end.isoformat()}"
    )
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "RayaMandara-ProfileActivity/2.0",
            "Accept": "text/html",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = response.status
            html = response.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not fetch GitHub contribution calendar: {exc}") from exc

    if status != 200 or ("ContributionCalendar" not in html and "data-date" not in html):
        raise RuntimeError("GitHub did not return the expected contribution calendar markup.")
    return parse_calendar(html)


def streaks(counts: dict[date, int], today: date) -> tuple[int, int]:
    active = {day for day, count in counts.items() if count > 0}

    if today in active:
        cursor = today
    elif today - timedelta(days=1) in active:
        cursor = today - timedelta(days=1)
    else:
        cursor = None

    current = 0
    if cursor:
        while cursor in active:
            current += 1
            cursor -= timedelta(days=1)

    longest = 0
    run = 0
    previous = None
    for day in sorted(counts):
        if counts[day] > 0 and previous == day - timedelta(days=1):
            run += 1
        elif counts[day] > 0:
            run = 1
        else:
            run = 0
        longest = max(longest, run)
        previous = day
    return current, longest


def esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def render_svg(
    counts: dict[date, int],
    today: date,
    timezone: str,
    theme_name: str,
) -> str:
    theme = THEMES[theme_name]
    bg = str(theme["bg"])
    ink = str(theme["ink"])
    muted = str(theme["muted"])
    rule = str(theme["rule"])
    accent = str(theme["accent"])
    accent_text = str(theme["accent_text"])
    grid = theme["grid"]
    assert isinstance(grid, list)

    start = today - timedelta(days=364)
    days = [start + timedelta(days=i) for i in range(365)]
    grid_start = start - timedelta(days=(start.weekday() + 1) % 7)
    grid_end = today + timedelta(days=(5 - today.weekday()) % 7)
    columns = ((grid_end - grid_start).days + 1) // 7

    total = sum(counts.get(day, 0) for day in days)
    current, longest = streaks(counts, today)
    active_days = sum(1 for day in days if counts.get(day, 0) > 0)

    width, height = 1200, 410
    cell, gap = 16, 4
    graph_width = columns * (cell + gap) - gap
    left = max(62, (width - graph_width) // 2 + 12)
    top = 216

    mono = "ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"
    serif = "Georgia, 'Times New Roman', serif"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        f"<title>{esc(USERNAME)} GitHub ledger: {total} contributions, {current} day current streak, {longest} day longest streak</title>",
        f"<desc>Rolling 365-day contribution calendar read from GitHub public profile data. Timezone: {esc(timezone)}.</desc>",
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" fill="{bg}" stroke="{rule}"/>',
        f'<rect x="0" y="0" width="6" height="{height}" fill="{accent}"/>',
        f'<text x="52" y="42" fill="{accent_text}" font-family="{mono}" font-size="11" font-weight="700" letter-spacing="1.8">03 / CONTRIBUTION LEDGER</text>',
        f'<text x="{width - 52}" y="42" text-anchor="end" fill="{muted}" font-family="{mono}" font-size="11" letter-spacing="1.4">ROLLING 365 DAYS / {esc(timezone.upper())}</text>',
        f'<line x1="52" y1="60" x2="{width - 52}" y2="60" stroke="{ink}" stroke-width="1.5"/>',
    ]

    metrics = [
        (52, "TOTAL CONTRIBUTIONS", f"{total:,}", "last 365 days"),
        (332, "CURRENT STREAK", f"{current}d", "consecutive active days"),
        (612, "LONGEST STREAK", f"{longest}d", "best run in this window"),
        (892, "ACTIVE DAYS", str(active_days), "days with 1+ contribution"),
    ]
    for idx, (x, label, value, note) in enumerate(metrics):
        if idx > 0:
            parts.append(
                f'<line x1="{x - 24}" y1="84" x2="{x - 24}" y2="156" stroke="{rule}" stroke-width="1"/>'
            )
        value_color = accent_text if idx == 1 else ink
        parts.extend([
            f'<text x="{x}" y="98" fill="{muted}" font-family="{mono}" font-size="10" font-weight="700" letter-spacing="1.4">{label}</text>',
            f'<text x="{x}" y="138" fill="{value_color}" font-family="{serif}" font-size="40" font-weight="700">{value}</text>',
            f'<text x="{x}" y="156" fill="{muted}" font-family="{mono}" font-size="10">{note}</text>',
        ])

    parts.append(
        f'<line x1="52" y1="178" x2="{width - 52}" y2="178" stroke="{rule}" stroke-width="1"/>'
    )

    last_month_x = -999
    for day in days:
        if day.day == 1:
            x = left + ((day - grid_start).days // 7) * (cell + gap)
            if x - last_month_x >= 34:
                parts.append(
                    f'<text x="{x}" y="{top - 12}" fill="{muted}" font-family="{mono}" font-size="10" letter-spacing="0.8">{day.strftime("%b").upper()}</text>'
                )
                last_month_x = x

    for weekday, label in [(0, "MON"), (2, "WED"), (4, "FRI")]:
        y = top + ((weekday + 1) % 7) * (cell + gap) + 12
        parts.append(
            f'<text x="{left - 12}" y="{y}" text-anchor="end" fill="{muted}" font-family="{mono}" font-size="9" letter-spacing="0.6">{label}</text>'
        )

    for day in days:
        count = counts.get(day, 0)
        col = (day - grid_start).days // 7
        row = (day.weekday() + 1) % 7
        x = left + col * (cell + gap)
        y = top + row * (cell + gap)
        if count == 0:
            fill = grid[0]
        elif count <= 2:
            fill = grid[1]
        elif count <= 5:
            fill = grid[2]
        elif count <= 9:
            fill = grid[3]
        else:
            fill = grid[4]
        tooltip = f"{count} contribution{'s' if count != 1 else ''} on {day.strftime('%b %d, %Y')}"
        parts.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1" fill="{fill}">'
            f"<title>{esc(tooltip)}</title></rect>"
        )

    legend_y = top + 7 * (cell + gap) + 28
    legend_right = left + graph_width
    legend_x = legend_right - 134
    parts.append(
        f'<text x="{left}" y="{legend_y}" fill="{muted}" font-family="{mono}" font-size="10" letter-spacing="0.8">UPDATED {today.isoformat()} / SOURCE: GITHUB PUBLIC CALENDAR</text>'
    )
    parts.append(
        f'<text x="{legend_x - 10}" y="{legend_y}" text-anchor="end" fill="{muted}" font-family="{mono}" font-size="9">LESS</text>'
    )
    for i, color in enumerate(grid):
        parts.append(
            f'<rect x="{legend_x + i * 18}" y="{legend_y - 10}" width="13" height="13" rx="1" fill="{color}"/>'
        )
    parts.append(
        f'<text x="{legend_x + 96}" y="{legend_y}" fill="{muted}" font-family="{mono}" font-size="9">MORE</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", USERNAME):
        raise RuntimeError("GITHUB_USERNAME is not a valid GitHub login.")
    tz = ZoneInfo(TIMEZONE)
    today = datetime.now(tz).date()
    start = today - timedelta(days=364)
    counts = fetch_calendar(USERNAME, start, today)

    for offset in range(365):
        day = start + timedelta(days=offset)
        counts.setdefault(day, 0)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme_name in ("light", "dark"):
        output_path = OUTPUT_DIR / f"activity-{theme_name}.svg"
        svg = render_svg(counts, today, TIMEZONE, theme_name)
        output_path.write_text(svg, encoding="utf-8")
        print(f"Updated {output_path}")

    print(
        f"Total source contributions: {sum(counts.values())}; "
        f"window {start} to {today} ({TIMEZONE})."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"::error::{error}", file=sys.stderr)
        raise
