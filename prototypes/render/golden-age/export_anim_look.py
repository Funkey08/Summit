"""Any golden-age scene -> the app's summit-looks/2 layered look, with real motion (generic version of
export_matterhorn_look.py).

    GA_OUT=<renders dir> nice uv run --with numpy --with pillow --with skia-python python export_anim_look.py <peak> \
        [--out ROOT] [--phases noon,night]

The scene module declares its animation (the "animation contract"):
    FRAME = (k, py) | None      the reframing its render_all uses (else export_looks.EVE_FRAMES[peak])
    ANIM = {}                   mark name -> phase u in [0, 1); u = 0 draws the still
    FRAMES = {name: (n, fps)}   frame-animated marks (the scene is rebuilt with ANIM[name] = i / n per frame)
    MOTION = {name: motion}     simple sprite motions (bob, drift, twinkle, static ...)
    VEHICLES = {name: {"still": (x, y), "start": (x, y), "end": (x, y), "period": s, "mirror_y": y | None}}
                                design-unit anchors; the vehicle mark is drawn with its anchor at "still" and travels a
                                straight `path` from start to end once per period (hidden at both ends)
    PROBE = set()               names whose swept band the scene draws in #ff00ff instead of the vehicle
    mirror_tint(mode) -> (hex, alpha)   optional tint of a vehicle's reflection sprite
    LOOP = 36.0                 optional loop length (every period must divide it)

For each vehicle: the sprite on its path, an occluder layer `<name>-front` (static pixels that stand in front of the
vehicle's swept band, found by rendering the band in magenta and keeping the band pixels the probe leaves
unchanged; for a land vehicle with mirror_y, everything of the band below the waterline as well), and with mirror_y
a tinted reflection sprite on the mirrored path plus `<name>-mirror-front`. Every other mark is drawn above all of
those layers, cut to what it shows at rest (export_looks' rule).
"""
import importlib
import json
import os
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

SIZE = layers.SIZE
HOURS = {"noon": "12.00", "night": "21.00", "dawn": "06.00", "dusk": "18.00"}


class Scene:
    def __init__(self, peak):
        self.peak = peak
        self.M = importlib.import_module(peak)
        M = self.M
        fr = getattr(M, "FRAME", None)
        self.frame = fr if isinstance(fr, tuple) else EL.EVE_FRAMES.get(peak)
        k, py = self.frame or (1.0, 0.0)
        self.k, self.py = k, py
        self.s = SIZE[0] / galib.APP[0]
        self.anim = getattr(M, "ANIM", None)
        if self.anim is None:
            M.ANIM = self.anim = {}
        self.frames = dict(getattr(M, "FRAMES", {}) or {})
        self.motion = dict(getattr(M, "MOTION", {}) or {})
        self.vehicles = dict(getattr(M, "VEHICLES", {}) or {})
        if self.vehicles and not isinstance(getattr(M, "PROBE", None), set):
            M.PROBE = set()
        self.loop = float(getattr(M, "LOOP", 36.0))

    def cpx(self, x, y):
        """design units -> canvas px of the 2560x1640 look canvas."""
        return self.s * self.k * x, self.s * (self.py + self.k * (y - self.py))

    def build(self, mode, anim=None, probe=()):
        self.anim.clear()
        self.anim.update(anim or {})
        if self.vehicles:
            self.M.PROBE.clear()
            self.M.PROBE.update(probe)
        try:
            return self.M.build(mode, galib.APP[0], galib.APP[1])
        finally:
            self.anim.clear()
            if self.vehicles:
                self.M.PROBE.clear()

    def raster(self, svg, ss=2, alpha=False):
        return EL.raster(svg, self.frame, ss=ss, alpha=alpha)


def mark_text(svg, name):
    """SVG with only the first occurrence of mark `name`."""
    m = galib._MARK_RE.search(svg)
    while m and m.group(1) != name:
        m = galib._MARK_RE.search(svg, m.end())
    head = svg[: svg.index("</defs>") + 7] if "</defs>" in svg else svg[: svg.index(">", svg.index("<svg")) + 1]
    return head + m.group(0) + "</svg>"


def only_mark(svg, name):
    return galib._MARK_RE.sub(lambda m: m.group(0) if m.group(1) == name else "", svg)


def raster_box(sc, svg_text, box):
    """RGBA (unpremultiplied) render of canvas box (x0, y0, x1, y1) at 1x."""
    import skia
    x0, y0, x1, y1 = box
    dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream(svg_text.encode()))
    surf = skia.Surface(x1 - x0, y1 - y0)
    with surf as c:
        c.clear(skia.ColorTRANSPARENT)
        c.translate(-x0, -y0)
        c.scale(SIZE[0] / galib.APP[0], SIZE[1] / galib.APP[1])
        if sc.frame:
            k, py = sc.frame
            c.translate(0, py)
            c.scale(k, k)
            c.translate(0, -py)
        dom.render(c)
    arr = np.ascontiguousarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType,
                                                                alphaType=skia.kUnpremul_AlphaType))
    return Image.fromarray(arr, "RGBA")


def frames_sprite(sc, mode, name, n, margin=24):
    texts = [mark_text(sc.build(mode, {name: i / n}), name) for i in range(n)]
    # the union of every frame's box (a frame may be empty, e.g. a falling leaf between falls in the still)
    bb = None
    for t in texts:
        b = sc.raster(t, ss=1, alpha=True).getchannel("A").getbbox()
        if b:
            bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
    box = (max(0, bb[0] - margin), max(0, bb[1] - margin), min(SIZE[0], bb[2] + margin), min(SIZE[1], bb[3] + margin))
    ims = [raster_box(sc, t, box) for t in texts]
    ub = None
    for im in ims:
        b = im.getchannel("A").getbbox()
        if b:
            ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
    w, h = box[2] - box[0], box[3] - box[1]
    warn = None
    if (ub[0] == 0 and box[0] > 0) or (ub[1] == 0 and box[1] > 0) or (ub[2] == w and box[2] < SIZE[0]) or \
            (ub[3] == h and box[3] < SIZE[1]):
        warn = f"{name}: frames touch their render box (margin {margin}); raise the margin"
    return [im.crop(ub) for im in ims], box[0] + ub[0], box[1] + ub[1], warn


def tint_rgba(spr, ink, a):
    t = np.array([int(ink[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    sm = np.asarray(spr).astype(np.float32)
    sm[..., :3] = sm[..., :3] * (1 - a) + t * a
    return Image.fromarray(np.clip(sm + 0.5, 0, 255).astype(np.uint8), "RGBA")


def visible_at_ends(spr, pts, cover):
    out = {}
    sa = np.asarray(spr)[..., 3] > 8
    ys, xs = np.nonzero(sa)
    for u, lab in ((0.0, "start"), (0.9999, "end")):
        px_ = pts[0][0] + (pts[1][0] - pts[0][0]) * u
        py_ = pts[0][1] + (pts[1][1] - pts[0][1]) * u
        X = np.round(xs + px_ - spr.size[0] / 2.0).astype(int)
        Y = np.round(ys + py_ - spr.size[1] / 2.0).astype(int)
        on = (X >= 0) & (X < SIZE[0]) & (Y >= 0) & (Y < SIZE[1])
        vis = on.copy()
        vis[on] = ~cover[Y[on], X[on]]
        out[lab] = int(vis.sum())
    return out


def export(peak, out_root=None, phases=("noon", "night")):
    sc = Scene(peak)
    M = sc.M
    renders = os.environ.get("GA_OUT") or galib.OUT
    out_root = out_root or os.path.join(REPO, "assets", "looks", "golden-age")
    d = os.path.join(out_root, peak)
    os.makedirs(d, exist_ok=True)
    jp = os.path.join(d, "layers.json")
    if os.path.exists(jp):
        os.remove(jp)
    trail = os.path.join(d, "trail.json")
    report = {"peak": peak, "frame": sc.frame, "loop": sc.loop, "phases": {}, "warnings": []}
    rows = np.arange(SIZE[1])[:, None]
    for hi, mode in enumerate(phases):
        svg = sc.build(mode)
        static, marks = galib.split_layers(svg)
        back = sc.raster(static)                                      # 2x supersampled, the stills' quality
        backa = np.asarray(back.convert("RGB"))
        A1 = np.asarray(sc.raster(static, ss=1), dtype=np.int16)
        ex = layers.LookExport(peak, "golden-age", mode)
        ex.add_layer("back", back, opaque=True)
        top = "back"
        names = []

        def add_cover(nm, msk):
            rgba = np.zeros(SIZE[::-1] + (4,), np.uint8)
            rgba[..., :3] = backa
            rgba[..., 3] = msk.astype(np.uint8) * 255
            ex.add_layer(nm, rgba)

        # ---- vehicles: sprite on a path, occluder layer(s), optional reflection
        late = []          # on-top movers (falling leaves): added after every other sprite
        for vn, V in sc.vehicles.items():
            if vn not in marks:
                report["warnings"].append(f"vehicle {vn}: no mark of that name in {mode}")
                continue
            fr = V.get("frames")
            if fr:
                # a mover that changes shape as it goes (a leaf turning over): its frames drawn at the still
                frs, fx, fy, warn = frames_sprite(sc, mode, vn, fr[0])
                if warn:
                    report["warnings"].append(warn)
                spr = frs
                bb = (fx, fy, fx + frs[0].size[0], fy + frs[0].size[1])
            else:
                T = sc.raster(mark_text(svg, vn), ss=1, alpha=True)
                bb = T.getchannel("A").getbbox()
                spr = T.crop(bb)
            cx_s, cy_s = (bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0
            ax_, ay_ = sc.cpx(*V["still"])
            off = (cx_s - ax_, cy_s - ay_)
            period = float(V.get("period", sc.loop))
            if "points" in V:
                pts = [[round(sc.cpx(*p)[0] + off[0], 2), round(sc.cpx(*p)[1] + off[1], 2)] for p in V["points"]]
                phase = float(V["phase"])
            else:
                p0, p1 = sc.cpx(*V["start"]), sc.cpx(*V["end"])
                pts = [[round(p0[0] + off[0], 2), round(p0[1] + off[1], 2)],
                       [round(p1[0] + off[0], 2), round(p1[1] + off[1], 2)]]
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                sx_, sy_ = sc.cpx(*V["still"])
                phase = round(((sx_ - p0[0]) * dx + (sy_ - p0[1]) * dy) / (dx * dx + dy * dy), 5)
            mo = {"type": "path", "points": pts, "period": period, "phase": phase}
            if fr:
                mo["fps"] = fr[1]
            if V.get("on_top"):
                late.append((vn, spr, mo, bb))
                continue
            spr0 = spr[0] if isinstance(spr, list) else spr
            svgp = sc.build(mode, probe={vn})
            P1 = np.asarray(sc.raster(only_mark(svgp, vn), ss=1), dtype=np.int16)
            band = np.asarray(sc.raster(mark_text(svgp, vn), ss=1, alpha=True))[..., 3] >= 250
            occl = np.abs(P1 - A1).sum(2) <= 6
            my = V.get("mirror_y")
            if my is not None:
                YW = sc.cpx(0, my)[1]
                front = band & ((rows >= YW) | occl)
                bandm = np.zeros_like(band)
                for r in range(SIZE[1]):
                    src = int(round(2 * YW - r - 1))
                    if 0 <= src < SIZE[1]:
                        bandm[r] = band[src]
                front_m = bandm & (occl | (rows < YW))
            else:
                front = band & occl
            add_cover(f"{vn}-front", front)
            ex.add_sprite(vn, spr, motion=mo, z=top, x=bb[0], y=bb[1])
            top = f"{vn}-front"
            names.append(f"{marks[vn][0]}:{vn}:path")
            cover = front
            if my is not None:
                ink, a = (M.mirror_tint(mode) if hasattr(M, "mirror_tint") else ("#000000", 0.0))
                sprm = tint_rgba(spr0.transpose(Image.FLIP_TOP_BOTTOM), ink, float(a))
                ptsm = [[p[0], round(2 * YW - p[1], 2)] for p in pts]
                add_cover(f"{vn}-mirror-front", front_m)
                ex.add_sprite(f"{vn}-mirror", sprm, motion=dict(mo, points=ptsm), z=top, x=bb[0],
                              y=int(round(2 * YW - bb[3])))
                top = f"{vn}-mirror-front"
                names.append(f"{marks[vn][0]}:{vn}-mirror:path")
                cover = front | front_m
                report.setdefault("vehicle_visible_px_at_seam", {}).setdefault(mode, {})[vn + "-mirror"] = \
                    visible_at_ends(sprm, ptsm, front_m)
            report.setdefault("vehicle_visible_px_at_seam", {}).setdefault(mode, {})[vn] = visible_at_ends(spr0, pts, cover)

        # ---- frame-animated marks
        for name, (n, fps) in sc.frames.items():
            if name not in marks:
                continue
            frs, fx, fy, warn = frames_sprite(sc, mode, name, n)
            if warn:
                report["warnings"].append(warn)
            ex.add_sprite(name, frs, motion={"type": "frames", "fps": fps, "period": n / fps}, z=top, x=fx, y=fy)
            names.append(f"{marks[name][0]}:{name}:frames x{n}")

        # ---- every other mark (cut to what it shows at rest)
        for i, (name, (group, txt)) in enumerate(marks.items()):
            if name in sc.frames or name in sc.vehicles:
                continue
            Ma = np.array(sc.raster(txt, ss=1, alpha=True))
            shown = np.abs(np.asarray(sc.raster(only_mark(svg, name), ss=1), dtype=np.int16) - A1).sum(2) > 6
            Ma[..., 3] = np.where(shown, Ma[..., 3], 0)
            b2 = Image.fromarray(Ma[..., 3]).getbbox()
            if b2 is None:
                continue
            sp = Image.fromarray(Ma, "RGBA").crop(b2)
            mo = dict(sc.motion.get(name) or EL.motion_for(name, group, sp, seed=hi * 100 + i))
            if mo["type"] == "twinkle" and not mo.get("cells") and not mo.get("points"):
                # a scene's twinkle without cells: take the cells export_looks finds, keep the scene's timing
                auto = EL.motion_for(name, group, sp, seed=hi * 100 + i)
                if auto.get("type") == "twinkle" and (auto.get("cells") or auto.get("points")):
                    mo = dict(auto, **{k: v for k, v in mo.items() if k in ("period", "min", "max")})
                else:
                    mo = {"type": "static"}
            ex.add_sprite(name, sp, motion=mo, z=top, x=b2[0], y=b2[1])
            names.append(f"{group}:{name}:{mo['type']}")
        for (vn, spr, mo, bb) in late:
            ex.add_sprite(vn, spr, motion=mo, z=top, x=bb[0], y=bb[1])
            names.append(f"{marks[vn][0]}:{vn}:path" + (f" x{len(spr)}" if isinstance(spr, list) else ""))
        if os.path.exists(trail):
            ex.set_route_from_trail(trail, slot="back")
        ex.set_loop(sc.loop)
        ex.write(d)
        rp = os.path.join(renders, f"{peak}-h{HOURS[mode]}-app.png")
        if os.path.exists(rp):
            a = np.asarray(Image.open(os.path.join(d, f"h{HOURS[mode]}.jpg")).convert("RGB"), dtype=np.int16)
            b = np.asarray(Image.open(rp).convert("RGB"), dtype=np.int16)
            report.setdefault("still_vs_render_mad", {})[mode] = round(float(np.abs(a - b).mean()), 2)
        report["phases"][mode] = names
        print(peak, mode, len(names), "sprites", file=sys.stderr)
    v = layers.validate(d, seam=True)
    report["validate"] = {k: v[k] for k in ("ok", "errors", "warnings", "bytes") if k in v}
    report["validate"]["seams"] = v.get("seams")
    return report


if __name__ == "__main__":
    args = sys.argv[1:]
    peak = args[0]
    out, ph = None, ("noon", "night")
    for k, v in zip(args[1:], args[2:]):
        if k == "--out":
            out = v
        elif k == "--phases":
            ph = tuple(v.split(","))
    print(json.dumps(export(peak, out, ph), indent=1))
