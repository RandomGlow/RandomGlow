#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate dual-theme (dark & light) GitHub Profile SVG cards locally.

Fetches live GitHub API data in GitHub Actions, renders bespoke dark & light
SVGs into output/, and commits them directly to the repository so README.md
loads them via native relative paths with zero third-party dependency.

Usage:
    GITHUB_TOKEN=xxx python3 scripts/generate_stats.py
"""

import json
import os
import pathlib
import time
import urllib.request
from datetime import datetime, timezone

USER = "RandomGlow"
DISPLAY = "RandomGlow"
PROFILE_REPOS = {USER.lower(), "lambdajoker"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "output"

REPO_DESC_FALLBACKS = {
    "offerlab": "AI 求职兵工厂 · 简历拷打、考点补课与复测闭环",
    "lambdabot": "Python + Vue 打造的日常效率与自动化机器人",
    "websupervisor-microservice-v2": "基于 Go 构建的微服务后端架构与服务治理实践",
}

LANG_COLORS = {
    "Go": "#00ADD8",
    "Python": "#3572A5",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "HTML": "#e34c26",
    "CSS": "#7c5cff",
    "Shell": "#89e051",
    "Dockerfile": "#384d54",
    "Vue": "#41b883",
    "C++": "#f34b7d",
    "C": "#555555",
    "Rust": "#dea584",
    "Batchfile": "#c1f12e",
}
FALLBACK_COLOR = "#8b949e"

THEMES = {
    "dark": {
        "bg_start": "#0d1117",
        "bg_end": "#111827",
        "glow_opacity": "0.14",
        "border": "#262d3d",
        "divider": "#21262d",
        "tile_bg": "#141b27",
        "tile_border": "#252f42",
        "pill_bg": "#161d2f",
        "pill_border": "#2d364a",
        "pill_text": "#a78bfa",
        "tag_bg": "#1a2234",
        "tag_border": "#2a354d",
        "track": "#1c2433",
        "title": "#f0f6fc",
        "text": "#e6edf3",
        "secondary": "#9aa5b5",
        "muted": "#7d8590",
        "link": "#7dd3fc",
        "accent_a": "#7c5cff",
        "accent_b": "#38bdf8",
    },
    "light": {
        "bg_start": "#ffffff",
        "bg_end": "#f8f9fe",
        "glow_opacity": "0.09",
        "border": "#d8dee9",
        "divider": "#e5e7eb",
        "tile_bg": "#f7f9fd",
        "tile_border": "#e2e8f0",
        "pill_bg": "#f3f0ff",
        "pill_border": "#d8ccff",
        "pill_text": "#5b21b6",
        "tag_bg": "#ffffff",
        "tag_border": "#dbe2ee",
        "track": "#e2e8f0",
        "title": "#1f2328",
        "text": "#1e293b",
        "secondary": "#475569",
        "muted": "#64748b",
        "link": "#4f46e5",
        "accent_a": "#6d4aff",
        "accent_b": "#0ea5e9",
    },
}

FONT_SANS = "'Segoe UI','PingFang SC','Microsoft YaHei',-apple-system,Helvetica,Arial,sans-serif"
FONT_MONO = "'JetBrains Mono','Cascadia Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def api(path):
    token = os.environ.get("GITHUB_TOKEN", "")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "randomglow-profile-stats",
        "Connection": "close",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    last_err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request("https://api.github.com" + path, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            if attempt < 2:
                time.sleep(1.5)
    raise last_err


def char_width(ch):
    return 2 if ord(ch) > 0x2E80 else 1


def clip(text, limit):
    out, w = "", 0
    for ch in text:
        cw = char_width(ch)
        if w + cw > limit:
            return out.rstrip() + "…"
        out += ch
        w += cw
    return out


def wrap_two_lines(text, limit):
    text = " ".join((text or "").split())
    if not text:
        return "", ""
    line1, w, idx = "", 0, 0
    for i, ch in enumerate(text):
        cw = char_width(ch)
        if w + cw > limit:
            break
        line1 += ch
        w += cw
        idx = i + 1
    else:
        return line1, ""

    if (
        0 < idx < len(text)
        and text[idx - 1].isascii()
        and text[idx - 1].isalnum()
        and text[idx].isascii()
        and text[idx].isalnum()
    ):
        last_space = line1.rfind(" ")
        if last_space >= len(line1) // 2:
            idx = last_space + 1
            line1 = line1[:last_space]

    rest = text[idx:].lstrip()
    return line1.rstrip(), clip(rest, limit)


def esc(s):
    return (
        (s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def svg_wrap(w, h, theme_key, label, defs_extra, body):
    t = THEMES[theme_key]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">\n'
        f"  <defs>\n"
        f'    <clipPath id="cardClip"><rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="14"/></clipPath>\n'
        f'    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">\n'
        f'      <stop offset="0%" stop-color="{t["bg_start"]}"/>\n'
        f'      <stop offset="100%" stop-color="{t["bg_end"]}"/>\n'
        f"    </linearGradient>\n"
        f'    <radialGradient id="topGlow" cx="50%" cy="0%" r="75%">\n'
        f'      <stop offset="0%" stop-color="{t["accent_a"]}" stop-opacity="{t["glow_opacity"]}"/>\n'
        f'      <stop offset="100%" stop-color="{t["accent_a"]}" stop-opacity="0"/>\n'
        f"    </radialGradient>\n"
        f'    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">\n'
        f'      <stop offset="0%" stop-color="{t["accent_a"]}"/>\n'
        f'      <stop offset="100%" stop-color="{t["accent_b"]}"/>\n'
        f"    </linearGradient>\n"
        f"{defs_extra}"
        f"    <style>\n"
        f"      .sans {{ font-family: {FONT_SANS}; }}\n"
        f"      .mono {{ font-family: {FONT_MONO}; }}\n"
        f"    </style>\n"
        f"  </defs>\n"
        f'  <g clip-path="url(#cardClip)">\n'
        f'    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#bg)"/>\n'
        f'    <rect x="0" y="0" width="{w}" height="{min(h, 130)}" fill="url(#topGlow)"/>\n'
        f"  </g>\n"
        f'  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="14" '
        f'fill="none" stroke="{t["border"]}" stroke-width="1.2"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )


def mini_icon(kind, x, y, color):
    if kind == "repo":
        return (
            f'  <path d="M{x} {y+2} H{x+4} L{x+5.5} {y+3.5} H{x+11} V{y+10} H{x} Z" '
            f'fill="none" stroke="{color}" stroke-width="1.35" stroke-linejoin="round"/>'
        )
    if kind == "spark":
        cx, cy = x + 5.5, y + 6
        return (
            f'  <path d="M{cx} {cy-5} L{cx+1.5} {cy-1.5} L{cx+5} {cy} L{cx+1.5} {cy+1.5} '
            f'L{cx} {cy+5} L{cx-1.5} {cy+1.5} L{cx-5} {cy} L{cx-1.5} {cy-1.5} Z" fill="{color}"/>'
        )
    if kind == "layers":
        cx, cy = x + 5.5, y + 6
        return (
            f'  <path d="M{cx} {cy-4.5} L{cx+5.5} {cy-1.5} L{cx} {cy+1.5} L{cx-5.5} {cy-1.5} Z '
            f'M{cx-5.5} {cy+2} L{cx} {cy+5} L{cx+5.5} {cy+2}" '
            f'fill="none" stroke="{color}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if kind == "users":
        return (
            f'  <circle cx="{x+5.5}" cy="{y+3.8}" r="2.5" fill="none" stroke="{color}" stroke-width="1.35"/>'
            f'  <path d="M{x+1} {y+10.5} C{x+1} {y+8} {x+3} {y+7} {x+5.5} {y+7} C{x+8} {y+7} {x+10} {y+8} {x+10} {y+10.5}" '
            f'fill="none" stroke="{color}" stroke-width="1.35" stroke-linecap="round"/>'
        )
    if kind == "star":
        cx, cy = x + 5.5, y + 6
        return (
            f'  <path d="M{cx} {cy-5} L{cx+1.6} {cy-1.6} L{cx+5.2} {cy-1.1} L{cx+2.6} {cy+1.4} '
            f'L{cx+3.2} {cy+5} L{cx} {cy+3.2} L{cx-3.2} {cy+5} L{cx-2.6} {cy+1.4} '
            f'L{cx-5.2} {cy-1.1} L{cx-1.6} {cy-1.6} Z" fill="none" stroke="{color}" stroke-width="1.25" stroke-linejoin="round"/>'
        )
    return (
        f'  <rect x="{x+0.5}" y="{y+2}" width="10" height="8.5" rx="2" fill="none" stroke="{color}" stroke-width="1.3"/>'
        f'  <line x1="{x+0.5}" y1="{y+5}" x2="{x+10.5}" y2="{y+5}" stroke="{color}" stroke-width="1.2"/>'
    )


# ---------------------------------------------------------------- stats (440x246)
def build_stats(user, repos, stars, lang_bytes, theme_key):
    t = THEMES[theme_key]
    w, h = 440, 246
    created = datetime.strptime(user["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    tiles = [
        ("Public Repos", str(user["public_repos"]), "#7c5cff", "repo"),
        ("Original", str(len(repos)), "#38bdf8", "spark"),
        ("Languages", str(len(lang_bytes)), "#34d399", "layers"),
        ("Followers", str(user["followers"]), "#f472b6", "users"),
        ("Total Stars", str(stars), "#fbbf24", "star"),
        ("Active Since", created.strftime("%Y"), "#60a5fa", "cal"),
    ]

    parts = [
        f'  <rect x="22" y="19" width="4" height="16" rx="2" fill="url(#accent)"/>',
        f'  <text class="sans" x="34" y="32" font-size="14" font-weight="700" fill="{t["title"]}">{esc(DISPLAY)} Telemetry</text>',
        f'  <rect x="330" y="17" width="88" height="20" rx="10" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>',
        f'  <text class="mono" x="374" y="30.5" font-size="10" font-weight="600" fill="{t["pill_text"]}" text-anchor="middle">{today}</text>',
        f'  <line x1="22" y1="48" x2="418" y2="48" stroke="{t["divider"]}" stroke-width="1"/>',
    ]

    tw, th, gx, gy = 124, 70, 12, 12
    for i, (label, val, color, icon) in enumerate(tiles):
        col, row = i % 3, i // 3
        x = 22 + col * (tw + gx)
        y = 60 + row * (th + gy)
        parts.append(
            f'  <rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="10" '
            f'fill="{t["tile_bg"]}" stroke="{t["tile_border"]}" stroke-width="1"/>'
        )
        parts.append(f'  <rect x="{x + 12}" y="{y + 11}" width="22" height="3" rx="1.5" fill="{color}"/>')
        parts.append(mini_icon(icon, x + tw - 24, y + 9, color))
        parts.append(
            f'  <text class="mono" x="{x + 12}" y="{y + 43}" font-size="21" font-weight="700" fill="{t["text"]}">{esc(val)}</text>'
        )
        parts.append(
            f'  <text class="sans" x="{x + 12}" y="{y + 60}" font-size="11" fill="{t["muted"]}">{esc(label)}</text>'
        )

    parts.append(
        f'  <text class="mono" x="22" y="232" font-size="10" fill="{t["muted"]}">Synced via GitHub Actions · Native SVG</text>'
    )
    return svg_wrap(w, h, theme_key, f"{DISPLAY} GitHub Stats", "", "\n".join(parts))


# ---------------------------------------------------------------- langs (440x246)
def build_langs(repos, lang_bytes, theme_key):
    t = THEMES[theme_key]
    w, h = 440, 246
    total = sum(lang_bytes.values()) or 1
    items = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]

    defs_extra = '    <clipPath id="barClip"><rect x="22" y="60" width="396" height="12" rx="6"/></clipPath>\n'

    parts = [
        f'  <rect x="22" y="19" width="4" height="16" rx="2" fill="url(#accent)"/>',
        f'  <text class="sans" x="34" y="32" font-size="14" font-weight="700" fill="{t["title"]}">Top Languages</text>',
        f'  <rect x="330" y="17" width="88" height="20" rx="10" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>',
        f'  <text class="mono" x="374" y="30.5" font-size="10" font-weight="600" fill="{t["pill_text"]}" text-anchor="middle">{len(lang_bytes)} langs</text>',
        f'  <line x1="22" y1="48" x2="418" y2="48" stroke="{t["divider"]}" stroke-width="1"/>',
        f'  <rect x="22" y="60" width="396" height="12" rx="6" fill="{t["track"]}"/>',
    ]

    seg_x = 22.0
    bar_parts = ['  <g clip-path="url(#barClip)">']
    shown_total = sum(v for _, v in items) or 1
    for i, (name, nb) in enumerate(items):
        seg_w = (nb / shown_total) * 396.0
        if i == len(items) - 1:
            seg_w = max(0.0, 418.0 - seg_x)
        color = LANG_COLORS.get(name, FALLBACK_COLOR)
        bar_parts.append(
            f'    <rect x="{seg_x:.1f}" y="60" width="{max(2.0, seg_w - 1.4):.1f}" height="12" fill="{color}"/>'
        )
        seg_x += seg_w
    bar_parts.append("  </g>")
    parts.extend(bar_parts)

    cw, gx = 190, 16
    for i, (name, nb) in enumerate(items):
        col, row = i % 2, i // 2
        x = 22 + col * (cw + gx)
        y = 104 + row * 40
        pct = nb / total * 100
        color = LANG_COLORS.get(name, FALLBACK_COLOR)
        parts.append(f'  <circle cx="{x + 5}" cy="{y - 4}" r="4.5" fill="{color}"/>')
        parts.append(
            f'  <text class="sans" x="{x + 16}" y="{y}" font-size="12.5" font-weight="600" fill="{t["text"]}">{esc(clip(name, 14))}</text>'
        )
        parts.append(
            f'  <text class="mono" x="{x + cw}" y="{y}" font-size="11.5" font-weight="600" fill="{t["secondary"]}" text-anchor="end">{pct:.1f}%</text>'
        )
        parts.append(f'  <rect x="{x}" y="{y + 9}" width="{cw}" height="4.5" rx="2.25" fill="{t["track"]}"/>')
        parts.append(
            f'  <rect x="{x}" y="{y + 9}" width="{max(4, int(cw * pct / 100))}" height="4.5" rx="2.25" fill="{color}"/>'
        )

    parts.append(
        f'  <text class="mono" x="22" y="232" font-size="10" fill="{t["muted"]}">Across {len(repos)} original repositories</text>'
    )
    return svg_wrap(w, h, theme_key, "Top Languages", defs_extra, "\n".join(parts))


# ---------------------------------------------------------------- repos (896x292)
def build_repos(picked, repo_top_lang, theme_key):
    t = THEMES[theme_key]
    w, h = 896, 292
    cw, ch, gx, gy = 418, 98, 16, 16

    parts = [
        f'  <rect x="22" y="19" width="4" height="16" rx="2" fill="url(#accent)"/>',
        f'  <text class="sans" x="34" y="32" font-size="14" font-weight="700" fill="{t["title"]}">Recently Active Repositories</text>',
        f'  <rect x="744" y="17" width="130" height="20" rx="10" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>',
        f'  <text class="mono" x="809" y="30.5" font-size="10" font-weight="600" fill="{t["pill_text"]}" text-anchor="middle">Auto-synced · Top 4</text>',
        f'  <line x1="22" y1="48" x2="874" y2="48" stroke="{t["divider"]}" stroke-width="1"/>',
    ]

    for i, r in enumerate(picked):
        col, row = i % 2, i // 2
        x = 22 + col * (cw + gx)
        y = 62 + row * (ch + gy)

        name = r["name"]
        lang = r.get("language") or repo_top_lang.get(name) or "—"
        color = LANG_COLORS.get(lang, FALLBACK_COLOR)
        raw_desc = (r.get("description") or "").strip() or REPO_DESC_FALLBACKS.get(
            name.lower(), "持续迭代中的开源项目"
        )
        line1, line2 = wrap_two_lines(raw_desc, 52)
        pushed = (r.get("pushed_at") or r.get("updated_at") or "")[:7]

        parts.append(
            f'  <rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" '
            f'fill="{t["tile_bg"]}" stroke="{t["tile_border"]}" stroke-width="1"/>'
        )
        parts.append(
            f'  <rect x="{x + 1}" y="{y + 13}" width="3.5" height="{ch - 26}" rx="1.75" fill="{color}"/>'
        )
        # Repo folder icon
        parts.append(mini_icon("repo", x + 16, y + 14, color))
        parts.append(
            f'  <text class="sans" x="{x + 33}" y="{y + 24}" font-size="14" font-weight="700" fill="{t["link"]}">{esc(clip(name, 28))}</text>'
        )
        if pushed:
            parts.append(
                f'  <rect x="{x + cw - 72}" y="{y + 11}" width="58" height="18" rx="9" fill="{t["tag_bg"]}" stroke="{t["tag_border"]}" stroke-width="1"/>'
            )
            parts.append(
                f'  <text class="mono" x="{x + cw - 43}" y="{y + 23.5}" font-size="9.8" fill="{t["muted"]}" text-anchor="middle">{esc(pushed)}</text>'
            )
        parts.append(
            f'  <text class="sans" x="{x + 16}" y="{y + 46}" font-size="11.5" fill="{t["secondary"]}">{esc(line1)}</text>'
        )
        if line2:
            parts.append(
                f'  <text class="sans" x="{x + 16}" y="{y + 62}" font-size="11.5" fill="{t["secondary"]}">{esc(line2)}</text>'
            )

        # Language pill
        lang_w = max(56, len(lang) * 7 + 28)
        parts.append(
            f'  <rect x="{x + 16}" y="{y + 72}" width="{lang_w}" height="18" rx="9" fill="{t["tag_bg"]}" stroke="{t["tag_border"]}" stroke-width="1"/>'
        )
        parts.append(f'  <circle cx="{x + 26}" cy="{y + 81}" r="3.8" fill="{color}"/>')
        parts.append(
            f'  <text class="sans" x="{x + 34}" y="{y + 84.5}" font-size="10.5" font-weight="600" fill="{t["text"]}">{esc(lang)}</text>'
        )
        parts.append(
            f'  <text class="mono" x="{x + 16 + lang_w + 18}" y="{y + 84.5}" font-size="11" fill="{t["muted"]}">★ {r["stargazers_count"]}</text>'
        )
        parts.append(
            f'  <text class="mono" x="{x + 16 + lang_w + 68}" y="{y + 84.5}" font-size="11" fill="{t["muted"]}">⑂ {r["forks_count"]}</text>'
        )

    return svg_wrap(w, h, theme_key, "Recently Active Repositories", "", "\n".join(parts))


# ---------------------------------------------------------------- milestones (896x142)
def build_milestones(user, repos, lang_bytes, theme_key):
    t = THEMES[theme_key]
    w, h = 896, 142
    created = datetime.strptime(user["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    days = (datetime.now(timezone.utc) - created).days
    years = max(1, days // 365)

    items = [
        (f"{years}年+", f"GitHub 年龄 · {days} 天", "#7c5cff", "spark"),
        (f"{len(repos)} 个", "原创仓库 · 持续构建", "#38bdf8", "code"),
        (f"{len(lang_bytes)} 种", "活跃语言 · 全栈实践", "#34d399", "layers"),
        (created.strftime("%Y"), "入坑年份 · 旅程起点", "#fbbf24", "flag"),
    ]

    parts = [
        f'  <rect x="22" y="18" width="4" height="15" rx="2" fill="url(#accent)"/>',
        f'  <text class="sans" x="34" y="30" font-size="13.5" font-weight="700" fill="{t["title"]}">Milestones &amp; Journey</text>',
        f'  <rect x="786" y="15" width="88" height="20" rx="10" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>',
        f'  <text class="mono" x="830" y="28.5" font-size="10" font-weight="600" fill="{t["pill_text"]}" text-anchor="middle">Since {created.strftime("%Y")}</text>',
        f'  <line x1="22" y1="45" x2="874" y2="45" stroke="{t["divider"]}" stroke-width="1"/>',
    ]

    cw, ch, gx = 202, 68, 14
    for i, (big, sub, color, icon) in enumerate(items):
        x = 23 + i * (cw + gx)
        y = 57
        cx, cy = x + 30, y + 34
        parts.append(
            f'  <rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" '
            f'fill="{t["tile_bg"]}" stroke="{t["tile_border"]}" stroke-width="1"/>'
        )
        parts.append(f'  <rect x="{x + 14}" y="{y + 1}" width="32" height="2.5" rx="1.25" fill="{color}" fill-opacity="0.85"/>')
        parts.append(f'  <circle cx="{cx}" cy="{cy}" r="17" fill="{color}" fill-opacity="0.14"/>')
        parts.append(f'  <circle cx="{cx}" cy="{cy}" r="17" fill="none" stroke="{color}" stroke-opacity="0.48" stroke-width="1.2"/>')

        if icon == "spark":
            parts.append(
                f'  <path d="M{cx} {cy - 7} L{cx + 2} {cy - 2} L{cx + 7} {cy} L{cx + 2} {cy + 2} '
                f'L{cx} {cy + 7} L{cx - 2} {cy + 2} L{cx - 7} {cy} L{cx - 2} {cy - 2} Z" fill="{color}"/>'
            )
        elif icon == "code":
            parts.append(
                f'  <path d="M{cx - 3} {cy - 5} L{cx - 8} {cy} L{cx - 3} {cy + 5} '
                f'M{cx + 3} {cy - 5} L{cx + 8} {cy} L{cx + 3} {cy + 5}" '
                f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            )
        elif icon == "layers":
            parts.append(
                f'  <path d="M{cx} {cy - 6} L{cx + 7} {cy - 2} L{cx} {cy + 2} L{cx - 7} {cy - 2} Z '
                f'M{cx - 7} {cy + 2.5} L{cx} {cy + 6.5} L{cx + 7} {cy + 2.5}" '
                f'fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
            )
        else:
            parts.append(
                f'  <path d="M{cx - 4} {cy + 6} V{cy - 6} H{cx + 5} L{cx + 3} {cy - 2} L{cx + 5} {cy + 2} H{cx - 4}" '
                f'fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
            )

        parts.append(
            f'  <text class="sans" x="{x + 56}" y="{y + 31}" font-size="17.5" font-weight="700" fill="{t["text"]}">{esc(big)}</text>'
        )
        parts.append(
            f'  <text class="sans" x="{x + 56}" y="{y + 50}" font-size="11" fill="{t["muted"]}">{esc(sub)}</text>'
        )

    return svg_wrap(w, h, theme_key, "Milestones", "", "\n".join(parts))


def main():
    OUT.mkdir(exist_ok=True)
    user = api("/users/" + USER)
    repos = [
        r
        for r in api("/users/%s/repos?per_page=100&type=owner" % USER)
        if not r["fork"] and r["name"].lower() not in PROFILE_REPOS
    ]

    stars = sum(r["stargazers_count"] for r in repos)
    forks = sum(r["forks_count"] for r in repos)

    lang_bytes = {}
    repo_top_lang = {}
    for r in repos:
        try:
            langs = api("/repos/%s/%s/languages" % (USER, r["name"]))
            if langs:
                repo_top_lang[r["name"]] = max(langs.items(), key=lambda kv: kv[1])[0]
                for k, v in langs.items():
                    lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception as e:
            print("skip languages of", r["name"], e)

    picked = sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:4]

    for theme in ("dark", "light"):
        (OUT / f"stats-{theme}.svg").write_text(
            build_stats(user, repos, stars, lang_bytes, theme), encoding="utf-8"
        )
        (OUT / f"langs-{theme}.svg").write_text(
            build_langs(repos, lang_bytes, theme), encoding="utf-8"
        )
        (OUT / f"repos-{theme}.svg").write_text(
            build_repos(picked, repo_top_lang, theme), encoding="utf-8"
        )
        (OUT / f"milestones-{theme}.svg").write_text(
            build_milestones(user, repos, lang_bytes, theme), encoding="utf-8"
        )

    print(
        "user=%s stars=%d forks=%d repos=%d langs=%d"
        % (USER, stars, forks, len(repos), len(lang_bytes))
    )
    for f in sorted(OUT.glob("*.svg")):
        print("  ->", f.name, f.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
