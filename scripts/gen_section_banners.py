# -*- coding: utf-8 -*-
"""Rebuild assets/sec/*.svg section banners for the Ruijie README.

Edit SECTIONS below to change titles / colours, then run:
    python scripts/gen_section_banners.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sec")
os.makedirs(OUT, exist_ok=True)

# (num, cn, en, color_start, color_end)
SECTIONS = [
    ("01", "这是什么", "What is this", "#0e7490", "#06b6d4"),
    ("02", "为什么做这个", "Why this exists", "#be123c", "#e11d48"),
    ("03", "它解决什么问题", "What problem does it solve", "#b91c1c", "#dc2626"),
    ("04", "核心亮点", "Highlight", "#ee3f4d", "#f97362"),
    ("05", "和手动做的区别", "Manual vs. this skill", "#6d28d9", "#8b5cf6"),
    ("06", "一次实验怎么跑", "How a lab runs", "#0369a1", "#0284c7"),
    ("07", "覆盖范围", "Coverage", "#047857", "#059669"),
    ("08", "目录结构", "Directory structure", "#475569", "#64748b"),
    ("09", "使用条件", "Requirements", "#155e75", "#0891b2"),
    ("10", "快速开始", "Quick start", "#075985", "#0ea5e9"),
    ("11", "配置外置", "Externalized config", "#7c2d12", "#c2410c"),
    ("12", "实测踩坑", "Field notes", "#a16207", "#ca8a04"),
    ("13", "边界与不适用", "Scope", "#c2410c", "#ea580c"),
    ("14", "版权与许可", "Copyright & License", "#1d4ed8", "#2563eb"),
    ("15", "版本说明", "Version notes", "#4b5563", "#6b7280"),
]

FONT = "Noto Sans SC, Microsoft YaHei, PingFang SC, Hiragino Sans GB, sans-serif"

TPL = """<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="64" viewBox="0 0 1000 64" role="img" aria-label="{aria}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/>
      <stop offset="1" stop-color="{c2}"/>
    </linearGradient>
    <linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.20"/>
      <stop offset="0.55" stop-color="#ffffff" stop-opacity="0.04"/>
      <stop offset="1" stop-color="#000000" stop-opacity="0.06"/>
    </linearGradient>
  </defs>
  <rect width="1000" height="64" rx="12" fill="url(#bg)"/>
  <rect width="1000" height="64" rx="12" fill="url(#gloss)"/>
  <rect x="0.5" y="0.5" width="999" height="63" rx="12" fill="none" stroke="#ffffff" stroke-opacity="0.22"/>
  <circle cx="46" cy="32" r="21" fill="#ffffff" fill-opacity="0.16" stroke="#ffffff" stroke-opacity="0.42" stroke-width="1.2"/>
  <text x="46" y="32" text-anchor="middle" dominant-baseline="central" font-family="{font}" font-size="18" font-weight="700" fill="#ffffff">{num}</text>
  <text x="84" y="32" text-anchor="start" dominant-baseline="central" font-family="{font}" font-size="23" font-weight="700" fill="#ffffff" letter-spacing="0.4">{title}</text>
  <text x="958" y="32" text-anchor="end" dominant-baseline="central" font-family="{font}" font-size="14" font-weight="500" fill="#ffffff" fill-opacity="0.72" letter-spacing="0.6">{sub}</text>
</svg>
"""


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


made = 0
for num, cn, en, c1, c2 in SECTIONS:
    for suffix, title, sub in (("cn", cn, en), ("en", en, cn)):
        svg = TPL.format(aria=esc(num + " " + title), c1=c1, c2=c2, font=FONT,
                         num=num, title=esc(title), sub=esc(sub))
        with open(os.path.join(OUT, f"{num}-{suffix}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
        made += 1

print("svg files written:", made)
