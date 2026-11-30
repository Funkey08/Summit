"""Specimen sheet for assets/scenery: every asset at one or all times of day,
coloured with the suggested material colours (assets/scenery/materials.json)
and leaf/flower keys (assets/scenery/biomes.json), the way a Poster theme
would draw them. lit/shade tones are clipped to their material's base path
(all base paths of that material together), as the renderer does. Each section
scales assets by real height; a strip at the end draws every asset at 24 px
tall to check that it still reads.

Usage: python3 tools/assets/specimen.py OUT.html [--time day|golden|night|all]
       [--only tree,plant,...] [--root assets/scenery]
"""
import argparse
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "scenery"))

# px per metre per section (sections are the folder names)
SCALE = {"tree": 5.0, "plant": 22, "shrub": 30, "house": 9, "city": 1.6, "structure": 5, "boat": 7, "vehicle": 9,
         "tent": 34, "rock": 30, "cloth": 120, "cloud": 0.12}
SKY = {"day": "#bcd7df", "golden": "#f2c08e", "night": "#1b2747"}
GROUND = {"day": "#a7a46e", "golden": "#b09a62", "night": "#1f2a40"}
TINTS = ["#c8402e", "#2f6fb0", "#3f8a5a", "#e0a630", "#7a4fa0", "#e06a2a"]


def hx(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, t):
    A, B = hx(a), hx(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(A, B))


def at_time(c, time, tone):
    if time == "day":
        return c
    if time == "golden":
        warm = "#ff9a4a" if tone in ("lit", "base") else "#6a4a7a"
        return mix(c, warm, 0.24 if tone == "lit" else 0.16)
    return mix(c, "#1c2846", 0.8 if tone != "lit" else 0.74)


def load_tables(root):
    mats = json.load(open(os.path.join(root, "materials.json")))["materials"]
    leaf, flower = {}, {}
    bp = os.path.join(root, "biomes.json")
    if os.path.exists(bp):
        b = json.load(open(bp))
        leaf, flower = b.get("leaf", {}), b.get("flower", {})
    return mats, leaf, flower


def colourise(txt, time, uid, mats, leaf, flower, tint):
    box = re.search(r'viewBox="([^"]+)"', txt).group(1)
    lk = (re.search(r'data-leaf="([^"]+)"', txt) or [None, None])[1]
    fk = (re.search(r'data-flower="([^"]+)"', txt) or [None, None])[1]
    bark_red = 'data-bark="red"' in txt
    paths = re.findall(r'<path class="(\w+) (\w+)" d="([^"]+)"([^>]*)/>', txt)
    bases = {}
    for m, t, d, _ in paths:
        if t == "base":
            bases[m] = bases.get(m, "") + " " + d
    defs, body = [], []
    idx = {"base": 0, "lit": 1, "shade": 2, "line": 3}
    for mat, tone, d, rest in paths:
        if tone == "glow":
            if time == "night":
                body.append(f'<path d="{d}" fill="#ffd98a"/>')
            continue
        cols = mats.get(mat, {}).get("day", ["#ff00ff"] * 4)
        if mat in ("foliage", "leaf") and lk in leaf:
            k = leaf[lk]
            cols = [k[0], k[1], k[2], mix(k[2], "#000000", 0.15)]
        if mat == "flower" and fk in flower:
            k = flower[fk]
            cols = [k[0], k[1], k[2], k[2]]
        if mat == "bark" and bark_red:
            cols = ["#b0583a", "#c87050", "#8a4229", "#6a3220"]
        tinted = (re.search(r'data-tint="([^"]+)"', txt) or [None, None])[1]
        if tint and (mat == tinted or (mat in ("cloth", "livery") and mats.get(mat, {}).get("tint"))):
            cols = [tint, mix(tint, "#ffffff", 0.2), mix(tint, "#000000", 0.22), mix(tint, "#000000", 0.35)]
        c = at_time(cols[idx[tone]], time, tone)
        if tone == "line":
            sw = re.search(r'stroke-width="([\d.]+)"', rest)
            body.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{sw.group(1) if sw else 1}" stroke-linecap="round"/>')
        elif tone == "base":
            body.append(f'<path d="{d}" fill="{c}"/>')
        else:
            cid = f"{uid}-{mat}"
            if mat in bases and not any(x.startswith(f'<clipPath id="{cid}"') for x in defs):
                defs.append(f'<clipPath id="{cid}"><path d="{bases[mat]}"/></clipPath>')
            body.append(f'<path d="{d}" fill="{c}" clip-path="url(#{cid})"/>')
    return box, f'<defs>{"".join(defs)}</defs>{"".join(body)}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--time", default="all")
    ap.add_argument("--only", default="")
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--fixed", type=int, default=0, help="draw every asset at this height (review mode)")
    ap.add_argument("--names", default="", help="comma-separated name prefixes to include, e.g. tree/spruce,house/")
    a = ap.parse_args()
    mats, leaf, flower = load_tables(a.root)
    only = [s for s in a.only.split(",") if s]
    assets = []
    for path in sorted(glob.glob(os.path.join(a.root, "*", "*.svg"))):
        name = os.path.relpath(path, a.root)[:-4]
        if only and name.split("/")[0] not in only:
            continue
        if a.names and not any(name.startswith(p) for p in a.names.split(",")):
            continue
        assets.append((name, open(path).read()))
    times = ["day", "golden", "night"] if a.time == "all" else [a.time]
    out = []
    n = 0
    for time in times:
        out.append(f'<h1>{time}</h1>')
        sections = {}
        for name, txt in assets:
            sections.setdefault(name.split("/")[0], []).append((name, txt))
        for sec, items in sections.items():
            out.append(f'<h2>{sec} <small>({len(items)})</small></h2><div class="row" style="background:{SKY[time]}">')
            for i, (name, txt) in enumerate(items):
                n += 1
                h = float(re.search(r'data-height-m="([\d.]+)"', txt).group(1))
                box, inner = colourise(txt, time, f"u{n}", mats, leaf, flower, TINTS[i % len(TINTS)])
                px = max(18, min(120 if sec == "cloth" else 300, h * SCALE.get(sec, 10)))
                if 'data-anchor="top"' in txt:
                    px = max(18, min(120, h * SCALE.get(sec, 10)))
                if a.fixed:
                    px = a.fixed
                vb = [float(v) for v in box.split()]
                out.append(f'<figure><div class="slot"><svg viewBox="{box}" style="height:{px:.0f}px;width:{px * vb[2] / vb[3]:.0f}px">{inner}</svg></div>'
                           f'<div class="gr" style="background:{GROUND[time]}"></div><figcaption>{name.split("/")[1]}<br>{h:g} m</figcaption></figure>')
            out.append("</div>")
        out.append(f'<h2>small size (24 px tall)</h2><div class="row small" style="background:{SKY[time]}">')
        for i, (name, txt) in enumerate(assets):
            n += 1
            box, inner = colourise(txt, time, f"s{n}", mats, leaf, flower, TINTS[i % len(TINTS)])
            vb = [float(v) for v in box.split()]
            out.append(f'<svg viewBox="{box}" style="height:24px;width:{24 * vb[2] / vb[3]:.0f}px">{inner}</svg>')
        out.append("</div>")
    html = """<!doctype html><meta charset="utf-8"><style>
body{margin:16px;font:12px -apple-system,system-ui;color:#333;background:#f4efe6}
h1{font-size:15px;margin:18px 0 2px;text-transform:uppercase;letter-spacing:.12em}
h2{font-size:12px;margin:10px 0 4px;text-transform:uppercase;letter-spacing:.1em}
.row{display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px 14px;padding:14px 12px 8px;border-radius:8px}
.row.small{gap:6px;padding:10px}
figure{margin:0;display:flex;flex-direction:column;align-items:center}
.slot{display:flex;align-items:flex-end;min-height:20px}
.slot svg{overflow:visible}
.gr{width:100%;min-width:50px;height:5px;border-radius:2px}
figcaption{font-size:10px;text-align:center;margin-top:3px;color:#444;background:#f4efe6d0;padding:1px 4px;border-radius:3px}
</style>""" + "".join(out)
    open(a.out, "w").write(html)
    print("wrote", a.out, len(assets), "assets")


if __name__ == "__main__":
    main()
