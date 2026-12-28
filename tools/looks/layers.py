#!/usr/bin/env python3
"""Layered, animated looks: exporter, validator and GIF preview for `summit-looks/2` (docs/looks-format.md).

Run with Pillow + numpy:  uv run --with pillow --with numpy python tools/looks/layers.py demo [out_dir]

    from layers import LookExport, validate, preview_gif
    ex = LookExport("fuji", "golden-age", "noon")                  # size (2560, 1640) = the 1280x820 frame @2x
    ex.add_layer("sky", back_rgb, opaque=True)                      # back layer: JPEG, full size
    ex.add_layer("near", near_rgba)                                 # cropped PNG with alpha (x, y kept)
    ex.add_sprite("cloud", cloud_rgba, motion={"type": "drift", "x": 0, "y": 180, "vx": 24, "period": 120}, z="sky")
    ex.set_route([[1630, 960, 0.0], [1440, 220, 1.0]], slot="sky")
    ex.write("assets/looks/golden-age/fuji"); print(validate("assets/looks/golden-age/fuji"))
    preview_gif("assets/looks/golden-age/fuji", "fuji.gif", seconds=9)

The motion maths here (`sprite_draws`, `phase_weights`) is the spec; the app's Swift (LayeredLook) mirrors it
line by line and its tests check the same sample values.
"""
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

FORMAT = "summit-looks/2"
SIZE = (2560, 1640)
STILL = (1280, 820)
PHASE_ALIASES = {"dawn": "h06.00", "noon": "h12.00", "dusk": "h18.00", "night": "h21.00"}
PHASE_RE = re.compile(r"^h(\d\d)\.(\d\d)$")
REQUIRED = ("h12.00", "h21.00")
MOTIONS = ("static", "drift", "bob", "breathe", "frames", "path", "twinkle")
BUDGET_BYTES = 6 * 1024 * 1024          # per peak per look, all phases, all files
DECODED_BYTES = 48 * 1024 * 1024        # per phase: sum of w*h*4 over layers and sprite frames
CROSSFADE_H = 1.5                       # same ring as summit-looks/1
ACCENT = (255, 107, 61, 255)


def phase_key(p):
    p = PHASE_ALIASES.get(p, p)
    if not PHASE_RE.match(p):
        raise ValueError(f"phase must be dawn/noon/dusk/night or hHH.MM, got {p!r}")
    return p


def phase_hour(key):
    m = PHASE_RE.match(key)
    return int(m[1]) + int(m[2]) / 60.0


# ---------------------------------------------------------------------------------------------- shared maths

def phase_weights(hours, h, fade=CROSSFADE_H):
    """[(index, weight)] of the phases to draw at in-game hour h (any real; taken mod 24).

    Same as summit-looks/1 (ImageLooks.blend / LookMaths.blend in Swift): phases sit on a 24 h ring sorted
    by hour; the phase in force is the last one whose hour is <= h (else the day's last); it holds until
    f = min(fade, span / 2) hours before the next phase, then crossfades into it with a smoothstep weight
    w = s * s * (3 - 2 s), s = clamp((h - (next - f)) / f, 0, 1). Returns [(a, 1 - w), (b, w)] or [(a, 1)]."""
    order = sorted(range(len(hours)), key=lambda i: hours[i])
    hs = [hours[i] for i in order]
    n = len(hs)
    if n < 2:
        return [(order[0], 1.0)] if n else []
    hh = h % 24.0
    i = n - 1
    for k, ph in enumerate(hs):
        if ph <= hh:
            i = k
    j = (i + 1) % n
    nxt = hs[j]
    if nxt <= hs[i]:
        nxt += 24.0
    if hh < hs[i]:
        hh += 24.0
    span = nxt - hs[i]
    f = min(fade, span / 2.0)
    s = max(0.0, min(1.0, (hh - (nxt - f)) / f))
    w = s * s * (3.0 - 2.0 * s)
    if w <= 0.0:
        return [(order[i], 1.0)]
    return [(order[i], 1.0 - w), (order[j], w)]


def frac(v):
    return v - math.floor(v)


def frame_index(m, n, t):
    """Frame of an n-frame sprite at time t: frames advance at m['fps'], cycling within the period."""
    if n <= 1:
        return 0
    p = float(m["period"])
    return int(math.floor(frac(t / p) * p * float(m["fps"]) + 1e-6)) % n


def path_point(pts, u):
    """Point at arc-length fraction u (0..1) of polyline pts; also returns the unit direction."""
    segs = []
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((a, b, L))
        total += L
    if total <= 0:
        return pts[0][0], pts[0][1], 1.0, 0.0
    s = u * total
    for a, b, L in segs:
        if s <= L or (a, b, L) == segs[-1]:
            f = 0.0 if L == 0 else min(1.0, s / L)
            return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, (b[0] - a[0]) / (L or 1), (b[1] - a[1]) / (L or 1)
        s -= L
    return pts[-1][0], pts[-1][1], 1.0, 0.0


def sprite_draws(sp, t):
    """Where and how a sprite is drawn at time t (seconds): list of draws
    {frame, x, y, w, h, alpha, src?}; x, y = top-left in canvas px (floats), w, h = drawn size,
    src = (sx, sy, sw, sh) sub-rect of the frame (twinkle cells). Same maths as the Swift side."""
    m = sp.get("motion") or {"type": "static"}
    kind = m.get("type", "static")
    fi = frame_index(m, len(sp["frames"]), t)
    w, h = float(sp["w"]), float(sp["h"])
    x0, y0 = float(sp["x"]), float(sp["y"])
    a0 = float(sp.get("alpha", 1.0))
    P = float(m.get("period", 1.0))
    ph = float(m.get("phase", 0.0))
    u = frac(t / P + ph)
    two_pi = 2.0 * math.pi
    out = []
    if kind in ("static", "frames"):
        out.append(dict(frame=fi, x=x0, y=y0, w=w, h=h, alpha=a0))
    elif kind == "drift":
        # moves (vx, vy) px/s and wraps every period: span = v * period; a copy one span behind fills the gap.
        sx, sy = float(m.get("vx", 0)) * P, float(m.get("vy", 0)) * P
        x, y = x0 + u * sx, y0 + u * sy
        out.append(dict(frame=fi, x=x, y=y, w=w, h=h, alpha=a0))
        out.append(dict(frame=fi, x=x - sx, y=y - sy, w=w, h=h, alpha=a0))
    elif kind == "bob":
        s = math.sin(two_pi * u)
        out.append(dict(frame=fi, x=x0 + float(m.get("ax", 0)) * s, y=y0 + float(m.get("ay", 0)) * s,
                        w=w, h=h, alpha=a0))
    elif kind == "breathe":
        k = 1.0 + float(m.get("amp", 0.03)) * math.sin(two_pi * u)
        axf, ayf = m.get("anchor", [0.5, 1.0])
        ax, ay = x0 + axf * w, y0 + ayf * h
        out.append(dict(frame=fi, x=ax - axf * w * k, y=ay - ayf * h * k, w=w * k, h=h * k, alpha=a0))
    elif kind == "path":
        px, py, _, _ = path_point(m["points"], u)
        out.append(dict(frame=fi, x=px - w / 2.0, y=py - h / 2.0, w=w, h=h, alpha=a0))
    elif kind == "twinkle":
        lo, hi = float(m.get("min", 0.15)), float(m.get("max", 1.0))

        def amp(p):
            return lo + (hi - lo) * (0.5 - 0.5 * math.cos(two_pi * frac(t / P + p)))
        for c in m.get("cells", []):
            cx, cy, cw, chh, p = c
            out.append(dict(frame=fi, x=x0 + cx, y=y0 + cy, w=float(cw), h=float(chh), alpha=a0 * amp(p),
                            src=(cx, cy, cw, chh)))
        for c in m.get("points", []):
            px, py, p = c
            out.append(dict(frame=fi, x=px - w / 2.0, y=py - h / 2.0, w=w, h=h, alpha=a0 * amp(p)))
    else:
        raise ValueError(f"unknown motion {kind}")
    return out


# ---------------------------------------------------------------------------------------------- export

def _to_image(img, opaque):
    if isinstance(img, Image.Image):
        im = img
    else:
        a = np.asarray(img)
        if a.dtype != np.uint8:
            a = np.clip(a * (255.0 if a.max() <= 1.0 else 1.0), 0, 255).astype(np.uint8)
        im = Image.fromarray(a)
    im = im.convert("RGB" if opaque else "RGBA")
    return im


class LookExport:
    def __init__(self, peak, look, phase, size=SIZE):
        if tuple(size) != SIZE:
            raise ValueError(f"summit-looks/2 is {SIZE[0]}x{SIZE[1]} (the 1280x820 app frame @2x)")
        self.peak, self.look, self.phase = peak, look, phase_key(phase)
        self.size = tuple(size)
        self.layers = []    # dicts: name, image, x, y, opaque
        self.sprites = []   # dicts: name, frames [Image], x, y, motion, z, alpha
        self.route = None
        self.loop = None

    def add_layer(self, name, img, opaque=False):
        im = _to_image(img, opaque)
        if opaque:
            if im.size != self.size:
                raise ValueError(f"opaque layer {name} must be {self.size}")
            self.layers.append(dict(name=name, image=im, x=0, y=0, opaque=True))
            return self
        if im.size != self.size:
            raise ValueError(f"layer {name} must be given at full size {self.size} (it is auto-cropped)")
        bb = im.getchannel("A").getbbox()
        if bb is None:
            raise ValueError(f"layer {name} is fully transparent")
        self.layers.append(dict(name=name, image=im.crop(bb), x=bb[0], y=bb[1], opaque=False))
        return self

    def add_sprite(self, name, image_or_frames, motion=None, z=None, x=None, y=None, alpha=1.0):
        """A moving item. image_or_frames: one sprite image (RGBA, cropped to itself) or a list of equal-size
        frames. motion: {"type": drift|bob|breathe|frames|path|twinkle|static, "period": s, ...} plus "x", "y"
        (top-left in canvas px; or pass x=, y=). z: the layer it is drawn above (default: the last layer)."""
        frames = image_or_frames if isinstance(image_or_frames, (list, tuple)) else [image_or_frames]
        frames = [_to_image(f, False) for f in frames]
        if len({f.size for f in frames}) != 1:
            raise ValueError(f"sprite {name}: frames differ in size")
        m = dict(motion or {"type": "static"})
        sx = x if x is not None else m.pop("x", 0)
        sy = y if y is not None else m.pop("y", 0)
        m.pop("x", None); m.pop("y", None)
        m.setdefault("type", "static")
        if m["type"] != "static":
            m.setdefault("period", 1.0)
        if len(frames) > 1:
            m.setdefault("fps", len(frames) / float(m.get("period", 1.0)))
            m.setdefault("period", len(frames) / float(m["fps"]))
        zz = z if z is not None else (self.layers[-1]["name"] if self.layers else None)
        self.sprites.append(dict(name=name, frames=frames, x=float(sx), y=float(sy), motion=m, z=zz,
                                 alpha=float(alpha)))
        return self

    def add_sprites(self, specs, z=None):
        """Adds a list of sprite specs from the motion kit (motion_kit.py: stars_from_sky, windows_twinkle,
        water_glints, bird_flock, cloud_drift, summit_plume), each {name, image_or_frames, motion[, alpha]},
        all above layer z (default: the last layer)."""
        for s in specs:
            self.add_sprite(s["name"], s["image_or_frames"], motion=s.get("motion"), z=z, alpha=s.get("alpha", 1.0))
        return self

    def set_route(self, points, slot):
        """points: [[x, y], ...] or [[x, y, t], ...] in canvas px (2560x1640); t = route progress 0..1
        (arc-length fractions when omitted). slot: the layer the route and hiker are drawn above."""
        pts = [list(map(float, p)) for p in points]
        if len(pts[0]) == 2:
            d = [0.0]
            for a, b in zip(pts, pts[1:]):
                d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
            pts = [[p[0], p[1], d[i] / (d[-1] or 1)] for i, p in enumerate(pts)]
        self.route = dict(slot=slot, points=[[round(p[0], 1), round(p[1], 1), round(p[2], 4)] for p in pts])
        return self

    def set_route_from_trail(self, path, slot):
        """The route from a method's 1280x820 trail export (`summit-trail/1`, e.g. terrain's
        <peak>-trail.json or a v1 look's trail.json), scaled x2 to the canvas."""
        with open(path) as fh:
            pts = json.load(fh)["points"]
        return self.set_route([[p[0] * 2, p[1] * 2, p[2]] for p in pts if len(p) >= 3], slot)

    def set_loop(self, seconds):
        self.loop = float(seconds)
        return self

    def _auto_loop(self):
        periods = [float(s["motion"]["period"]) for s in self.sprites if s["motion"]["type"] != "static"]
        if not periods:
            return 9.0
        L = max(periods)
        for k in range(1, 200):   # smallest multiple of the longest period that every period divides
            c = L * k
            if all(abs(c / p - round(c / p)) < 1e-6 for p in periods):
                return round(c, 6)
        raise ValueError("periods have no common loop under 200x the longest; set_loop() explicitly")

    def write(self, dir):
        """Writes this phase into the peak folder `dir` (assets/looks/<look>/<peak>): layers and sprites under
        <phase>/, the merged layers.json, the flattened t=0 still <phase>.jpg (1280x820, the summit-looks/1 still
        the gallery, UI ink sampling and older builds use), and ../look.json when missing."""
        if not self.layers or not self.layers[0]["opaque"]:
            raise ValueError("the first (back) layer must be opaque")
        os.makedirs(os.path.join(dir, self.phase), exist_ok=True)
        pdir = os.path.join(dir, self.phase)
        for f in os.listdir(pdir):   # replace this phase's files
            os.remove(os.path.join(pdir, f))
        names = set()
        jl = []
        for L in self.layers:
            if L["name"] in names:
                raise ValueError(f"duplicate name {L['name']}")
            names.add(L["name"])
            if L["opaque"]:
                fn = f"{self.phase}/{L['name']}.jpg"
                L["image"].save(os.path.join(dir, fn), quality=88, subsampling=0, optimize=True)
            else:
                fn = f"{self.phase}/{L['name']}.png"
                L["image"].save(os.path.join(dir, fn), optimize=True)
            w, h = L["image"].size
            jl.append(dict(name=L["name"], file=fn, x=L["x"], y=L["y"], w=w, h=h))
        js = []
        for S in self.sprites:
            if S["name"] in names:
                raise ValueError(f"duplicate name {S['name']}")
            names.add(S["name"])
            files = []
            for i, f in enumerate(S["frames"]):
                fn = f"{self.phase}/{S['name']}.png" if len(S["frames"]) == 1 else f"{self.phase}/{S['name']}-{i:02d}.png"
                f.save(os.path.join(dir, fn), optimize=True)
                files.append(fn)
            w, h = S["frames"][0].size
            d = dict(name=S["name"], z=S["z"], frames=files, x=round(S["x"], 2), y=round(S["y"], 2), w=w, h=h,
                     motion=S["motion"])
            if S["alpha"] != 1.0:
                d["alpha"] = S["alpha"]
            js.append(d)
        jp = os.path.join(dir, "layers.json")
        doc = {"format": FORMAT, "size": list(self.size), "phases": {}}
        if os.path.exists(jp):
            with open(jp) as fh:
                old = json.load(fh)
            if old.get("format") == FORMAT:
                doc = old
        doc["peak"] = self.peak
        doc["look"] = self.look
        doc["phases"][self.phase] = dict(loop=self.loop or self._auto_loop(), layers=jl, sprites=js)
        doc["phases"] = dict(sorted(doc["phases"].items()))
        if self.route is not None:
            doc["route"] = self.route
        with open(jp, "w") as fh:
            json.dump(doc, fh, indent=1)
            fh.write("\n")
        still = compose(dir, self.phase, 0.0, scale=STILL[0] / SIZE[0], route=False).convert("RGB")
        still.save(os.path.join(dir, f"{self.phase}.jpg"), quality=89, subsampling=0)
        lj = os.path.join(os.path.dirname(os.path.abspath(dir)), "look.json")
        if not os.path.exists(lj):
            with open(lj, "w") as fh:
                json.dump({"format": FORMAT, "id": self.look, "name": self.look.replace("-", " ").capitalize(),
                           "frame": "app-1280x820", "projection": False, "order": 60.0}, fh, indent=2)
                fh.write("\n")
        return dir


# ---------------------------------------------------------------------------------------------- compose

_cache = {}


def _load(path, scale):
    key = (path, os.path.getmtime(path), scale)
    if key not in _cache:
        im = Image.open(path).convert("RGBA")
        if scale != 1.0:
            w, h = im.size
            im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
        _cache[key] = im
    return _cache[key]


TITLE_BAND = (120.0, 330.0)


def clear_title_y(y, h):
    """The y a drifting sprite (height h) moves to so it keeps out of the app's poster title band (canvas y
    120-330, top left): unchanged when it misses the band, else just below it, or just above when that is the
    smaller move and fits. Same as LayeredLook.clearTitleY in Swift."""
    top, bottom = TITLE_BAND
    if not (y < bottom and y + h > top):
        return y
    down, up = bottom - y, y + h - top
    return top - h if (up < down and top - h >= 0) else bottom


def clearing_title(doc):
    """The doc with every drifting sprite (drift with vx) out of the title band, unless the doc says
    `"cloudsClearTitle": false` (the app does the same on load, so the flattened still matches the app)."""
    if doc.get("cloudsClearTitle") is False:
        return doc
    for ph in doc.get("phases", {}).values():
        for sp in ph.get("sprites") or []:
            m = sp.get("motion") or {}
            if m.get("type") == "drift" and float(m.get("vx", 0) or 0) != 0:
                sp["y"] = clear_title_y(float(sp["y"]), float(sp["h"]))
    return doc


def load(dir):
    with open(os.path.join(dir, "layers.json")) as fh:
        return clearing_title(json.load(fh))


def default_route_slot(layers):
    """The layer the app draws its own route above when layers.json has no `route` (the look's v1
    trail.json, else the app projection): the layer just before the nearest (last) one; the back layer when a
    phase has one layer. Same as LayeredLook.defaultSlot in Swift."""
    if not layers:
        return None
    return layers[-2]["name"] if len(layers) >= 2 else layers[-1]["name"]


def draw_order(ph, route, fallback_route=False):
    """Back-to-front list of ("layer", L) / ("route", R) / ("sprite", S): after each layer comes the route if
    its slot is that layer, then the sprites whose z is that layer (file order; so clouds above the slot pass
    in front of the route). With fallback_route and no route, the ("route", None) item sits at
    default_route_slot."""
    out = []
    slot = route.get("slot") if route else (default_route_slot(ph["layers"]) if fallback_route else None)
    for L in ph["layers"]:
        out.append(("layer", L))
        if slot is not None and slot == L["name"]:
            out.append(("route", route))
        out += [("sprite", S) for S in ph.get("sprites", []) if S["z"] == L["name"]]
    return out


def _paste(canvas, im, x, y, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(round(v * alpha))))
    W, H = canvas.size
    x, y = int(round(x)), int(round(y))
    l, t = max(0, x), max(0, y)
    r, b = min(W, x + im.size[0]), min(H, y + im.size[1])
    if r <= l or b <= t:
        return
    canvas.alpha_composite(im.crop((l - x, t - y, r - x, b - y)), (l, t))


def compose(dir, phase, t, scale=0.5, route=True, progress=0.4, doc=None):
    """The frame the app shows at time t of a phase, at `scale` of the 2560x1640 canvas. Sprites land on
    round(x * scale) (the app draws sub-pixel; positions agree within half a preview pixel)."""
    doc = doc or load(dir)
    ph = doc["phases"][phase_key(phase)]
    W, H = round(SIZE[0] * scale), round(SIZE[1] * scale)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    rt = doc.get("route") if route else None
    tj = os.path.join(dir, "trail.json")
    if route and rt is None and os.path.isfile(tj):
        # As the app: no route of its own -> the v1 trail.json at the default slot (preview ignores its mask).
        with open(tj) as fh:
            pts = [[p[0] * 2, p[1] * 2, p[2]] for p in json.load(fh)["points"] if len(p) >= 3]
        if len(pts) > 1:
            rt = dict(slot=default_route_slot(ph["layers"]), points=pts)
    for kind, it in draw_order(ph, rt):
        if kind == "layer":
            _paste(canvas, _load(os.path.join(dir, it["file"]), scale), it["x"] * scale, it["y"] * scale)
        elif kind == "sprite":
            for d in sprite_draws(it, t):
                src = _load(os.path.join(dir, it["frames"][d["frame"]]), 1.0)
                if "src" in d:
                    sx, sy, sw, sh = d["src"]
                    src = src.crop((sx, sy, sx + sw, sy + sh))
                w, h = max(1, round(d["w"] * scale)), max(1, round(d["h"] * scale))
                im = src.resize((w, h), Image.LANCZOS) if (w, h) != src.size else src
                _paste(canvas, im, d["x"] * scale, d["y"] * scale, d["alpha"])
        else:
            pts = [(p[0] * scale, p[1] * scale) for p in it["points"]]
            dr = ImageDraw.Draw(canvas)
            if len(pts) > 1:
                dr.line(pts, fill=ACCENT, width=max(1, round(4 * scale)))
            hx, hy = _route_at(it["points"], progress)
            r = 7 * scale
            dr.ellipse((hx * scale - r, hy * scale - r, hx * scale + r, hy * scale + r), fill=ACCENT)
    return canvas


def _route_at(pts, p):
    for a, b in zip(pts, pts[1:]):
        if a[2] <= p <= b[2]:
            f = 0 if b[2] == a[2] else (p - a[2]) / (b[2] - a[2])
            return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
    return pts[-1][0], pts[-1][1]


def preview_gif(dir, out, seconds=9.0, fps=11, phase="h12.00", scale=0.5, route=True):
    """Writes a GIF of exactly what the app plays (90 ms frames at fps 11: GIF delays are whole centiseconds).
    Returns {"frames", "delay_ms", "steps": [changed px per step], "seam": last->first changed px}."""
    delay = int(round(100.0 / fps)) * 10
    n = max(2, int(round(seconds * 1000.0 / delay)))
    doc = load(dir)
    frames = [compose(dir, phase, i * delay / 1000.0, scale, route, doc=doc).convert("RGB") for i in range(n)]
    arr = [np.asarray(f, dtype=np.int16) for f in frames]
    steps = [int((np.abs(arr[i + 1] - arr[i]).sum(axis=2) > 0).sum()) for i in range(n - 1)]
    seam = int((np.abs(arr[0] - arr[-1]).sum(axis=2) > 0).sum())
    pal0 = frames[0].quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = [pal0] + [f.quantize(palette=pal0, dither=Image.NONE) for f in frames[1:]]   # one palette: small GIFs
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=delay, loop=0, optimize=False, disposal=1)
    return dict(frames=n, delay_ms=delay, steps_median=int(np.median(steps)), steps_max=max(steps), seam=seam)


# ---------------------------------------------------------------------------------------------- validate

def validate(dir, seam=False):
    """Checks layers.json and files. Returns {"ok", "errors", "warnings", "bytes", "decoded"}."""
    E, Wn = [], []
    try:
        doc = load(dir)
    except Exception as e:  # noqa: BLE001
        return dict(ok=False, errors=[f"layers.json: {e}"], warnings=[])
    if doc.get("format") != FORMAT:
        E.append(f"format must be {FORMAT}")
    if doc.get("size") != list(SIZE):
        E.append(f"size must be {list(SIZE)}")
    phases = doc.get("phases") or {}
    for r in REQUIRED:
        if r not in phases:
            E.append(f"missing required phase {r}")
    decoded = {}
    for key, ph in phases.items():
        if not PHASE_RE.match(key):
            E.append(f"bad phase key {key}")
            continue
        loop = float(ph.get("loop", 0))
        if loop <= 0:
            E.append(f"{key}: loop must be > 0")
        layers = ph.get("layers") or []
        if not layers:
            E.append(f"{key}: no layers")
            continue
        names = [L.get("name") for L in layers]
        if len(set(names)) != len(names):
            E.append(f"{key}: duplicate layer names")
        dec = 0
        for i, L in enumerate(layers):
            fp = os.path.join(dir, L.get("file", ""))
            if not os.path.isfile(fp):
                E.append(f"{key}/{L.get('name')}: missing file {L.get('file')}")
                continue
            if i == 0 and not (L["file"].endswith(".jpg") and (L["x"], L["y"], L["w"], L["h"]) == (0, 0) + SIZE):
                E.append(f"{key}: back layer must be a full-size .jpg at 0,0")
            if i > 0 and not L["file"].endswith(".png"):
                E.append(f"{key}/{L['name']}: layers above the back are .png with alpha")
            with Image.open(fp) as im:
                if im.size != (L["w"], L["h"]):
                    E.append(f"{key}/{L['name']}: file is {im.size}, json says {L['w']}x{L['h']}")
                if i > 0 and im.mode not in ("RGBA", "LA", "P"):
                    E.append(f"{key}/{L['name']}: no alpha ({im.mode})")
            if L["x"] < 0 or L["y"] < 0 or L["x"] + L["w"] > SIZE[0] or L["y"] + L["h"] > SIZE[1]:
                E.append(f"{key}/{L['name']}: outside the canvas")
            dec += L["w"] * L["h"] * 4
        for S in ph.get("sprites", []):
            nm = f"{key}/{S.get('name')}"
            if S.get("z") not in names:
                E.append(f"{nm}: z {S.get('z')!r} is not a layer of the phase")
            fr = S.get("frames") or []
            if not fr:
                E.append(f"{nm}: no frames")
            for f in fr:
                fp = os.path.join(dir, f)
                if not os.path.isfile(fp):
                    E.append(f"{nm}: missing {f}")
                    continue
                with Image.open(fp) as im:
                    if im.size != (S["w"], S["h"]):
                        E.append(f"{nm}: {f} is {im.size}, json says {S['w']}x{S['h']}")
                dec += S["w"] * S["h"] * 4
            m = S.get("motion") or {}
            kind = m.get("type", "static")
            if kind not in MOTIONS:
                E.append(f"{nm}: unknown motion {kind}")
                continue
            if kind != "static" or len(fr) > 1:
                P = float(m.get("period", 0))
                if P <= 0:
                    E.append(f"{nm}: period must be > 0")
                    continue
                if loop > 0 and abs(loop / P - round(loop / P)) > 1e-6:
                    E.append(f"{nm}: period {P} does not divide the phase loop {loop}")
                if len(fr) > 1:
                    k = P * float(m.get("fps", 0))
                    if abs(k - round(k)) > 1e-6 or round(k) % len(fr) != 0 or round(k) == 0:
                        E.append(f"{nm}: period x fps = {k} must be a whole multiple of the {len(fr)} frames")
            if kind == "frames" and len(fr) < 2:
                E.append(f"{nm}: frames motion needs >= 2 frames")
            if kind == "path":
                pts = m.get("points") or []
                if len(pts) < 2:
                    E.append(f"{nm}: path needs >= 2 points")
                elif not m.get("closed") and pts[0] != pts[-1]:
                    w, h = S["w"], S["h"]
                    def off(p):
                        return p[0] + w / 2 < 0 or p[0] - w / 2 > SIZE[0] or p[1] + h / 2 < 0 or p[1] - h / 2 > SIZE[1]
                    if not (off(pts[0]) and off(pts[-1])):
                        Wn.append(f"{nm}: open path whose ends are on screen jumps at the loop seam")
            if kind == "twinkle":
                for c in m.get("cells", []) + m.get("points", []):
                    if not 0 <= c[-1] < 1:
                        E.append(f"{nm}: twinkle phase {c[-1]} outside [0, 1)")
                for c in m.get("cells", []):
                    if c[0] < 0 or c[1] < 0 or c[0] + c[2] > S["w"] or c[1] + c[3] > S["h"]:
                        E.append(f"{nm}: cell {c} outside the sprite")
            if kind == "drift" and not (m.get("vx") or m.get("vy")):
                E.append(f"{nm}: drift needs vx or vy")
        decoded[key] = dec
        if dec > DECODED_BYTES:
            E.append(f"{key}: decoded {dec / 2**20:.1f} MB > {DECODED_BYTES / 2**20:.0f} MB")
        if not os.path.isfile(os.path.join(dir, f"{key}.jpg")):
            Wn.append(f"{key}: no flattened still {key}.jpg (write() makes it)")
    route = doc.get("route")
    if route:
        for key, ph in phases.items():
            if route.get("slot") not in [L["name"] for L in ph.get("layers", [])]:
                E.append(f"route slot {route.get('slot')!r} is not a layer of {key}")
        ts = [p[2] for p in route.get("points", [])]
        if len(ts) < 2 or ts != sorted(ts) or ts[0] < 0 or ts[-1] > 1:
            E.append("route points need >= 2 [x, y, t] with t ascending in 0..1")
    total = 0
    for base, _, files in os.walk(dir):
        for f in files:
            total += os.path.getsize(os.path.join(base, f))
    if total > BUDGET_BYTES:
        E.append(f"peak folder {total / 2**20:.2f} MB > budget {BUDGET_BYTES / 2**20:.0f} MB")
    res = dict(ok=not E, errors=E, warnings=Wn, bytes=total, decoded=decoded)
    if seam and not E:
        res["seams"] = {}
        for key, ph in phases.items():
            delay = 0.09
            n = int(round(float(ph["loop"]) / delay))
            if abs(n * delay - float(ph["loop"])) > 1e-6:
                Wn.append(f"{key}: loop {ph['loop']} s is not a whole number of 90 ms GIF frames")
            ts = [i * float(ph["loop"]) / n for i in range(n)] + [float(ph["loop"])]
            arr = [np.asarray(compose(dir, key, t, 0.125, False, doc=doc).convert("RGB"), dtype=np.int16) for t in ts]
            steps = [int((np.abs(arr[i + 1] - arr[i]).sum(axis=2) > 8).sum()) for i in range(n - 1)]
            seam_px = int((np.abs(arr[-2] - arr[0]).sum(axis=2) > 8).sum())
            wrap = int((np.abs(arr[-1] - arr[0]).sum(axis=2) > 8).sum())
            res["seams"][key] = dict(step_max=max(steps) if steps else 0, seam=seam_px, loop_vs_zero=wrap)
            if wrap:
                E.append(f"{key}: frame at t=loop differs from t=0 ({wrap} px)")
            if steps and seam_px > max(steps) * 1.25 + 4:
                E.append(f"{key}: seam step {seam_px} px > ordinary steps (max {max(steps)})")
        res["ok"] = not E
    return res


def validate_all(root, seam=False):
    """validate() every summit-looks/2 peak folder (one holding layers.json) under root (e.g. assets/looks).
    Returns [{"dir", "result"}] sorted by path. CLI: layers.py validate-all assets/looks [--seam]."""
    out = []
    for base, dirs, files in os.walk(root):
        dirs.sort()
        if "layers.json" in files:
            out.append(dict(dir=base, result=validate(base, seam=seam)))
    return sorted(out, key=lambda d: d["dir"])


# ---------------------------------------------------------------------------------------------- demo

def _cloud(w, h, light, shade, seed=0):
    """A hard-edged poster cloud: union of ellipses, a flat foot, a shaded lower band."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    foot = h * 0.86
    n = 6
    for i in range(n):
        cx = w * (0.14 + 0.72 * i / (n - 1)) + rng.uniform(-8, 8)
        r = h * (0.22 + 0.2 * math.sin(math.pi * (i + 0.5) / n)) * rng.uniform(0.85, 1.05)
        d.ellipse((cx - r * 1.25, foot - 2 * r, cx + r * 1.25, foot), fill=shade)
    for i in range(n):
        cx = w * (0.14 + 0.72 * i / (n - 1)) + rng.uniform(-8, 8)
        r = h * (0.22 + 0.2 * math.sin(math.pi * (i + 0.5) / n)) * rng.uniform(0.85, 1.05)
        d.ellipse((cx - r * 1.2 - 6, foot - 2 * r - 6, cx + r * 1.2 - 14, foot - 18), fill=light)
    d.rectangle((0, foot, w, h), fill=(0, 0, 0, 0))
    return im.crop(im.getchannel("A").getbbox())


def _star(r=3):
    im = Image.new("RGBA", (2 * r + 2, 2 * r + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = r + 1
    d.polygon([(c, 0), (c + 1, c - 1), (2 * c, c), (c + 1, c + 1), (c, 2 * c), (c - 1, c + 1), (0, c), (c - 1, c - 1)],
              fill=(255, 246, 214, 255))
    return im


def demo(root):
    """Splits golden-age Fuji (noon + night stills) into a back layer + a near layer and adds motion with the
    motion kit: two cloud belts drifting across and wrapping, a breathing summit snow plume and a flock of birds
    at noon; stars in open sky (none over land or by the moon), a few flickering town lights and glints on the
    lake under the moon at night. Writes <root>/demo-motion/fuji."""
    import motion_kit as mk
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(os.path.dirname(here))
    src = os.path.join(repo, "assets", "looks", "golden-age", "fuji")
    out = os.path.join(root, "demo-motion", "fuji")
    os.makedirs(out, exist_ok=True)
    for phase, light, shade in (("noon", (250, 244, 226, 255), (214, 222, 230, 255)),
                                ("night", (120, 134, 170, 255), (84, 96, 136, 255))):
        key = PHASE_ALIASES[phase]
        still = Image.open(os.path.join(src, f"{key}.jpg")).convert("RGB").resize(SIZE, Image.LANCZOS)
        a = np.asarray(still)
        near = np.zeros(a.shape[:2] + (4,), np.uint8)
        y0 = int(SIZE[1] * 0.80)
        near[y0:, :, :3] = a[y0:]
        near[y0:, :, 3] = 255
        ex = LookExport("fuji", "demo-motion", phase)
        ex.add_layer("back", still, opaque=True)
        ex.add_layer("near", near)
        if phase == "night":
            ex.add_sprites(mk.stars_from_sky(still, mk.sky_mask(still), n=70, seed=3, moon=(2100, 220, 84)), z="back")
        ex.add_sprites(mk.cloud_drift(mk.poster_cloud(520, 150, light, shade, 1), y=170, period=72, start=0.1,
                                      name="cloud-high"), z="back")
        ex.add_sprites(mk.cloud_drift(mk.poster_cloud(760, 190, light, shade, 2), y=760, period=144, start=0.55,
                                      alpha=0.95, name="cloud-low"), z="back")
        if phase == "noon":
            ex.add_sprites(mk.summit_plume((1446, 214), length=170, color=(246, 247, 250), seed=4), z="back")
            ex.add_sprites(mk.bird_flock([(-90, 560), (900, 470), (1700, 500), (2680, 430)], n=4, period=36,
                                         color=(52, 50, 62), seed=2), z="back")
        else:
            lights = _warm_points(a, 1030, 1160)
            ex.add_sprites(mk.windows_twinkle(lights, color=(255, 205, 120), size=4, seed=1), z="back")
            ex.add_sprites(mk.water_glints(still, _water_band(a, 1150, 1310, x1=2070), seed=5, along=(1830, 2070)),
                           z="back")
        ex.set_route_from_trail(os.path.join(src, "trail.json"), slot="back")
        ex.set_loop(144)
        ex.write(out)
    demo_fallback(root)
    return out


def demo_fallback(root, peak="matterhorn"):
    """A layered peak with NO `route` (demo-motion/<peak>): back + near layers cut from the golden-age stills,
    one drifting cloud, and the v1 trail.json + trail-mask.png copied in, so the app shows its route fallback
    (the v1 trail at the default slot, hidden by the near layer)."""
    import shutil
    import motion_kit as mk
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(os.path.dirname(os.path.dirname(here)), "assets", "looks", "golden-age", peak)
    out = os.path.join(root, "demo-motion", peak)
    os.makedirs(out, exist_ok=True)
    for phase, light, shade in (("noon", (250, 244, 226, 255), (214, 222, 230, 255)),
                                ("night", (120, 134, 170, 255), (84, 96, 136, 255))):
        key = PHASE_ALIASES[phase]
        still = Image.open(os.path.join(src, f"{key}.jpg")).convert("RGB").resize(SIZE, Image.LANCZOS)
        a = np.asarray(still)
        near = np.zeros(a.shape[:2] + (4,), np.uint8)
        y0 = int(SIZE[1] * 0.86)
        near[y0:, :, :3] = a[y0:]
        near[y0:, :, 3] = 255
        ex = LookExport(peak, "demo-motion", phase)
        ex.add_layer("back", still, opaque=True)
        ex.add_layer("near", near)
        ex.add_sprites(mk.cloud_drift(mk.poster_cloud(560, 150, light, shade, 5), y=260, period=72, start=0.3),
                       z="back")
        ex.set_loop(72)
        ex.write(out)
    for f in ("trail.json", "trail-mask.png"):
        shutil.copyfile(os.path.join(src, f), os.path.join(out, f))
    return out


def _warm_points(a, ya, yb):
    """Centres of the lit (warm, bright) windows the art drew between rows ya..yb: one point per 4x4 block."""
    r, g, b = (a[ya:yb, :, i].astype(int) for i in range(3))
    m = (r > 170) & (g > 120) & (b < 150) & (r - b > 60)
    ys, xs = np.nonzero(m)
    seen = {}
    for y, x in zip(ys, xs):
        seen.setdefault((y // 4, x // 4), (x, y + ya))
    return [(float(x // 4 * 4 + 2), float(y // 4 * 4 + 2)) for (x, y) in seen.values()]


def _water_band(a, ya, yb, x1):
    """Lake pixels between rows ya..yb left of x1: close to the row's median colour (skips boats, torii, tree)."""
    m = np.zeros(a.shape[:2], bool)
    for y in range(ya, yb):
        row = a[y, :x1].astype(int)
        med = np.median(row, axis=0)
        m[y, :x1] = np.abs(row - med).sum(axis=1) < 18
    return m


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "demo":
        here = os.path.dirname(os.path.abspath(__file__))
        root = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(here)), "assets", "looks")
        out = demo(root)
        r = validate(out, seam=True)
        print(json.dumps(r, indent=1))
        for ph in ("h12.00", "h21.00"):
            g = os.path.join(sys.argv[3] if len(sys.argv) > 3 else os.environ.get("TMPDIR", "/tmp"), f"demo-fuji-{ph}.gif")
            print(g, preview_gif(out, g, seconds=9, phase=ph, scale=0.5))
        sys.exit(0 if r["ok"] else 1)
    elif len(sys.argv) >= 3 and sys.argv[1] == "validate-all":
        bad = 0
        n = 0
        for d in validate_all(sys.argv[2], seam="--seam" in sys.argv):
            n += 1
            r = d["result"]
            print(("ok   " if r["ok"] else "FAIL ") + d["dir"])
            for e in r["errors"]:
                print(f"     error: {d['dir']}/layers.json: {e}")
            for w in r["warnings"]:
                print(f"     warning: {w}")
            bad += not r["ok"]
        print(f"{n} layered peak folders, {bad} failing")
        sys.exit(1 if bad else 0)
    elif len(sys.argv) >= 3 and sys.argv[1] == "validate":
        r = validate(sys.argv[2], seam="--seam" in sys.argv)
        print(json.dumps(r, indent=1))
        sys.exit(0 if r["ok"] else 1)
    elif len(sys.argv) >= 4 and sys.argv[1] == "gif":
        print(preview_gif(sys.argv[2], sys.argv[3], phase=sys.argv[4] if len(sys.argv) > 4 else "h12.00"))
    else:
        sys.exit(__doc__)
