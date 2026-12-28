"""Golden-age -> app `summit-looks/2` exporter (docs/looks-format.md, tools/looks/layers.py).

    export GA_OUT=$NIGHT/renders/golden-age
    nice uv run --with numpy --with pillow --with skia-python python export_looks.py <scene module> [more ...]
        [--gif DIR]   also write DIR/golden-age-<peak>-loop.gif (noon) + -loop-night.gif with layers.preview_gif
        [--out ROOT]  look folder root (default: <repo>/assets/looks/golden-age)

How a scene becomes layers. The scene's `build(mode, 1600, 1025)` SVG is split with `galib.split_layers` at its
`galib.mark(name, group)` groups:
- back layer  = the static SVG (every mark removed), 2560x1640 opaque JPEG, rendered like the @2x stills
  (skia at 2x, Lanczos down, the scene's FRAME reframing);
- one sprite per mark = the mark's own SVG rendered with alpha, cropped to itself; pixels the mark draws but the full
  picture does not show (hidden behind a nearer ridge, tree or house drawn after it) are cut away, so a sprite never
  pops in front of what covered it at rest;
- a `near` layer only where the route must be hidden: static pixels under the route that the trail mask
  (<peak>-trail-mask.png) blacks out (hand-fitted golden-age routes mostly need none);
- route = <peak>-trail.json x2 (`set_route_from_trail`, slot `back`): the app draws the dashes, walked line and hiker
  over the back layer and under every sprite (clouds pass in front of the route).

Motion per mark group (STYLE.md 12): every period divides LOOP = 7.2 s (= 80 GIF frames of 90 ms), so each phase
repeats seamlessly; nothing travels across the frame, so a sprite's rest position (t = 0) is the still.
  clouds  bob   ax 26 px (13 app px), period 7.2, phase by name: a slow sway (true drift needs belts built free of
          occluders; scenes can override with MOTION = {name: {...}})
  glints/water  twinkle cells 72x28 px, 0.25..1, period 2.4 (shimmer)
  stars   twinkle cells 150 px, 0.35..1, period 3.6
  lights  twinkle cells 40 px, 0.72..1, period 3.6 (windows and lamps breathe, never go out);
          names with "headlamp" 0.35..1, period 1.8 (they blink)
  smoke   breathe amp 0.07 anchored at the chimney (foot), period 2.4
  flags   bob ax 2 ay 1.5 px, period 0.9 (flutter)
  birds   bob ax 34 ay 10 px, period 7.2 (gliding)
  trains  bob ax 22 px, period 7.2 (creeping along the track)
  boats   bob ax 8 ay 2 px, period 3.6 (rocking)
  people/animals  bob ay 1.5 px, period 1.8 / static
A scene may set MOTION = {mark name: motion dict} and LOOK_FRAME / FRAME = (k, py) (the reframing it renders with).
"""
import importlib
import json
import math
import os
import random
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "tools", "looks"))
import galib  # noqa: E402
import layers  # noqa: E402

LOOP = 7.2
SIZE = layers.SIZE
HOURS = {"noon": "12.00", "night": "21.00", "dawn": "06.00", "dusk": "18.00"}
# frames the eve scenes render with (render_all(..., frame=...)); galib scenes carry FRAME themselves
EVE_FRAMES = {"fuji": (1.15, 750), "matterhorn": (1.25, 700), "everest": (1.2, 0), "kilimanjaro": None,
              "elbrus": (1.15, 700)}


def raster(svg_text, frame, ss=2, alpha=False):
    """skia render of a 1600x1025 design SVG to 2560x1640 (RGBA uint8 when alpha, else RGB), like poster.rasterise."""
    import skia
    vw, vh = galib.APP[0], galib.APP[1]
    W, H = SIZE[0] * ss, SIZE[1] * ss
    dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream(svg_text.encode()))
    surf = skia.Surface(W, H)
    with surf as c:
        c.clear(skia.ColorTRANSPARENT if alpha else skia.ColorWHITE)
        c.scale(W / vw, H / vh)
        if frame:
            k, py = frame
            c.translate(0, py)
            c.scale(k, k)
            c.translate(0, -py)
        dom.render(c)
    img = surf.makeImageSnapshot()
    arr = np.ascontiguousarray(img.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType))
    del img, surf
    im = Image.fromarray(arr if alpha else arr[:, :, :3], "RGBA" if alpha else "RGB")
    if ss != 1:
        im = im.resize(SIZE, Image.LANCZOS)
    return im


def cells(rgba, cw, ch, seed):
    """Twinkle cells [sx, sy, w, h, phase] over the sprite's non-empty cw x ch tiles."""
    a = np.asarray(rgba)[:, :, 3]
    g = random.Random(seed)
    out = []
    H, W = a.shape
    for y in range(0, H, ch):
        for x in range(0, W, cw):
            w, h = min(cw, W - x), min(ch, H - y)
            if a[y:y + h, x:x + w].max() > 0:
                out.append([x, y, w, h, round(g.random() * 0.999, 3)])
    return out


def motion_for(name, group, rgba, seed, cut=False):
    ph = round((sum(map(ord, name)) * 0.137) % 1, 3)
    if group == "clouds":
        # a cloud partly hidden (its foot behind a forest or ridge) keeps its cut edge: sway it less
        return {"type": "bob", "ax": 10 if cut else 26, "ay": 0, "period": 7.2, "phase": ph}
    if group in ("glints", "water"):
        return {"type": "twinkle", "period": 2.4, "min": 0.25, "max": 1.0, "cells": cells(rgba, 72, 28, seed)}
    if group == "stars":
        return {"type": "twinkle", "period": 3.6, "min": 0.35, "max": 1.0, "cells": cells(rgba, 150, 150, seed)}
    if group == "lights":
        if "headlamp" in name:
            return {"type": "twinkle", "period": 1.8, "min": 0.35, "max": 1.0, "cells": cells(rgba, 40, 40, seed)}
        return {"type": "twinkle", "period": 3.6, "min": 0.72, "max": 1.0, "cells": cells(rgba, 40, 40, seed)}
    if group == "smoke":
        return {"type": "breathe", "amp": 0.07, "anchor": [0.5, 1.0], "period": 2.4, "phase": ph}
    if group == "flags":
        return {"type": "bob", "ax": 2, "ay": 1.5, "period": 0.9, "phase": ph}
    if group == "birds":
        return {"type": "bob", "ax": 34, "ay": 10, "period": 7.2, "phase": ph}
    if group == "trains":
        return {"type": "bob", "ax": 22, "ay": 0, "period": 7.2, "phase": 0.0}
    if group == "boats":
        return {"type": "bob", "ax": 8, "ay": 2, "period": 3.6, "phase": ph}
    if group == "people":
        return {"type": "bob", "ax": 0, "ay": 1.5, "period": 1.8, "phase": ph}
    return {"type": "static"}


def _seg_dist_mask(pts, shape, r):
    """Boolean mask of pixels within r of the polyline pts (canvas px)."""
    from PIL import ImageDraw
    m = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(m)
    d.line([tuple(p[:2]) for p in pts], fill=255, width=int(2 * r), joint="curve")
    return np.asarray(m) > 0


def export(mod, out_root=None, gif_dir=None, hours=None, renders=None):
    peak = getattr(mod, "PEAK_ID", None) or (mod.PEAK if isinstance(getattr(mod, "PEAK", None), str) else None)
    if peak is None:
        peak = mod.__name__.replace("_", "-")
    frame = getattr(mod, "LOOK_FRAME", None) or (getattr(mod, "FRAME", None) if isinstance(getattr(mod, "FRAME", None), tuple) else None)
    if frame is None:
        frame = EVE_FRAMES.get(peak)
    renders = renders or os.environ.get("GA_OUT") or galib.OUT
    out_root = out_root or os.path.join(REPO, "assets", "looks", "golden-age")
    d = os.path.join(out_root, peak)
    os.makedirs(d, exist_ok=True)
    jp = os.path.join(d, "layers.json")
    if os.path.exists(jp):
        os.remove(jp)     # phases are rewritten together; stale phases never linger
    if hours is None:
        hours = ["noon", "night"] + [h for h in ("dawn", "dusk") if os.path.exists(f"{renders}/{peak}-h{HOURS[h]}-app.png")]
    trail = f"{renders}/{peak}-trail.json"
    tmask = f"{renders}/{peak}-trail-mask.png"
    over = getattr(mod, "MOTION", {})
    report = {"peak": peak, "phases": {}}
    for hi, mode in enumerate(hours):
        svg = mod.build(mode, galib.APP[0], galib.APP[1])
        static, marks = galib.split_layers(svg)
        S = raster(static, frame)
        S1 = np.asarray(raster(static, frame, ss=1), dtype=np.int16)
        ex = layers.LookExport(peak, "golden-age", mode)
        ex.add_layer("back", S, opaque=True)
        z = "back"
        route_pts = None
        if os.path.exists(trail):
            with open(trail) as fh:
                route_pts = [[p[0] * 2, p[1] * 2, p[2]] for p in json.load(fh)["points"]]
        if route_pts and os.path.exists(tmask):
            m = np.asarray(Image.open(tmask).convert("L").resize(SIZE, Image.NEAREST)) < 128
            near = m & _seg_dist_mask(route_pts, m.shape, 14)
            if near.any():
                rgba = np.zeros(m.shape + (4,), np.uint8)
                rgba[..., :3] = np.asarray(S)
                rgba[..., 3] = near * 255
                ex.add_layer("near", rgba)
                z = "near"
        names = []
        for i, (name, (group, txt)) in enumerate(marks.items()):
            M = raster(txt, frame, ss=1, alpha=True)
            Ma = np.array(M)
            # what this mark really shows: the static picture with ONLY this mark in place, minus the static one
            # (other marks are ignored, so one moving sprite never leaves a hole where another covered it)
            only = galib._MARK_RE.sub(lambda m, n=name: m.group(0) if m.group(1) == n else "", svg)
            shown = np.abs(np.asarray(raster(only, frame, ss=1), dtype=np.int16) - S1).sum(2) > 6
            cut = int(((Ma[..., 3] > 0) & ~shown).sum()) > 400
            Ma[..., 3] = np.where(shown, Ma[..., 3], 0)
            bb = Image.fromarray(Ma[..., 3]).getbbox()
            if bb is None:
                continue
            spr = Image.fromarray(Ma, "RGBA").crop(bb)
            mo = dict(over.get(name) or motion_for(name, group, spr, seed=hi * 100 + i, cut=cut))
            if mo["type"] == "twinkle" and not mo.get("cells") and not mo.get("points"):
                mo = {"type": "static"}
            ex.add_sprite(name, spr, motion=mo, z=z, x=bb[0], y=bb[1])
            names.append(f"{group}:{name}:{mo['type']}")
        if route_pts:
            ex.set_route(route_pts, slot="back")
        ex.set_loop(LOOP)
        ex.write(d)
        # guard: the flattened t=0 still must match the scene's own render (a wrong FRAME shifts everything)
        rp = f"{renders}/{peak}-h{HOURS[mode]}-app.png"
        if os.path.exists(rp):
            a = np.asarray(Image.open(os.path.join(d, f"h{HOURS[mode]}.jpg")).convert("RGB"), dtype=np.int16)
            b = np.asarray(Image.open(rp).convert("RGB"), dtype=np.int16)
            mad = float(np.abs(a - b).mean()) if a.shape == b.shape else 999.0
            report.setdefault("still_vs_render_mad", {})[mode] = round(mad, 2)
            if mad > 4:
                print(f"WARNING {peak} {mode}: exported still differs from {rp} (mean abs diff {mad:.1f}); "
                      f"set FRAME/LOOK_FRAME in the scene to the frame it renders with, or re-render it")
        report["phases"][mode] = names
        print(peak, mode, len(names), "sprites", "near" if z == "near" else "")
    v = layers.validate(d, seam=True)
    report["validate"] = {k: v[k] for k in ("ok", "errors", "warnings", "bytes") if k in v}
    report["validate"]["seams"] = v.get("seams")
    if gif_dir:
        os.makedirs(gif_dir, exist_ok=True)
        report["gif"] = {}
        for ph, suf in (("h12.00", ""), ("h21.00", "-night")):
            g = os.path.join(gif_dir, f"golden-age-{peak}-loop{suf}.gif")
            report["gif"][g] = layers.preview_gif(d, g, seconds=LOOP, fps=11, phase=ph, scale=0.5)
    return report


def main(argv):
    gif_dir, out_root, mods = None, None, []
    it = iter(argv)
    for a in it:
        if a == "--gif":
            gif_dir = next(it)
        elif a == "--out":
            out_root = next(it)
        else:
            mods.append(re.sub(r"\.py$", "", a))
    res = []
    for name in mods:
        mod = importlib.import_module(name)
        r = export(mod, out_root, gif_dir)
        print(json.dumps(r, indent=1))
        res.append(r)
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
