"""Generate dual-theme (dark & light) SVG assets for the Optimus-Prime04 GitHub profile README.

Fetches live metrics from the public GitHub profile/API and Hackatime API,
falling back gracefully to cached metadata if a remote endpoint is temporarily
unreachable.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

USERNAME = "Optimus-Prime04"
HACKATIME_USER = "Optimus-Prime"

SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO_FONT = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#131821",
        "surface_alt": "#161d27",
        "border": "#262f3d",
        "border_soft": "#1e2633",
        "grid_dot": "#263244",
        "ink": "#f0f6fc",
        "ink_secondary": "#b1bac4",
        "muted": "#7d8590",
        "copper": "#e87b45",
        "copper_soft": "#2b1d17",
        "copper_border": "#6e3820",
        "cyan": "#58c7f3",
        "cyan_soft": "#122634",
        "cyan_border": "#1f4f6b",
        "emerald": "#3fb950",
        "emerald_soft": "#12261c",
        "emerald_border": "#23532d",
        "heatmap": ["#161b22", "#123447", "#1a5673", "#2d8cb5", "#58c7f3"],
        "accent_bar": ["#e87b45", "#58c7f3"],
    },
    "light": {
        "bg": "#fffdf8",
        "surface": "#f7f4ec",
        "surface_alt": "#fcfaf4",
        "border": "#dcd6c8",
        "border_soft": "#e9e4d8",
        "grid_dot": "#d5cebe",
        "ink": "#13161b",
        "ink_secondary": "#3b434d",
        "muted": "#656d76",
        "copper": "#b4501f",
        "copper_soft": "#fdf1ea",
        "copper_border": "#e4baa3",
        "cyan": "#1f4e9c",
        "cyan_soft": "#eef3fb",
        "cyan_border": "#b8cae8",
        "emerald": "#1a7f37",
        "emerald_soft": "#edf7f0",
        "emerald_border": "#aad5b7",
        "heatmap": ["#ebe6da", "#c9daf2", "#7ca3df", "#3668ba", "#1f4e9c"],
        "accent_bar": ["#b4501f", "#1f4e9c"],
    },
}


def fetch_text(url: str, headers: dict[str, str] | None = None) -> str:
    req_headers = {"User-Agent": "Optimus-Prime04-Profile-Builder/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_json(url: str, headers: dict[str, str] | None = None) -> Any:
    return json.loads(fetch_text(url, headers=headers))


def collect_telemetry() -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    gh_headers: dict[str, str] = {"Accept": "application/vnd.github+json"}
    if token:
        gh_headers["Authorization"] = f"Bearer {token}"

    public_repos = 16
    original_repos = 13
    try:
        user_data = fetch_json(f"https://api.github.com/users/{USERNAME}", headers=gh_headers)
        public_repos = int(user_data.get("public_repos", public_repos))
        repos = fetch_json(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner",
            headers=gh_headers,
        )
        if isinstance(repos, list) and repos:
            original_repos = sum(1 for r in repos if not r.get("fork"))
            public_repos = len(repos)
    except (urllib.error.URLError, ValueError, OSError):
        pass

    contributions_total = 718
    calendar_days: list[tuple[str, int]] = []
    try:
        contrib_html = fetch_text(f"https://github.com/users/{USERNAME}/contributions")
        m_total = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", contrib_html)
        if m_total:
            contributions_total = int(m_total.group(1).replace(",", ""))
        matches = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="([0-4])"', contrib_html
        )
        if not matches:
            # Handle alternate attribute ordering if GitHub markup shifts
            matches = re.findall(
                r'data-level="([0-4])"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', contrib_html
            )
            matches = [(d, lvl) for lvl, d in matches]
        calendar_days = sorted(((d, int(lvl)) for d, lvl in matches), key=lambda x: x[0])
    except (urllib.error.URLError, ValueError, OSError):
        pass

    active_days = sum(1 for _, lvl in calendar_days if lvl > 0)

    hackatime_total = "91h 23m"
    hackatime_short = "91h+"
    hackatime_langs: list[dict[str, Any]] = [
        {"name": "JavaScript", "percent": 27.22, "text": "24h 52m", "color": "#f1e05a"},
        {"name": "CSS", "percent": 24.67, "text": "22h 32m", "color": "#7b5cd6"},
        {"name": "HTML", "percent": 17.15, "text": "15h 40m", "color": "#e34c26"},
        {"name": "Python", "percent": 12.76, "text": "11h 39m", "color": "#3572A5"},
        {"name": "TypeScript", "percent": 11.23, "text": "10h 15m", "color": "#3178c6"},
    ]
    try:
        ht_data = fetch_json(
            f"https://hackatime.hackclub.com/api/v1/users/{HACKATIME_USER}/stats"
        ).get("data", {})
        if ht_data.get("human_readable_total"):
            raw_total = ht_data["human_readable_total"]
            m_hm = re.match(r"(\d+h\s+\d+m)", raw_total)
            hackatime_total = m_hm.group(1) if m_hm else raw_total
            m_h = re.match(r"(\d+)h", hackatime_total)
            if m_h:
                hackatime_short = f"{m_h.group(1)}h+"
        raw_langs = ht_data.get("languages", [])
        if isinstance(raw_langs, list) and raw_langs:
            filtered = [
                lang
                for lang in raw_langs
                if lang.get("name") not in {"Other", "Text", "Ignore List"}
                and float(lang.get("percent", 0.0)) >= 0.8
            ]
            top_five = filtered[:5]
            for item in top_five:
                if item.get("name") == "CSS":
                    item["color"] = "#7b5cd6"
                elif not item.get("color"):
                    item["color"] = "#8b949e"
            if top_five:
                hackatime_langs = top_five
    except (urllib.error.URLError, ValueError, OSError):
        pass

    return {
        "updated_date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "public_repos": public_repos,
        "original_repos": original_repos,
        "contributions_total": contributions_total,
        "active_days": active_days,
        "calendar_days": calendar_days,
        "hackatime_total": hackatime_total,
        "hackatime_short": hackatime_short,
        "hackatime_langs": hackatime_langs,
    }


def render_hero(theme_name: str, t: dict[str, Any], data: dict[str, Any]) -> str:
    contribs = f"{data['contributions_total']:,}"
    ht_short = escape(data["hackatime_short"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 248" width="900" height="248" role="img" aria-label="Aadhithya engineering dossier header">
  <defs>
    <pattern id="dotgrid-{theme_name}" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="1" fill="{t['grid_dot']}" opacity="0.55"/>
    </pattern>
    <linearGradient id="accentGrad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent_bar'][0]}"/>
      <stop offset="100%" stop-color="{t['accent_bar'][1]}"/>
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {SANS_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    .pulse {{ animation: pulseDot 2.8s ease-in-out infinite; }}
  </style>

  <!-- Outer card -->
  <rect x="1" y="1" width="898" height="246" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="2" y="40" width="896" height="206" rx="12" fill="url(#dotgrid-{theme_name})"/>
  <rect x="2" y="2" width="896" height="3.5" rx="2" fill="url(#accentGrad-{theme_name})"/>

  <!-- Top telemetry strip -->
  <line x1="1" y1="40" x2="899" y2="40" stroke="{t['border']}" stroke-width="1"/>
  <circle class="pulse" cx="28" cy="22" r="4" fill="{t['emerald']}"/>
  <text class="mono" x="42" y="26" font-size="11" font-weight="600" letter-spacing="1.1" fill="{t['ink_secondary']}">OP-04 // ENGINEERING DOSSIER</text>
  <text class="mono" x="872" y="26" font-size="11" font-weight="500" letter-spacing="1.0" text-anchor="end" fill="{t['muted']}">TAMIL NADU, INDIA · 15 Y/O BUILDER</text>

  <!-- Primary identity -->
  <text class="mono" x="34" y="68" font-size="12" font-weight="600" letter-spacing="0.8" fill="{t['copper']}">@Optimus-Prime04  ·  SELF-TAUGHT DEVELOPER &amp; RESEARCHER</text>
  <text class="sans" x="34" y="110" font-size="40" font-weight="800" letter-spacing="-0.8" fill="{t['ink']}">Aadhithya</text>
  <text class="sans" x="34" y="138" font-size="14.5" font-weight="400" fill="{t['ink_secondary']}">Building across AI safety, computational materials, 3D STEM labs &amp; avionics.</text>

  <!-- Focus pills -->
  <g transform="translate(34, 156)">
    <rect x="0" y="0" width="142" height="26" rx="6" fill="{t['copper_soft']}" stroke="{t['copper_border']}" stroke-width="1"/>
    <text class="mono" x="71" y="17" font-size="10.5" font-weight="600" text-anchor="middle" fill="{t['copper']}">AI SAFETY &amp; AGENTS</text>

    <rect x="152" y="0" width="156" height="26" rx="6" fill="{t['cyan_soft']}" stroke="{t['cyan_border']}" stroke-width="1"/>
    <text class="mono" x="230" y="17" font-size="10.5" font-weight="600" text-anchor="middle" fill="{t['cyan']}">MATERIALS &amp; 3D LABS</text>

    <rect x="318" y="0" width="144" height="26" rx="6" fill="{t['emerald_soft']}" stroke="{t['emerald_border']}" stroke-width="1"/>
    <text class="mono" x="390" y="17" font-size="10.5" font-weight="600" text-anchor="middle" fill="{t['emerald']}">ESP32 &amp; AVIONICS</text>
  </g>

  <!-- Bottom readout -->
  <text class="mono" x="34" y="218" font-size="11.5" fill="{t['muted']}">20+ Shipped Builds  ·  51 Verified Certs  ·  {contribs} Contribs (12m)  ·  {ht_short} Hackatime</text>

  <!-- Right engineering blueprint inset -->
  <g transform="translate(618, 54)">
    <rect x="0" y="0" width="254" height="176" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.2"/>
    <!-- Corner registration ticks -->
    <path d="M10 14 h8 M14 10 v8 M236 14 h8 M240 10 v8 M10 162 h8 M14 158 v8 M236 162 h8 M240 158 v8" stroke="{t['muted']}" stroke-width="1" opacity="0.65"/>

    <!-- Orbital & lattice geometric composition -->
    <g transform="translate(127, 82)">
      <ellipse cx="0" cy="0" rx="74" ry="26" transform="rotate(-18)" fill="none" stroke="{t['cyan']}" stroke-width="1.1" stroke-dasharray="4 4" opacity="0.65"/>
      <ellipse cx="0" cy="0" rx="74" ry="26" transform="rotate(24)" fill="none" stroke="{t['copper']}" stroke-width="1.1" opacity="0.5"/>
      <!-- Isometric unit cell cube -->
      <polygon points="0,-36 32,-18 32,18 0,36 -32,18 -32,-18" fill="none" stroke="{t['ink_secondary']}" stroke-width="1.4" opacity="0.85"/>
      <line x1="0" y1="-36" x2="0" y2="0" stroke="{t['ink_secondary']}" stroke-width="1.1" opacity="0.55"/>
      <line x1="-32" y1="18" x2="0" y2="0" stroke="{t['ink_secondary']}" stroke-width="1.1" opacity="0.55"/>
      <line x1="32" y1="18" x2="0" y2="0" stroke="{t['ink_secondary']}" stroke-width="1.1" opacity="0.55"/>
      <line x1="-32" y1="-18" x2="0" y2="0" stroke="{t['cyan']}" stroke-width="1.2" opacity="0.85"/>
      <line x1="32" y1="-18" x2="0" y2="0" stroke="{t['cyan']}" stroke-width="1.2" opacity="0.85"/>
      <line x1="0" y1="36" x2="0" y2="0" stroke="{t['copper']}" stroke-width="1.2" opacity="0.85"/>
      <!-- Lattice nodes -->
      <circle cx="0" cy="0" r="5" fill="{t['copper']}"/>
      <circle cx="0" cy="-36" r="3.5" fill="{t['cyan']}"/>
      <circle cx="32" cy="-18" r="3.5" fill="{t['cyan']}"/>
      <circle cx="32" cy="18" r="3.5" fill="{t['ink']}"/>
      <circle cx="0" cy="36" r="3.5" fill="{t['copper']}"/>
      <circle cx="-32" cy="18" r="3.5" fill="{t['ink']}"/>
      <circle cx="-32" cy="-18" r="3.5" fill="{t['cyan']}"/>
    </g>

    <text class="mono" x="127" y="162" font-size="10" letter-spacing="0.9" text-anchor="middle" fill="{t['muted']}">FIG. 00 // SYSTEMS &amp; RESEARCH</text>
  </g>
</svg>
"""


def render_project_card(theme_name: str, t: dict[str, Any], spec: dict[str, str]) -> str:
    accent = t[spec["accent_key"]]
    accent_soft = t[f"{spec['accent_key']}_soft"]
    accent_border = t[f"{spec['accent_key']}_border"]
    watermark = spec["watermark"](t)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 202" width="440" height="202" role="img" aria-label="{escape(spec['title'])} project card">
  <style>
    .sans {{ font-family: {SANS_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
  </style>
  <rect x="1" y="1" width="438" height="200" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.4"/>
  <rect x="2" y="2" width="436" height="3" rx="2" fill="{accent}" opacity="0.9"/>

  <!-- Subtle domain watermark -->
  <g transform="translate(362, 54)" opacity="0.24">
    {watermark}
  </g>

  <!-- Header metadata -->
  <text class="mono" x="22" y="31" font-size="10.5" font-weight="600" letter-spacing="0.9" fill="{accent}">{escape(spec['fig'])}</text>
  <rect x="308" y="15" width="110" height="22" rx="5" fill="{accent_soft}" stroke="{accent_border}" stroke-width="1"/>
  <text class="mono" x="363" y="29.5" font-size="10" font-weight="600" text-anchor="middle" fill="{accent}">{escape(spec['badge'])}</text>

  <!-- Title & description -->
  <text class="sans" x="22" y="66" font-size="22" font-weight="750" letter-spacing="-0.3" fill="{t['ink']}">{escape(spec['title'])}</text>
  <text class="sans" x="22" y="92" font-size="13.2" fill="{t['ink_secondary']}">{escape(spec['line1'])}</text>
  <text class="sans" x="22" y="111" font-size="13.2" fill="{t['ink_secondary']}">{escape(spec['line2'])}</text>

  <!-- Key metrics / capabilities -->
  <text class="mono" x="22" y="140" font-size="11" fill="{t['muted']}">{escape(spec['metrics'])}</text>

  <!-- Footer hairline -->
  <line x1="22" y1="158" x2="418" y2="158" stroke="{t['border_soft']}" stroke-width="1"/>
  <text class="mono" x="22" y="182" font-size="10.8" fill="{t['ink_secondary']}">{escape(spec['stack'])}</text>
  <text class="mono" x="418" y="182" font-size="11" font-weight="700" text-anchor="end" fill="{accent}">{escape(spec['cta'])}</text>
</svg>
"""


def _wm_crystal(t: dict[str, Any]) -> str:
    c = t["cyan"]
    return (
        f'<polygon points="28,2 52,16 52,44 28,58 4,44 4,16" fill="none" stroke="{c}" stroke-width="1.6"/>'
        f'<line x1="28" y1="2" x2="28" y2="30" stroke="{c}" stroke-width="1.2"/>'
        f'<line x1="4" y1="44" x2="28" y2="30" stroke="{c}" stroke-width="1.2"/>'
        f'<line x1="52" y1="44" x2="28" y2="30" stroke="{c}" stroke-width="1.2"/>'
        f'<circle cx="28" cy="30" r="3.5" fill="{c}"/>'
    )


def _wm_socrates(t: dict[str, Any]) -> str:
    c = t["copper"]
    return (
        f'<circle cx="28" cy="30" r="22" fill="none" stroke="{c}" stroke-width="1.4" stroke-dasharray="3 3"/>'
        f'<line x1="12" y1="16" x2="44" y2="16" stroke="{c}" stroke-width="1.3"/>'
        f'<line x1="12" y1="16" x2="28" y2="46" stroke="{c}" stroke-width="1.3"/>'
        f'<line x1="44" y1="16" x2="28" y2="46" stroke="{c}" stroke-width="1.3"/>'
        f'<circle cx="12" cy="16" r="4" fill="{c}"/>'
        f'<circle cx="44" cy="16" r="4" fill="{c}"/>'
        f'<circle cx="28" cy="46" r="4" fill="{c}"/>'
    )


def _wm_shield(t: dict[str, Any]) -> str:
    c = t["copper"]
    return (
        f'<path d="M28 4 L48 12 V28 C48 42 38 51 28 56 C18 51 8 42 8 28 V12 Z" fill="none" stroke="{c}" stroke-width="1.6"/>'
        f'<path d="M28 14 L40 19 V28 C40 37 34 43 28 47 C22 43 16 37 16 28 V19 Z" fill="none" stroke="{c}" stroke-width="1.2"/>'
        f'<circle cx="28" cy="30" r="3.5" fill="{c}"/>'
    )


def _wm_rocket(t: dict[str, Any]) -> str:
    c = t["emerald"]
    return (
        f'<path d="M8 50 Q24 18 50 8" fill="none" stroke="{c}" stroke-width="1.6" stroke-dasharray="4 3"/>'
        f'<polygon points="52,6 40,10 46,16" fill="{c}"/>'
        f'<polyline points="6,46 18,40 26,44 38,32 48,36" fill="none" stroke="{c}" stroke-width="1.3"/>'
    )


PROJECT_CARDS = [
    {
        "slug": "card-matsynth",
        "fig": "FIG. 01 · MATERIALS ML",
        "badge": "v0.1.0 · MIT",
        "title": "MatSynth AI",
        "line1": "Pre-DFT materials discovery workbench with 16",
        "line2": "ensembles, conformal UQ & 3D crystal inspection.",
        "metrics": "Comp117 featurizer · chemsys GroupKFold · Q90 UQ",
        "stack": "Python · FastAPI · scikit-learn · CI",
        "cta": "View Repo →",
        "accent_key": "cyan",
        "watermark": _wm_crystal,
    },
    {
        "slug": "card-socrates",
        "fig": "FIG. 02 · AI & 3D LAB",
        "badge": "LIVE · VERCEL",
        "title": "SOCRATES 3D Lab",
        "line1": "AI Socratic voice examiner paired with a live",
        "line2": "concept graph and 3D physics & chemistry labs.",
        "metrics": "Voice tutor · @xyflow/react DAG · Three.js R3F",
        "stack": "Next.js · TypeScript · Three.js · Firebase",
        "cta": "View Repo →",
        "accent_key": "copper",
        "watermark": _wm_socrates,
    },
    {
        "slug": "card-trustguard",
        "fig": "FIG. 03 · AI SECURITY",
        "badge": "13-PAGE PAPER",
        "title": "TrustGuard",
        "line1": "Isolating untrusted agent action proposals with",
        "line2": "deterministic PDP/PEP & HMAC-SHA256 tokens.",
        "metrics": "0.00% UER (59 attacks) · 0.028 ms PDP · 5-layer PI",
        "stack": "ABAC · Capability Auth · Process Enclave",
        "cta": "Read Paper →",
        "accent_key": "copper",
        "watermark": _wm_shield,
    },
    {
        "slug": "card-astra",
        "fig": "FIG. 04 · AVIONICS",
        "badge": "ESP32 · PCB",
        "title": "ASTRA-1 Flight Computer",
        "line1": "Student-built autonomous rocket flight computer",
        "line2": "for inertial telemetry & microSD flight logging.",
        "metrics": "MPU6050 IMU · BMP280 · Launch detect · Fusion CAD",
        "stack": "C++ · ESP32 · I2C / SPI · Custom PCB",
        "cta": "View Repo →",
        "accent_key": "emerald",
        "watermark": _wm_rocket,
    },
]


def render_telemetry(theme_name: str, t: dict[str, Any], data: dict[str, Any]) -> str:
    contribs = f"{data['contributions_total']:,}"
    public_repos = str(data["public_repos"])
    original_repos = str(data["original_repos"])
    active_days = str(data["active_days"]) if data["active_days"] else "54"
    ht_total = escape(data["hackatime_total"])
    updated = escape(data["updated_date"])

    # Compute normalized stacked bar widths across Hackatime top 5 + Other
    langs = data["hackatime_langs"]
    total_top_pct = sum(float(item.get("percent", 0.0)) for item in langs)
    remainder_pct = max(0.0, round(100.0 - total_top_pct, 2))
    bar_items = list(langs)
    if remainder_pct >= 0.5:
        bar_items.append(
            {
                "name": "Other",
                "percent": remainder_pct,
                "text": "",
                "color": t["muted"],
            }
        )

    bar_width = 476.0
    bar_segments = []
    x_cursor = 0.0
    sum_pct = sum(float(i["percent"]) for i in bar_items) or 100.0
    for idx, item in enumerate(bar_items):
        w = (
            bar_width - x_cursor
            if idx == len(bar_items) - 1
            else round((float(item["percent"]) / sum_pct) * bar_width, 2)
        )
        bar_segments.append(
            f'<rect x="{382 + x_cursor:.2f}" y="89" width="{max(w, 1.5):.2f}" height="10" fill="{escape(item["color"])}"/>'
        )
        x_cursor += w

    legend_items = []
    for idx, item in enumerate(bar_items[:6]):
        col = idx % 3
        row = idx // 3
        lx = 382 + col * 162
        ly = 121 + row * 24
        pct_str = f"{float(item['percent']):.1f}%"
        label = escape(f"{item['name']} {pct_str}")
        legend_items.append(
            f'<circle cx="{lx + 4}" cy="{ly - 3.5}" r="4" fill="{escape(item["color"])}"/>'
            f'<text class="mono" x="{lx + 14}" y="{ly}" font-size="10.5" fill="{t["ink_secondary"]}">{label}</text>'
        )

    # Render 53-week GitHub contribution heatmap
    days: list[tuple[str, int]] = data["calendar_days"]
    heatmap_cells = []
    month_labels = []
    if days:
        # Group into week columns starting on Sunday
        first_date = dt.date.fromisoformat(days[0][0])
        first_weekday_sun0 = (first_date.weekday() + 1) % 7
        padded: list[tuple[str | None, int]] = [(None, -1)] * first_weekday_sun0 + [
            (d, lvl) for d, lvl in days
        ]
        weeks = [padded[i : i + 7] for i in range(0, len(padded), 7)]
        if len(weeks) > 53:
            weeks = weeks[-53:]
        start_x = 80
        start_y = 222
        pitch = 14.8
        last_month = None
        for w_idx, week in enumerate(weeks):
            wx = start_x + w_idx * pitch
            # Label month at first Sunday/valid day of column when month changes
            valid_dates = [d for d, _ in week if d]
            if valid_dates:
                d0 = dt.date.fromisoformat(valid_dates[0])
                ym = (d0.year, d0.month)
                if ym != last_month and w_idx < len(weeks) - 1:
                    if last_month is not None or d0.day <= 14:
                        month_labels.append(
                            f'<text class="mono" x="{wx:.1f}" y="214" font-size="9.5" fill="{t["muted"]}">{d0.strftime("%b")}</text>'
                        )
                    last_month = ym
            for r_idx, (d_str, lvl) in enumerate(week):
                if d_str is None or lvl < 0:
                    continue
                wy = start_y + r_idx * pitch
                fill_col = t["heatmap"][min(max(lvl, 0), 4)]
                heatmap_cells.append(
                    f'<rect x="{wx:.1f}" y="{wy:.1f}" width="10.5" height="10.5" rx="2.3" fill="{fill_col}"/>'
                )

    heatmap_legend = []
    for i, col in enumerate(t["heatmap"]):
        heatmap_legend.append(
            f'<rect x="{766 + i * 13}" y="191" width="9" height="9" rx="2" fill="{col}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 346" width="900" height="346" role="img" aria-label="GitHub and Hackatime engineering telemetry">
  <defs>
    <clipPath id="hackabar-{theme_name}">
      <rect x="382" y="89" width="476" height="10" rx="5"/>
    </clipPath>
  </defs>
  <style>
    .sans {{ font-family: {SANS_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
  </style>

  <!-- Outer card -->
  <rect x="1" y="1" width="898" height="344" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.5"/>
  <line x1="1" y1="39" x2="899" y2="39" stroke="{t['border']}" stroke-width="1"/>
  <text class="mono" x="24" y="24" font-size="11" font-weight="600" letter-spacing="1.0" fill="{t['ink_secondary']}">TELEMETRY &amp; CONTRIBUTION MATRIX</text>
  <text class="mono" x="876" y="24" font-size="10.5" text-anchor="end" fill="{t['muted']}">SYNCED {updated} · GITHUB + HACKATIME</text>

  <!-- Left subcard: GitHub KPIs -->
  <rect x="20" y="52" width="330" height="114" rx="10" fill="{t['surface']}" stroke="{t['border_soft']}" stroke-width="1.2"/>
  <text class="mono" x="36" y="73" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t['muted']}">GITHUB OVERVIEW</text>

  <text class="sans" x="36" y="106" font-size="23" font-weight="800" fill="{t['ink']}">{contribs}</text>
  <text class="mono" x="36" y="122" font-size="10" fill="{t['muted']}">Contribs (12 mo)</text>

  <text class="sans" x="196" y="106" font-size="23" font-weight="800" fill="{t['ink']}">{public_repos}</text>
  <text class="mono" x="196" y="122" font-size="10" fill="{t['muted']}">Public Repos</text>

  <text class="sans" x="36" y="150" font-size="15.5" font-weight="750" fill="{t['cyan']}">{original_repos}</text>
  <text class="mono" x="64" y="149" font-size="10.2" fill="{t['ink_secondary']}">Original Builds</text>

  <text class="sans" x="196" y="150" font-size="15.5" font-weight="750" fill="{t['copper']}">{active_days}</text>
  <text class="mono" x="224" y="149" font-size="10.2" fill="{t['ink_secondary']}">Active Days (12m)</text>

  <!-- Right subcard: Hackatime breakdown -->
  <rect x="364" y="52" width="516" height="114" rx="10" fill="{t['surface']}" stroke="{t['border_soft']}" stroke-width="1.2"/>
  <text class="mono" x="382" y="73" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t['muted']}">HACKATIME LANGUAGE MIX</text>
  <text class="mono" x="858" y="73" font-size="11" font-weight="700" text-anchor="end" fill="{t['copper']}">{ht_total} logged · @{HACKATIME_USER}</text>

  <g clip-path="url(#hackabar-{theme_name})">
    {''.join(bar_segments)}
  </g>
  {''.join(legend_items)}

  <!-- Bottom subcard: 52-week contribution matrix -->
  <rect x="20" y="178" width="860" height="152" rx="10" fill="{t['surface']}" stroke="{t['border_soft']}" stroke-width="1.2"/>
  <text class="mono" x="36" y="199" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t['muted']}">52-WEEK CONTRIBUTION HEATMAP</text>
  <text class="mono" x="758" y="199" font-size="9.5" text-anchor="end" fill="{t['muted']}">Less</text>
  {''.join(heatmap_legend)}
  <text class="mono" x="862" y="199" font-size="9.5" text-anchor="end" fill="{t['muted']}">More</text>

  <!-- Day-of-week markers -->
  <text class="mono" x="42" y="246" font-size="9.5" fill="{t['muted']}">Mon</text>
  <text class="mono" x="42" y="275" font-size="9.5" fill="{t['muted']}">Wed</text>
  <text class="mono" x="42" y="305" font-size="9.5" fill="{t['muted']}">Fri</text>

  {''.join(month_labels)}
  {''.join(heatmap_cells)}
</svg>
"""


def render_footer(theme_name: str, t: dict[str, Any]) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 82" width="900" height="82" role="img" aria-label="Aadhithya profile footer">
  <defs>
    <linearGradient id="footerGrad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent_bar'][0]}"/>
      <stop offset="100%" stop-color="{t['accent_bar'][1]}"/>
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: {MONO_FONT}; }}
    .sans {{ font-family: {SANS_FONT}; }}
  </style>
  <rect x="1" y="1" width="898" height="80" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.4"/>
  <rect x="2" y="77.5" width="896" height="3" rx="1.5" fill="url(#footerGrad-{theme_name})"/>

  <text class="mono" x="28" y="34" font-size="11.5" font-weight="700" letter-spacing="1.4" fill="{t['copper']}">BUILD · MEASURE · VERIFY · SHIP</text>
  <text class="sans" x="28" y="56" font-size="13" fill="{t['ink_secondary']}">Open to collaborating on AI safety, scientific ML, 3D labs &amp; embedded avionics.</text>
  <text class="mono" x="872" y="46" font-size="12.5" font-weight="700" text-anchor="end" fill="{t['cyan']}">aadhithya.xyz</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = collect_telemetry()
    for theme_name, theme in THEMES.items():
        (ASSETS_DIR / f"hero-{theme_name}.svg").write_text(
            render_hero(theme_name, theme, data), encoding="utf-8"
        )
        for card in PROJECT_CARDS:
            (ASSETS_DIR / f"{card['slug']}-{theme_name}.svg").write_text(
                render_project_card(theme_name, theme, card), encoding="utf-8"
            )
        (ASSETS_DIR / f"telemetry-{theme_name}.svg").write_text(
            render_telemetry(theme_name, theme, data), encoding="utf-8"
        )
        (ASSETS_DIR / f"footer-{theme_name}.svg").write_text(
            render_footer(theme_name, theme), encoding="utf-8"
        )
    print(f"Generated {len(list(ASSETS_DIR.glob('*.svg')))} SVGs in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
