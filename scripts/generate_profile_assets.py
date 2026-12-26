"""Generate minimal dual-theme Hackatime SVG strips for Optimus-Prime04."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
HACKATIME_USER = "Optimus-Prime"

SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO_FONT = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "border": "#30363d",
        "ink": "#e6edf3",
        "muted": "#8b949e",
        "other": "#484f58",
    },
    "light": {
        "bg": "#ffffff",
        "border": "#d0d7de",
        "ink": "#1f2328",
        "muted": "#656d76",
        "other": "#afb8c1",
    },
}


def fetch_hackatime() -> tuple[str, list[dict[str, Any]]]:
    total_str = "91h 23m"
    langs: list[dict[str, Any]] = [
        {"name": "JavaScript", "percent": 27.22, "color": "#f1e05a"},
        {"name": "CSS", "percent": 24.67, "color": "#7b5cd6"},
        {"name": "HTML", "percent": 17.15, "color": "#e34c26"},
        {"name": "Python", "percent": 12.76, "color": "#3572A5"},
        {"name": "TypeScript", "percent": 11.23, "color": "#3178c6"},
    ]
    url = f"https://hackatime.hackclub.com/api/v1/users/{HACKATIME_USER}/stats"
    req = urllib.request.Request(url, headers={"User-Agent": "Optimus-Prime04-Profile/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace")).get("data", {})
        raw_total = data.get("human_readable_total", "")
        if raw_total:
            m = re.match(r"(\d+h\s+\d+m)", raw_total)
            total_str = m.group(1) if m else raw_total
        raw_langs = data.get("languages", [])
        if isinstance(raw_langs, list) and raw_langs:
            filtered = [
                item
                for item in raw_langs
                if item.get("name") not in {"Other", "Text", "Ignore List"}
                and float(item.get("percent", 0.0)) >= 0.8
            ][:5]
            for item in filtered:
                if item.get("name") == "CSS":
                    item["color"] = "#7b5cd6"
                elif not item.get("color"):
                    item["color"] = "#8b949e"
            if filtered:
                langs = filtered
    except (urllib.error.URLError, ValueError, OSError):
        pass
    return total_str, langs


def render_hackatime_svg(
    theme_name: str, t: dict[str, str], total_str: str, langs: list[dict[str, Any]]
) -> str:
    top_sum = sum(float(x.get("percent", 0.0)) for x in langs)
    other_pct = max(0.0, round(100.0 - top_sum, 2))
    items = list(langs)
    if other_pct >= 0.5:
        items.append({"name": "Other", "percent": other_pct, "color": t["other"]})

    bar_x = 20.0
    bar_w = 820.0
    norm = sum(float(x["percent"]) for x in items) or 100.0
    cursor = 0.0
    rects = []
    for idx, item in enumerate(items):
        w = (bar_w - cursor) if idx == len(items) - 1 else round((float(item["percent"]) / norm) * bar_w, 2)
        rects.append(
            f'<rect x="{bar_x + cursor:.2f}" y="42" width="{max(w, 1.5):.2f}" height="8" fill="{escape(str(item["color"]))}"/>'
        )
        cursor += w

    legend = []
    col_step = 138
    for idx, item in enumerate(items[:6]):
        lx = 20 + idx * col_step
        label = escape(f"{item['name']} {float(item['percent']):.1f}%")
        legend.append(
            f'<circle cx="{lx + 4}" cy="70" r="3.5" fill="{escape(str(item["color"]))}"/>'
            f'<text class="mono" x="{lx + 12}" y="73.5" font-size="11" fill="{t["muted"]}">{label}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 94" width="860" height="94" role="img" aria-label="Hackatime coding activity">
  <defs>
    <clipPath id="bar-{theme_name}">
      <rect x="20" y="42" width="820" height="8" rx="4"/>
    </clipPath>
  </defs>
  <style>
    .sans {{ font-family: {SANS_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
  </style>
  <rect x="0.5" y="0.5" width="859" height="93" rx="8" fill="{t['bg']}" stroke="{t['border']}"/>
  <text class="sans" x="20" y="27" font-size="13" font-weight="600" fill="{t['ink']}">Hackatime <tspan class="mono" font-size="11.5" font-weight="400" fill="{t['muted']}">· {escape(total_str)} logged</tspan></text>
  <text class="mono" x="840" y="27" font-size="11" text-anchor="end" fill="{t['muted']}">hackati.me/{HACKATIME_USER}</text>
  <g clip-path="url(#bar-{theme_name})">
    {''.join(rects)}
  </g>
  {''.join(legend)}
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    total_str, langs = fetch_hackatime()
    for name, theme in THEMES.items():
        (ASSETS_DIR / f"hackatime-{name}.svg").write_text(
            render_hackatime_svg(name, theme, total_str, langs), encoding="utf-8"
        )
    print("Generated hackatime-dark.svg and hackatime-light.svg")


if __name__ == "__main__":
    main()
