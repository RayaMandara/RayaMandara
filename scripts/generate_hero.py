#!/usr/bin/env python3
"""Generate dual-universe living hero SVGs (dark cyber command / light blueprint)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import json

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def get_local_now() -> datetime:
    tz_name = CONFIG["timezone"]
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=int(CONFIG.get("timezone_offset_hours", 8))))
    return datetime.now(tz)


def time_state(hour: int) -> tuple[str, str]:
    if 5 <= hour < 12:
        return "Morning Build", "Good morning from Indonesia"
    if 12 <= hour < 18:
        return "Afternoon Flow", "Good afternoon from Indonesia"
    return "Night Owl Mode", "Building late from Indonesia"


def build_dark_svg(now: datetime) -> str:
    mode_label, greeting = time_state(now.hour)
    name = escape(CONFIG["display_name"])
    user = escape(CONFIG["username"])
    tz_lbl = escape(CONFIG["timezone_label"])
    stamp = escape(now.strftime(f"%Y-%m-%d %H:%M {tz_lbl}"))
    mode_esc = escape(mode_label)
    greet_esc = escape(greeting)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="420" viewBox="0 0 1200 420" role="img">
  <title>{name} - Cyber Command Center</title>
  <defs>
    <linearGradient id="bgDark" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#0B0F17"/><stop offset="60%" stop-color="#0F172A"/><stop offset="100%" stop-color="#08121E"/></linearGradient>
    <linearGradient id="accentBar" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#06B6D4"/><stop offset="100%" stop-color="#10B981"/></linearGradient>
    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#06B6D4" stop-opacity="0"/><stop offset="50%" stop-color="#06B6D4" stop-opacity="0.16"/><stop offset="100%" stop-color="#06B6D4" stop-opacity="0"/></linearGradient>
    <clipPath id="cardClip"><rect width="1200" height="420" rx="18"/></clipPath>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace; }}
      .sans {{ font-family: system-ui, -apple-system, 'Segoe UI', Arial, sans-serif; }}
      .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
      .sweep {{ animation: sweep 5.5s linear infinite; }}
      .radar {{ transform-origin: 960px 210px; animation: spin 7s linear infinite; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
      @keyframes sweep {{ 0% {{ transform: translateY(-90px); }} 100% {{ transform: translateY(440px); }} }}
      @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse, .sweep, .radar {{ animation: none; }}
      }}
    </style>
  </defs>
  <g clip-path="url(#cardClip)">
    <rect width="1200" height="420" fill="url(#bgDark)"/>
    <!-- Subtle bento cells -->
    <rect x="28" y="28" width="760" height="260" rx="14" fill="#111827" fill-opacity="0.72" stroke="#1E293B" stroke-width="1.5"/>
    <rect x="812" y="28" width="360" height="260" rx="14" fill="#111827" fill-opacity="0.72" stroke="#1E293B" stroke-width="1.5"/>
    <rect x="28" y="310" width="368" height="82" rx="12" fill="#111827" fill-opacity="0.72" stroke="#1E293B" stroke-width="1.5"/><rect x="420" y="310" width="368" height="82" rx="12" fill="#111827" fill-opacity="0.72" stroke="#1E293B" stroke-width="1.5"/><rect x="812" y="310" width="360" height="82" rx="12" fill="#111827" fill-opacity="0.72" stroke="#1E293B" stroke-width="1.5"/>
    <rect x="28" y="28" width="760" height="4" rx="2" fill="url(#accentBar)"/>

    <!-- Animated scanline -->
    <rect class="sweep" x="0" y="0" width="1200" height="72" fill="url(#scanGrad)"/>

    <!-- Terminal header -->
    <circle cx="56" cy="60" r="5" fill="#F43F5E"/>
    <circle cx="74" cy="60" r="5" fill="#F59E0B"/>
    <circle cx="92" cy="60" r="5" fill="#10B981"/>
    <text x="114" y="64" class="mono" font-size="12" fill="#64748B">cmd://@{user}/universe-dark</text>

    <!-- Live time-aware status pill -->
    <rect x="572" y="45" width="194" height="28" rx="14" fill="#062834" stroke="#06B6D4" stroke-width="1.2"/>
    <circle class="pulse" cx="590" cy="59" r="4.5" fill="#10B981"/>
    <text x="604" y="63" class="mono" font-size="11" font-weight="700" fill="#67E8F9">{mode_esc.upper()}</text>

    <!-- Main identity -->
    <text x="56" y="152" class="sans" font-size="68" font-weight="800" fill="#F8FAFC" letter-spacing="-1">{name}</text>
    <text x="56" y="192" class="sans" font-size="20" fill="#94A3B8">{greet_esc}. Turning rough ideas into working web systems.</text>
    <text x="56" y="246" class="mono" font-size="12" fill="#10B981">// DARK SIGNAL: shipping prototypes while the grid sleeps</text>

    <!-- Right bento: Radar telemetry -->
    <text x="838" y="62" class="mono" font-size="11" font-weight="700" fill="#06B6D4" letter-spacing="1.4">TELEMETRY / RADAR</text>
    <circle cx="960" cy="184" r="78" fill="#0B1320" stroke="#1E293B" stroke-width="1.5"/>
    <circle cx="960" cy="184" r="52" fill="none" stroke="#1E293B" stroke-width="1" stroke-dasharray="4 4"/><circle cx="960" cy="184" r="26" fill="none" stroke="#1E293B" stroke-width="1"/>
    <line x1="882" y1="184" x2="1038" y2="184" stroke="#1E293B" stroke-width="1"/><line x1="960" y1="106" x2="960" y2="262" stroke="#1E293B" stroke-width="1"/>
    <g class="radar" style="transform-origin:960px 184px"><path d="M 960 184 L 960 106 A 78 78 0 0 1 1020 134 Z" fill="#06B6D4" fill-opacity="0.22"/><line x1="960" y1="184" x2="960" y2="106" stroke="#22D3EE" stroke-width="2"/></g>
    <circle class="pulse" cx="988" cy="152" r="4" fill="#10B981"/><circle cx="928" cy="210" r="3" fill="#06B6D4"/>
    <text x="1062" y="138" class="mono" font-size="10" fill="#64748B">NODE</text><text x="1062" y="156" class="mono" font-size="12" font-weight="700" fill="#E2E8F0">ID-WITA</text>
    <text x="1062" y="192" class="mono" font-size="10" fill="#64748B">THEME</text><text x="1062" y="210" class="mono" font-size="12" font-weight="700" fill="#22D3EE">CYBER</text>
    <text x="1062" y="246" class="mono" font-size="10" fill="#64748B">CANVAS</text><text x="1062" y="264" class="mono" font-size="12" font-weight="700" fill="#10B981">8x6 LIVE</text>
    <text x="52" y="340" class="mono" font-size="10" fill="#64748B" letter-spacing="1.2">LOCAL CLOCK ({tz_lbl})</text><text x="52" y="368" class="mono" font-size="17" font-weight="700" fill="#F8FAFC">{stamp}</text>
    <text x="444" y="340" class="mono" font-size="10" fill="#64748B" letter-spacing="1.2">CURRENT FOCUS</text><text x="444" y="368" class="sans" font-size="17" font-weight="700" fill="#22D3EE">Web Apps, UI &amp; Automation</text>
    <text x="836" y="340" class="mono" font-size="10" fill="#64748B" letter-spacing="1.2">TIP</text><text x="836" y="368" class="sans" font-size="15" fill="#94A3B8">Switch GitHub to Light Mode</text>
  </g>
  <rect x="0.75" y="0.75" width="1198.5" height="418.5" rx="18" fill="none" stroke="#1E293B" stroke-width="1.5"/>
</svg>'''


def build_light_svg(now: datetime) -> str:
    mode_label, greeting = time_state(now.hour)
    name = escape(CONFIG["display_name"])
    user = escape(CONFIG["username"])
    tz_lbl = escape(CONFIG["timezone_label"])
    stamp = escape(now.strftime(f"%Y-%m-%d %H:%M {tz_lbl}"))
    mode_esc = escape(mode_label)
    greet_esc = escape(greeting)

    grid_lines = []
    for x in range(40, 1200, 40):
        op = "0.28" if x % 160 == 0 else "0.14"
        grid_lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="420" stroke="#0284C7" stroke-opacity="{op}" stroke-width="1"/>')
    for y in range(40, 420, 40):
        op = "0.28" if y % 160 == 0 else "0.14"
        grid_lines.append(f'<line x1="0" y1="{y}" x2="1200" y2="{y}" stroke="#0284C7" stroke-opacity="{op}" stroke-width="1"/>')
    grid_svg = "\n    ".join(grid_lines)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="420" viewBox="0 0 1200 420" role="img">
  <title>{name} - Architectural Blueprint</title>
  <defs>
    <clipPath id="bpClip"><rect width="1200" height="420" rx="14"/></clipPath>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace; }}
      .sans {{ font-family: system-ui, -apple-system, 'Segoe UI', Arial, sans-serif; }}
      .blink {{ animation: blink 2.4s ease-in-out infinite; }}
      @keyframes blink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
      @media (prefers-reduced-motion: reduce) {{ .blink {{ animation: none; }} }}
    </style>
  </defs>
  <g clip-path="url(#bpClip)">
    <rect width="1200" height="420" fill="#F8FAFC"/>
    {grid_svg}

    <!-- Drafting outer border -->
    <rect x="24" y="24" width="1152" height="372" fill="none" stroke="#0369A1" stroke-width="2"/>
    <rect x="30" y="30" width="1140" height="360" fill="none" stroke="#0369A1" stroke-width="0.8"/>

    <!-- Top dimension tick bar -->
    <line x1="56" y1="62" x2="1144" y2="62" stroke="#0369A1" stroke-width="1" stroke-dasharray="6 4"/>
    <line x1="56" y1="54" x2="56" y2="70" stroke="#0369A1" stroke-width="1.5"/><line x1="800" y1="54" x2="800" y2="70" stroke="#0369A1" stroke-width="1.5"/><line x1="1144" y1="54" x2="1144" y2="70" stroke="#0369A1" stroke-width="1.5"/>
    <rect x="366" y="51" width="126" height="22" fill="#F8FAFC"/><text x="429" y="66" text-anchor="middle" class="mono" font-size="11" font-weight="700" fill="#0369A1">WIDTH: 1200 PX</text>
    <rect x="920" y="51" width="108" height="22" fill="#F8FAFC"/><text x="974" y="66" text-anchor="middle" class="mono" font-size="11" font-weight="700" fill="#0369A1">SHEET A-01</text>

    <!-- Primary elevation block -->
    <rect x="56" y="92" width="720" height="210" fill="#FFFFFF" fill-opacity="0.82" stroke="#0C4A6E" stroke-width="1.5"/>
    <rect x="56" y="92" width="12" height="210" fill="#0284C7"/>
    <text x="88" y="126" class="mono" font-size="11" font-weight="700" fill="#0369A1" letter-spacing="1.4">ELEVATION // @{user.upper()}</text>

    <rect x="556" y="108" width="198" height="28" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.2"/>
    <circle class="blink" cx="574" cy="122" r="4.5" fill="#0284C7"/>
    <text x="588" y="126" class="mono" font-size="11" font-weight="700" fill="#0C4A6E">{mode_esc.upper()}</text>

    <text x="88" y="200" class="sans" font-size="64" font-weight="800" fill="#0C4A6E" letter-spacing="-1">{name}</text>
    <text x="88" y="236" class="sans" font-size="19" fill="#334155">{greet_esc}. Designing clear, working web products.</text>
    <text x="88" y="276" class="mono" font-size="12" fill="#0284C7">// BLUEPRINT SPEC: measure twice, ship cleanly once</text>

    <!-- Right technical callout diagram -->
    <rect x="816" y="92" width="328" height="210" fill="#FFFFFF" fill-opacity="0.86" stroke="#0C4A6E" stroke-width="1.5"/>
    <text x="836" y="118" class="mono" font-size="11" font-weight="700" fill="#0369A1" letter-spacing="1.2">SCHEMATIC / ISOMETRIC VIEW</text>
    <!-- Mini isometric wireframe cube -->
    <g transform="translate(980, 198)" fill="none" stroke="#0369A1" stroke-width="1.8">
      <polygon points="0,-54 52,-26 52,28 0,56 -52,28 -52,-26" fill="#E0F2FE" fill-opacity="0.55"/>
      <polyline points="-52,-26 0,2 52,-26"/>
      <line x1="0" y1="2" x2="0" y2="56"/>
      <polygon points="0,-30 26,-16 0,-2 -26,-16" stroke="#0284C7" stroke-dasharray="3 3"/>
    </g>
    <text x="836" y="284" class="mono" font-size="10" fill="#475569">PROJ: ISO 30°  •  GRID: 8x6 LIVE</text>

    <!-- Architectural Title Block (bottom) -->
    <rect x="56" y="320" width="1088" height="54" fill="#FFFFFF" stroke="#0C4A6E" stroke-width="1.5"/>
    <line x1="360" y1="320" x2="360" y2="374" stroke="#0C4A6E" stroke-width="1.2"/><line x1="690" y1="320" x2="690" y2="374" stroke="#0C4A6E" stroke-width="1.2"/><line x1="940" y1="320" x2="940" y2="374" stroke="#0C4A6E" stroke-width="1.2"/>
    <text x="72" y="340" class="mono" font-size="9" fill="#64748B">TIMESTAMP ({tz_lbl})</text><text x="72" y="361" class="mono" font-size="14" font-weight="700" fill="#0C4A6E">{stamp}</text>
    <text x="376" y="340" class="mono" font-size="9" fill="#64748B">DISCIPLINE</text><text x="376" y="361" class="sans" font-size="14" font-weight="700" fill="#0C4A6E">Web Engineering &amp; UI Systems</text>
    <text x="706" y="340" class="mono" font-size="9" fill="#64748B">MODE</text><text x="706" y="361" class="mono" font-size="14" font-weight="700" fill="#0284C7">BLUEPRINT LIGHT</text>
    <text x="956" y="340" class="mono" font-size="9" fill="#64748B">TIP</text><text x="956" y="361" class="sans" font-size="12" fill="#334155">Try GitHub Dark Mode</text>
  </g>
</svg>'''


def main() -> None:
    now = get_local_now()
    out_dir = ROOT / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "hero-dark.svg").write_text(build_dark_svg(now), encoding="utf-8")
    (out_dir / "hero-light.svg").write_text(build_light_svg(now), encoding="utf-8")
    print(f"Generated hero-dark.svg and hero-light.svg ({now.strftime('%Y-%m-%d %H:%M %Z')})")


if __name__ == "__main__":
    main()
