"""Matterhorn (art/golden-age-matterhorn-clean) -> the app's summit-looks/2 layered look, with real motion.

    GA_OUT=<renders dir> nice uv run --with numpy --with pillow --with skia-python python export_matterhorn_look.py \
        [--out ROOT] [--phases noon,night]

What it adds to export_looks.py (which it reuses for rasters, cells and the default motions):
- frame-animated marks (matterhorn.FRAMES): the scene is rebuilt with matterhorn.ANIM[name] = i / n for each frame,
  so the Swiss flag waves (12 frames, 10 fps), the chimney smoke billows (24 frames) and the cotton grass sways
  (24 frames each); frames share one box, cropped to their union;
- the Gornergrat train on a `path`: the train sprite climbs the line (30 canvas px/s, period 36 s), hidden behind
  the shore knoll at its start and off the canvas at its end, so the seam never shows. Its reflection is a second
  sprite (the train flipped about the waterline and tinted like the mirror) on the mirrored path;
- two occluder layers found with matterhorn.PROBE_TRAIN (the train's whole swept band drawn in magenta): pixels of
  the band where the probe render equals the static render are covered by something nearer (the knoll, its trees,
  the lake surface below the waterline), so they go into `train-front` (over the train) and `mirror-front` (over
  its reflection);
- the lake ripples drift (matterhorn.MOTION bob), glints and lights twinkle, birds glide; every sprite but the train
  pair is drawn above the occluder layers (each is already cut to what it shows at rest).
Loop 36 s (every period divides it). The route is the look's hand-fitted trail.json (slot back).
"""
import json
import math
import os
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
import export_looks as EL  # noqa: E402
import matterhorn as M  # noqa: E402

FRAME = M.FRAME
SIZE = layers.SIZE
LOOP = 36.0
TRAIN_PERIOD = 36.0
TRAIN_SPEED = 30.0          # canvas px per second along the line (15 design units/s, about a rack train's pace)
HOURS = {"noon": "12.00", "night": "21.00", "dawn": "06.00"}
WATER = M.ymap(M.PEAK["water"]["y"])
YW = 2.0 * (WATER - 140.0)  # the waterline in canvas px


def cpx(x, y):
    """design (1600x1025 frame) -> canvas px of the reframed 2560x1640 look canvas."""
    return 2.0 * x, 2.0 * (y - 140.0)


def mark_text(svg, name):
    """SVG with only the first occurrence of mark `name` (outside any transform it sits in)."""
    body = re.search(r'<!--mark:' + re.escape(name) + r':.*?<!--/mark:' + re.escape(name) + r'-->', svg, re.S)
    head = svg[: svg.index("</defs>") + 7]
    return head + body.group(0) + "</svg>"


def raster_box(svg_text, box):
    """RGBA (unpremultiplied) render of canvas box (x0, y0, x1, y1) at 1x, like EL.raster(..., ss=1, alpha=True)."""
    import skia
    x0, y0, x1, y1 = box
    dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream(svg_text.encode()))
    surf = skia.Surface(x1 - x0, y1 - y0)
    with surf as c:
        c.clear(skia.ColorTRANSPARENT)
        c.translate(-x0, -y0)
        c.scale(SIZE[0] / galib.APP[0], SIZE[1] / galib.APP[1])
        k, py = FRAME
        c.translate(0, py)
        c.scale(k, k)
        c.translate(0, -py)
        dom.render(c)
    img = surf.makeImageSnapshot()
    arr = np.ascontiguousarray(img.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType))
    return Image.fromarray(arr, "RGBA")


def frames_sprite(mode, name, n, margin=48):
    texts = []
    for i in range(n):
        M.ANIM.clear()
        M.ANIM[name] = i / n
        texts.append(mark_text(M.build(mode, galib.APP[0], galib.APP[1]), name))
    M.ANIM.clear()
    a0 = np.asarray(EL.raster(texts[0], FRAME, ss=1, alpha=True))[..., 3]
    bb = Image.fromarray(a0).getbbox()
    box = (max(0, bb[0] - margin), max(0, bb[1] - margin), min(SIZE[0], bb[2] + margin), min(SIZE[1], bb[3] + margin))
    ims = [raster_box(t, box) for t in texts]
    ub = None
    for im in ims:
        b = im.getchannel("A").getbbox()
        if b:
            ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
    w, h = box[2] - box[0], box[3] - box[1]
    if ub[0] == 0 or ub[1] == 0 or ub[2] == w or ub[3] == h:
        print(f"WARNING {name}: frames touch their render box; raise the margin")
    return [im.crop(ub) for im in ims], box[0] + ub[0], box[1] + ub[1]


def export(out_root=None, phases=("noon", "night")):
    renders = os.environ.get("GA_OUT") or galib.OUT
    out_root = out_root or os.path.join(REPO, "assets", "looks", "golden-age")
    d = os.path.join(out_root, "matterhorn")
    os.makedirs(d, exist_ok=True)
    jp = os.path.join(d, "layers.json")
    if os.path.exists(jp):
        os.remove(jp)
    trail = os.path.join(d, "trail.json")
    report = {"peak": "matterhorn", "phases": {}}
    for hi, mode in enumerate(phases):
        M.ANIM.clear()
        M.PROBE_TRAIN = False
        svg = M.build(mode, galib.APP[0], galib.APP[1])
        static, marks = galib.split_layers(svg)
        back = EL.raster(static, FRAME)                                    # 2x supersampled, the stills' quality
        A1 = np.asarray(EL.raster(static, FRAME, ss=1), dtype=np.int16)
        ex = layers.LookExport("matterhorn", "golden-age", mode)
        ex.add_layer("back", back, opaque=True)

        # ---- the train, its reflection and the two occluder layers
        T = EL.raster(mark_text(svg, "gornergrat-train"), FRAME, ss=1, alpha=True)
        bb = T.getchannel("A").getbbox()
        spr = T.crop(bb)
        M.PROBE_TRAIN = True
        svgp = M.build(mode, galib.APP[0], galib.APP[1])
        M.PROBE_TRAIN = False
        keep = galib._MARK_RE.sub(lambda m: m.group(0) if m.group(1) == "gornergrat-train" else "", svgp)
        P1 = np.asarray(EL.raster(keep, FRAME, ss=1), dtype=np.int16)
        band = np.asarray(EL.raster(mark_text(svgp, "gornergrat-train"), FRAME, ss=1, alpha=True))[..., 3] >= 250
        rows = np.arange(SIZE[1])[:, None]
        occl = np.abs(P1 - A1).sum(2) <= 6
        front_top = band & ((rows >= YW) | occl)
        bandm = np.zeros_like(band)
        for r in range(SIZE[1]):
            src = int(round(2 * YW - r - 1))
            if 0 <= src < SIZE[1]:
                bandm[r] = band[src]
        # the reflection shows only on the water: where the mirrored band rises above the waterline (the hidden
        # start, where the line runs below the water level behind the knoll) it is always covered
        front_mirror = bandm & (occl | (rows < YW))
        backa = np.asarray(back.convert("RGB"))
        for nm, msk in (("train-front", front_top), ("mirror-front", front_mirror)):
            rgba = np.zeros(SIZE[::-1] + (4,), np.uint8)
            rgba[..., :3] = backa
            rgba[..., 3] = msk.astype(np.uint8) * 255
            ex.add_layer(nm, rgba)
        # path of the sprite centre: the still's centre slid along the rail
        g = M.RAIL_G
        cx_s, cy_s = (bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0
        ax_, ay_ = cpx(M.TRAIN_X, M.rail_y(M.TRAIN_X))
        off = (cx_s - ax_, cy_s - ay_)
        x0 = M.TRAIN_SPAN[0]
        x1 = x0 + TRAIN_SPEED * TRAIN_PERIOD / (2.0 * math.hypot(1.0, g))
        p0 = cpx(x0, M.rail_y(x0))
        p1 = cpx(x1, M.rail_y(x1))
        pts = [[round(p0[0] + off[0], 2), round(p0[1] + off[1], 2)], [round(p1[0] + off[0], 2), round(p1[1] + off[1], 2)]]
        phase = round((M.TRAIN_X - x0) / (x1 - x0), 5)
        ex.add_sprite("gornergrat-train", spr, motion={"type": "path", "points": pts, "period": TRAIN_PERIOD, "phase": phase},
                      z="back", x=bb[0], y=bb[1])
        tint = np.array([int(M.PAL[mode]["lake_tint"][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        la = float(M.PAL[mode]["lake_a"])
        sm = np.asarray(spr.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float32)
        sm[..., :3] = sm[..., :3] * (1 - la) + tint * la
        sprm = Image.fromarray(np.clip(sm + 0.5, 0, 255).astype(np.uint8), "RGBA")
        ym = 2 * YW - bb[3]
        ptsm = [[p[0], round(2 * YW - p[1], 2)] for p in pts]
        ex.add_sprite("gornergrat-train-mirror", sprm, motion={"type": "path", "points": ptsm, "period": TRAIN_PERIOD,
                                                                "phase": phase}, z="train-front", x=bb[0], y=ym)
        # check: at the path's ends the train must be hidden (behind the knoll / off the canvas)
        hid = {}
        for (sp_, pp_, fm_, tag) in ((spr, pts, front_top | front_mirror, ""), (sprm, ptsm, front_mirror, "mirror-")):
            for u, lab in ((0.0, "start"), (0.9999, "end")):
                px_ = pp_[0][0] + (pp_[1][0] - pp_[0][0]) * u
                py_ = pp_[0][1] + (pp_[1][1] - pp_[0][1]) * u
                sa = np.asarray(sp_)[..., 3] > 8
                ys, xs = np.nonzero(sa)
                X = np.round(xs + px_ - sp_.size[0] / 2.0).astype(int)
                Y = np.round(ys + py_ - sp_.size[1] / 2.0).astype(int)
                on = (X >= 0) & (X < SIZE[0]) & (Y >= 0) & (Y < SIZE[1])
                vis = on.copy()
                vis[on] = ~fm_[Y[on], X[on]]
                hid[tag + lab] = int(vis.sum())
        report.setdefault("train_visible_px_at_seam", {})[mode] = hid
        names = [f"trains:gornergrat-train:path", "trains:gornergrat-train-mirror:path"]

        # ---- frame-animated marks
        for name, (n, fps) in M.FRAMES.items():
            if name not in marks:
                continue
            frs, fx, fy = frames_sprite(mode, name, n)
            ex.add_sprite(name, frs, motion={"type": "frames", "fps": fps, "period": n / fps}, z="mirror-front", x=fx, y=fy)
            names.append(f"{marks[name][0]}:{name}:frames x{n}")

        # ---- every other mark: as export_looks does (cut to what it shows at rest)
        for i, (name, (group, txt)) in enumerate(marks.items()):
            if name in M.FRAMES or name.startswith("gornergrat-train"):
                continue
            Mi = EL.raster(txt, FRAME, ss=1, alpha=True)
            Ma = np.array(Mi)
            only = galib._MARK_RE.sub(lambda m, n=name: m.group(0) if m.group(1) == n else "", svg)
            shown = np.abs(np.asarray(EL.raster(only, FRAME, ss=1), dtype=np.int16) - A1).sum(2) > 6
            Ma[..., 3] = np.where(shown, Ma[..., 3], 0)
            b2 = Image.fromarray(Ma[..., 3]).getbbox()
            if b2 is None:
                continue
            sp = Image.fromarray(Ma, "RGBA").crop(b2)
            mo = dict(M.MOTION.get(name) or EL.motion_for(name, group, sp, seed=hi * 100 + i))
            if mo["type"] == "twinkle" and not mo.get("cells") and not mo.get("points"):
                mo = {"type": "static"}
            ex.add_sprite(name, sp, motion=mo, z="mirror-front", x=b2[0], y=b2[1])
            names.append(f"{group}:{name}:{mo['type']}")
        if os.path.exists(trail):
            ex.set_route_from_trail(trail, slot="back")
        ex.set_loop(LOOP)
        ex.write(d)
        rp = os.path.join(renders, f"matterhorn-h{HOURS[mode]}-app.png")
        if os.path.exists(rp):
            a = np.asarray(Image.open(os.path.join(d, f"h{HOURS[mode]}.jpg")).convert("RGB"), dtype=np.int16)
            b = np.asarray(Image.open(rp).convert("RGB"), dtype=np.int16)
            report.setdefault("still_vs_render_mad", {})[mode] = round(float(np.abs(a - b).mean()), 2)
        report["phases"][mode] = names
        print("matterhorn", mode, len(names), "sprites")
    v = layers.validate(d, seam=True)
    report["validate"] = {k: v[k] for k in ("ok", "errors", "warnings", "bytes") if k in v}
    report["validate"]["seams"] = v.get("seams")
    return report


if __name__ == "__main__":
    out, ph = None, ("noon", "night")
    a = sys.argv[1:]
    for k, v in zip(a, a[1:]):
        if k == "--out":
            out = v
        elif k == "--phases":
            ph = tuple(v.split(","))
    print(json.dumps(export(out, ph), indent=1))
