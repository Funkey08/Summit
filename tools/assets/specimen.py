"""Specimen sheet for assets/scenery: every asset at three times of day, with
the role colours a Poster theme would use. Output: an HTML file (argv[1]).
Clips lit/shade tones to their material's base path, as the renderer does."""
import glob
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "scenery")
ROOT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.abspath(
    "/Users/fmava/Library/CloudStorage/OneDrive-HarvardUniversity/Coding Projects for Fun/Summit/assets/scenery")

# role colours per time: material -> (base, lit, shade, line)
PAL = {
    "day": {
        "foliage": ("#6f8f4e", "#93ad62", "#4f6d3e", "#4a6439"), "trunk": ("#6b5443", "#7d6552", "#54412f", "#46362a"),
        "leaf": ("#7aa04c", "#9cbd62", "#5a7d3a", "#4f6f34"), "stem": ("#8aa35a", "#9cb468", "#6d8746", "#5e7740"),
        "wall": ("#ece2cf", "#f6eee0", "#c9bca3", "#a8987c"), "paint": ("#3f7f8a", "#4f939e", "#326870", "#2a5a61"),
        "roof": ("#a9a39a", "#c4beb3", "#8a847b", "#7d776e"), "opening": ("#4a4038", "#4a4038", "#3a322b", "#3a322b"),
        "rock": ("#a59a8c", "#c2b8a9", "#82786c", "#71675c"), "cloth": ("#3b72b0", "#4a82c0", "#2f5f95", "#e8e2d2"),
        "glow": "none", "sky": "#bcd7df", "ground": "#a7a46e",
    },
    "golden": {
        "foliage": ("#7a8a46", "#b3a75a", "#4e5e3c", "#4a5636"), "trunk": ("#6e4f3a", "#9a6a46", "#4e3a2c", "#432f24"),
        "leaf": ("#8a9a44", "#c0b058", "#5c6c3c", "#53622f"), "stem": ("#94984f", "#b9ac5f", "#6c7444", "#5f6a3c"),
        "wall": ("#f0d6b2", "#ffe3bd", "#b9a08a", "#9c846f"), "paint": ("#4c7a78", "#6a8f80", "#35575e", "#2e4d53"),
        "roof": ("#b49a84", "#e0b58c", "#7e7280", "#6e6272"), "opening": ("#4a3a34", "#4a3a34", "#3a2e2a", "#3a2e2a"),
        "rock": ("#b39a84", "#e0b897", "#7c6e74", "#6c5f66"), "cloth": ("#4a72a8", "#6a8cb8", "#38578a", "#f0dcc0"),
        "glow": "none", "sky": "#f2c08e", "ground": "#b09a62",
    },
    "night": {
        "foliage": ("#22324a", "#2c3e5a", "#18243a", "#16213a"), "trunk": ("#1c2436", "#232d42", "#141b2a", "#121827"),
        "leaf": ("#243652", "#2e4462", "#1a2840", "#18253c"), "stem": ("#26364e", "#2e4058", "#1c2a3e", "#1a273a"),
        "wall": ("#4a5674", "#58668a", "#36405a", "#323b54"), "paint": ("#2c4256", "#324a60", "#223444", "#203040"),
        "roof": ("#3e4a66", "#4c5a7a", "#2c3650", "#2a334c"), "opening": ("#1a2030", "#1a2030", "#141826", "#141826"),
        "rock": ("#3a4460", "#4a5676", "#2a3248", "#283044"), "cloth": ("#2e4470", "#3a5482", "#24365a", "#5a668a"),
        "glow": "#ffd98a", "sky": "#1b2747", "ground": "#1f2a40",
    },
}


def load():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*", "*.svg"))):
        txt = open(path).read()
        name = os.path.relpath(path, ROOT)[:-4]
        out.append((name, txt))
    return out


def colourise(name, txt, time, uid):
    pal = PAL[time]
    box = re.search(r'viewBox="([^"]+)"', txt).group(1)
    paths = re.findall(r'<path class="(\w+) (\w+)" d="([^"]+)"([^>]*)/>', txt)
    defs, body = [], []
    bases = {m: d for m, t, d, _ in paths if t == "base"}
    for mat, tone, d, rest in paths:
        if tone == "glow":
            if pal["glow"] != "none":
                body.append(f'<path d="{d}" fill="{pal["glow"]}"/>')
            continue
        cols = pal.get(mat, ("#f0f", "#f0f", "#f0f", "#f0f"))
        idx = {"base": 0, "lit": 1, "shade": 2, "line": 3}[tone]
        if tone == "line":
            sw = re.search(r'stroke-width="([\d.]+)"', rest)
            body.append(f'<path d="{d}" fill="none" stroke="{cols[3]}" stroke-width="{sw.group(1) if sw else 1}" stroke-linecap="round"/>')
        elif tone == "base":
            body.append(f'<path d="{d}" fill="{cols[0]}"/>')
        else:
            cid = f"{uid}-{mat}"
            if mat in bases and not any(x.startswith(f'<clipPath id="{cid}"') for x in defs):
                defs.append(f'<clipPath id="{cid}"><path d="{bases[mat]}"/></clipPath>')
            body.append(f'<path d="{d}" fill="{cols[idx]}" clip-path="url(#{cid})"/>')
    return f'<svg viewBox="{box}" class="a"><defs>{"".join(defs)}</defs>{"".join(body)}</svg>'


assets = load()
cells = []
n = 0
for time in ("day", "golden", "night"):
    row = [f'<h2>{time}</h2><div class="row" style="background:{PAL[time]["sky"]}">']
    for name, txt in assets:
        n += 1
        h = float(re.search(r'data-height-m="([\d.]+)"', txt).group(1))
        row.append(f'<figure><div class="slot" style="--h:{max(28, min(150, h * 13))}px">{colourise(name, txt, time, "u" + str(n))}</div>'
                   f'<div class="gr" style="background:{PAL[time]["ground"]}"></div><figcaption>{name}<br>{h} m</figcaption></figure>')
    row.append("</div>")
    cells.append("".join(row))

html = """<!doctype html><meta charset="utf-8"><style>
body{margin:16px;font:12px -apple-system,system-ui;color:#333;background:#f4efe6}
h2{font-size:13px;margin:14px 0 4px;text-transform:uppercase;letter-spacing:.1em}
.row{display:flex;flex-wrap:wrap;align-items:flex-end;gap:14px;padding:16px 12px 8px;border-radius:8px}
figure{margin:0;display:flex;flex-direction:column;align-items:center}
.slot{height:160px;display:flex;align-items:flex-end}
.slot svg{height:var(--h);width:auto;overflow:visible}
.gr{width:100%;min-width:60px;height:6px;border-radius:2px}
figcaption{font-size:10px;text-align:center;margin-top:4px;color:#555;background:#f4efe6c0;padding:1px 4px;border-radius:3px}
</style>""" + "".join(cells)
open(sys.argv[1], "w").write(html)
print("wrote", sys.argv[1], len(assets), "assets")
