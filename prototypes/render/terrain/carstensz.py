"""Carstensz Pyramid (Puncak Jaya, 4,884 m) from the Lakes Valley base camp (4,241 m), looking SSW.

Papua, 4 deg south: no seasons, wet all year. The north face is a near-vertical wall of pale grey-white Miocene
limestone 500-600 m high, 1.3 km away, fluted into ribs and gullies, streaked black by water and rust-stained,
topped by a serrated crest of fins and notches (notes, ref-2/ref-4); almost no snow left (a dusting on ledges at
most). Valley floor: olive tussock grass with straw tips, grey limestone slabs and blocks, milky turquoise tarns.
Base camp: orange/yellow/green dome tents, a mess tent, a red-white Indonesian flag, a helicopter pad (culture
notes [V]: expedition tents, tarns, helicopter). Late-morning mist wraps the crest. No trees, no big animals.
"""
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import kit, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "carstensz"
SUN = "left"                  # morning sun from the east-north-east rakes across the north face from the left

FRAME = dict(fov=64.0, exag=1.0, summit_x=0.62, summit_y=0.24, dmax_km=10, d0=0.05)

LAND = dict(
    treeline=0, forest_slope=0, grass_slope=14, grass_below=4350,     # tussock only on the flat valley floor
    snow=dict(line=6000, amp=10, wavelength_m=400, slope_lo=34, slope_max=52, slope_m_per_deg=30,
              sun_az=60, aspect_m=100, seed=5),
    haze_km=[0.8, 2.5, 6.0], lake_tol=0.5, lake_max_m=1, mode=7, min_area=1600,
    shade_clean=dict(area=0.006, lit_area=0.002),
    tone_smooth=dict(k=0.03, mats=[T.ROCK]),
)

MATS = dict(snow="snow", rock="rock_limestone", forest="forest_pine", grass="moor")


def day_style(tod="noon"):
    pal = P.style_pal(tod, **MATS)
    if tod == "noon":
        pal["rock"] = P.ramp("#c2beb4", 3, 0.14, 0.07)        # palest rock in the set: grey-white limestone
        pal["grass"] = P.ramp("#7e7e46", 3, 0.10, 0.10)       # olive tussock with straw tips
    return dict(
        sun_az=70, sun_alt=40, tone_edges=[0.48, 0.78],
        sky_grad=[(232, 236, 232), (184, 212, 228), (112, 164, 212), (60, 112, 184)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(232, 236, 232)] * 8, haze=(196, 206, 214), haze_amt=[0.0, 0.10, 0.22, 0.34], snow_haze=0.06,
        pal=pal, water=(110, 176, 168), water_mix=0.5, water_dark=0.92, ripple=(236, 240, 232), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 22.0, 11.0), moon_xy=(0.88, 0.12)), moon_light=False, tod="night")

INK = {
    "noon": dict(slab=[(118, 116, 108), (156, 154, 144), (196, 194, 184)], streak=(70, 72, 76), rust=(150, 104, 72),
                 tuss=[(92, 92, 48), (128, 124, 62), (186, 168, 100)], gravel=(170, 166, 156),
                 tarn=[(120, 186, 176), (156, 206, 196), (88, 150, 148)],
                 tent=[(232, 112, 36), (236, 196, 40), (66, 140, 72)], tent_dark=[(170, 72, 28), (178, 140, 30), (40, 96, 50)],
                 mess=(214, 206, 186), mess_dark=(150, 144, 128),
                 heli=(214, 60, 46), heli_dark=(60, 60, 68), glass=(70, 100, 120),
                 mist=[(196, 202, 210), (220, 224, 230), (240, 242, 244)], bird=(40, 40, 46),
                 coat=[(220, 60, 40), (40, 90, 170)], skin=(160, 110, 80), flag=[(206, 30, 40), (244, 244, 240)]),
    "night": dict(slab=[(24, 26, 52), (38, 40, 72), (58, 60, 96)], streak=(14, 14, 34), rust=(46, 38, 64),
                  tuss=[(20, 24, 46), (30, 34, 60), (44, 48, 78)], gravel=(50, 52, 86),
                  tarn=[(40, 52, 96), (56, 70, 120), (30, 38, 76)],
                  tent=[(250, 176, 90), (252, 210, 120), (200, 220, 140)], tent_dark=[(120, 70, 50), (130, 100, 60), (60, 80, 60)],
                  mess=(250, 200, 120), mess_dark=(120, 90, 60),
                  heli=(60, 40, 60), heli_dark=(20, 20, 36), glass=(30, 36, 60),
                  mist=[(64, 68, 112), (86, 90, 140), (108, 112, 164)], bird=(10, 10, 24),
                  coat=[(60, 40, 70), (30, 40, 80)], skin=(80, 70, 90), flag=[(80, 40, 60), (120, 120, 150)]),
}


def floor_top(W, H, u):
    """The valley floor's near edge: a low grassy bench, slightly higher at the left."""
    def top(x):
        t = float(np.clip(x / W, 0.0, 1.0))
        return H * (0.80 - 0.04 * (1 - t) ** 2) + 4 * u * np.sin(x / W * 13.0) + 3 * u * np.sin(x / W * 37.0 + 1)
    return top


def wall_streaks(img, lab, sc, ink, u, rng, night_=False):
    """Fluting + black water streaks + rust stains on the limestone wall: vertical tapered strokes from the crest
    down the rock pixels (>= 3 px wide, varied lengths, uneven gaps; never a ruled comb)."""
    W, H = img.size
    arr = np.asarray(img).copy()
    rockm = lab                      # the repainted wall mask (bool)
    sk = np.argmax(rockm, axis=0)
    x = int(6 * u)
    k = 0
    while x < W - 6 * u:
        x += int(rng.uniform(40, 110) * u)
        if x >= W:
            break
        y0 = int(sk[x] + rng.uniform(4, 30) * u)
        if sk[x] > 0.62 * H:
            continue
        L = rng.uniform(60, 260) * u
        w0 = rng.uniform(6, 11) * u
        col = np.array(ink["rust"] if (k % 5 == 3 and not night_) else ink["streak"], float)
        a = 0.55 if k % 5 != 3 else 0.45
        k += 1
        for yy in range(y0, int(min(H * 0.72, y0 + L))):
            t = (yy - y0) / L
            w = w0 * (1 - 0.7 * t)
            xc = x + 3 * u * np.sin(yy / (40 * u) + k)
            xa, xb = int(xc - w / 2) // 2 * 2, (int(xc + w / 2) + 1) // 2 * 2
            if xa < 0 or xb > W:
                continue
            m = rockm[yy, xa:xb]
            if not m.any():
                continue
            aa = a if t < 0.55 else a * 0.55       # two flat tones (a smooth fade makes check.py specks)
            seg = arr[yy, xa:xb].astype(float)
            seg[m] = seg[m] * (1 - aa) + col * aa
            arr[yy, xa:xb] = seg.astype(np.uint8)
    from PIL import Image as _I
    return _I.fromarray(arr)


WALL = {
    # limestone inks: lit rib face, mid, shade side, deep gully; scree apron lit/shade
    "noon": dict(rib=[(214, 211, 202), (180, 177, 168), (138, 137, 134), (104, 104, 106)],
                 scree=[(196, 192, 182), (160, 156, 148)]),
    "night": dict(rib=[(118, 122, 170), (84, 88, 136), (56, 58, 100), (38, 40, 76)],
                  scree=[(80, 84, 128), (58, 60, 100)]),
}


SS_Q = [2]                    # supersampling factor of the extras canvas (set per render in extras)


def crest_profile(W, H, sx, sy, rng):
    """The serrated crest seen from the foot of the wall (ref-4): a long, nearly level saw-blade right of the
    summit, a steeper shoulder to the left, fins leaning with the slabs (gentle left side, steep right side)."""
    xs = np.arange(W, dtype=float)
    base = np.where(xs >= sx, sy + 0.045 * H + 0.05 * H * ((xs - sx) / (W - sx)) ** 1.2,
                    sy + 0.045 * H + 0.20 * H * ((sx - xs) / sx) ** 1.5)
    teeth = np.zeros(W)
    x = -20.0
    while x < W + 40:
        big = rng.random() < 0.3
        w = (rng.uniform(60, 110) if big else rng.uniform(22, 50)) * W / 1280
        h = (rng.uniform(22, 38) if big else rng.uniform(6, 20)) * W / 1280
        peak = x + 0.68 * w                       # gentle rise on the left, steep drop on the right
        lo, hi = int(max(0, x)), int(min(W, x + w))
        for c in range(lo, hi):
            t = (c - x) / (peak - x) if c < peak else (x + w - c) / (x + w - peak)
            teeth[c] = max(teeth[c], h * max(0.0, t) ** 1.2)
        x += w * rng.uniform(0.7, 1.15)
    prof = base - teeth
    # the summit is one tooth among them, standing clear above its neighbours (kept at the DEM summit pixel so
    # the exported route ends on it)
    prof = np.maximum(prof, sy + 0.012 * H)
    near = np.abs(xs - sx) < 0.05 * W
    prof[near] = np.minimum(prof[near], sy + 1.0 * np.abs(xs[near] - sx))
    return prof


def repaint_wall(img, lab, floor_y, wink, u, rng, sy_frac):
    """Repaint the DEM wall as fluted limestone: raise the skyline to the serrated crest, then paint slab ribs
    rising from lower left to upper right (lit left faces, shade right sides, deep gullies), a hazier lower wall
    and a pale scree apron along the foot. Returns the new land mask (for later passes)."""
    W, H = img.size
    arr = np.asarray(img).copy()
    land = lab < T.SKY0
    sk = np.argmax(land, axis=0)
    sx = int(np.argmin(sk[int(0.4 * W):int(0.85 * W)])) + int(0.4 * W)
    sy = float(sk[sx])
    prof = crest_profile(W, H, sx, sy, rng)
    yy, xx = np.mgrid[0:H, 0:W]
    q = SS_Q[0]
    yq, xq = (yy // q) * q, (xx // q) * q      # pattern on the output pixel grid: no AA slivers after downsampling
    crest = np.minimum(prof, sk.astype(float))
    wall = (yy >= crest[None, :]) & (yy < floor_y[None, :] + 4 * u)
    # rib coordinate along the slab dip: s = x + k*(y) -> ribs climb to the upper right (ref-4)
    def ribs(k, seed):
        r = np.random.default_rng(seed)
        s = xq + k * yq
        edges = [-50.0]
        while edges[-1] < W + k * H + 80:
            edges.append(edges[-1] + (r.uniform(60, 130) if r.random() < 0.3 else r.uniform(16, 42)) * u)
        edges = np.array(edges)
        idx = np.clip(np.searchsorted(edges, s, side="right") - 1, 0, len(edges) - 2)
        f = (s - edges[idx]) / (edges[idx + 1] - edges[idx])
        jit = r.uniform(0.55, 0.9, len(edges))[idx]
        gully = r.random(len(edges))[idx] < 0.12
        t = np.where(f < jit, 0, np.where(f < jit + 0.14, 1, 2))
        return np.where(gully & (f > 0.6), 3, t)
    # a broken ledge splits the wall: the ribs above and below are offset (no ruled lines across the whole face)
    cq = crest[xq]
    depth = (yq - cq) / np.maximum(1.0, floor_y[xq] - cq)
    cut = 0.48 + 0.08 * np.sin(xq / (W * 0.11) + 1.3) + 0.05 * np.sin(xq / (W * 0.037))
    tone = np.where(depth < cut, ribs(0.62, 31), ribs(0.48, 47))
    # lower wall: depth toward the foot lifts shade one step (haze) so the crest carries the contrast
    tone = np.where((depth > 0.72) & (tone >= 2), 1, tone)
    rib = np.array(wink["rib"], np.uint8)
    arr[wall] = rib[tone[wall]]
    # scree apron along the foot: broad rounded fans (pointed cones read as pyramids), tongues up a few gullies
    apr = np.zeros(W)
    cc = np.arange(W)
    for c0 in rng.uniform(0, W, 8):
        hw = rng.uniform(70, 140) * u
        ht = rng.uniform(30, 70) * u
        apr = np.maximum(apr, ht * (0.5 + 0.5 * np.cos(np.pi * np.clip((cc - c0) / hw, -1, 1))))
    apr = apr + 20 * u
    scree = wall & (yq > floor_y[xq] - apr[xq])
    lit_s = scree & (np.sin((xq - 0.5 * yq) / (W * 0.018)) + 0.6 * np.sin(xq / (W * 0.043)) > -0.2)
    arr[scree] = wink["scree"][1]
    arr[lit_s] = wink["scree"][0]
    from PIL import Image as _I
    out = _I.fromarray(arr)
    return out, wall, crest


def slab(dr, cx, cy, w, ink, rng):
    """Angular karst block: lit top plane, shade side, a groove."""
    h = w * rng.uniform(0.35, 0.6)
    tilt = rng.uniform(-0.12, 0.12) * w
    top = [(cx - w / 2, cy), (cx - w * 0.42, cy - h), (cx + w * 0.30, cy - h - tilt), (cx + w * 0.44, cy - h * 0.4),
           (cx + w / 2, cy)]
    dr.polygon(top, fill=ink["slab"][2])
    dr.polygon([(cx + w * 0.30, cy - h - tilt), (cx + w * 0.44, cy - h * 0.4), (cx + w / 2, cy), (cx + w * 0.18, cy),
                (cx + w * 0.12, cy - h * 0.55)], fill=ink["slab"][0])
    dr.polygon([(cx - w * 0.42, cy - h), (cx + w * 0.30, cy - h - tilt), (cx + w * 0.12, cy - h * 0.55),
                (cx - w * 0.36, cy - h * 0.62)], fill=ink["slab"][1])
    gx = cx - w * rng.uniform(0.05, 0.25)
    dr.line([(gx, cy - h * 0.58), (gx + w * 0.03, cy)], fill=ink["slab"][0], width=max(2, int(w * 0.04)))


def tussock(dr, x, yb, w, ink, rng):
    """Deschampsia tussock: a dark mound with three broad blades and one straw-lit side (no thin slivers)."""
    dr.chord([x - w * 0.5, yb - w * 0.5, x + w * 0.5, yb + w * 0.5], 180, 360, fill=ink["tuss"][1])
    for a in (-0.35, 0.0, 0.32):
        dr.polygon([(x + a * w - w * 0.16, yb - w * 0.1), (x + a * w * 1.6, yb - w * rng.uniform(0.7, 0.95)),
                    (x + a * w + w * 0.16, yb - w * 0.1)], fill=ink["tuss"][1])
    dr.polygon([(x - w * 0.02, yb - w * 0.1), (x + w * 0.5, yb - w * 0.8), (x + w * 0.3, yb - w * 0.1)],
               fill=ink["tuss"][2])


def dome_tent(dr, x, yb, w, col, dark, night_=False):
    h = w * 0.55
    dr.chord([x - w / 2, yb - h * 2, x + w / 2, yb + 0], 180, 360, fill=col)
    dr.chord([x, yb - h * 2, x + w / 2, yb], 270, 360, fill=dark)
    dr.polygon([(x - w * 0.14, yb), (x - w * 0.02, yb - h * 0.62), (x + w * 0.1, yb)], fill=dark)
    dr.line([(x - w / 2 - 2, yb), (x + w / 2 + 2, yb)], fill=dark, width=2)


def mess_tent(dr, x, yb, w, ink):
    h = w * 0.42
    dr.polygon([(x - w / 2, yb), (x - w / 2, yb - h * 0.6), (x - w * 0.1, yb - h), (x + w * 0.1, yb - h),
                (x + w / 2, yb - h * 0.6), (x + w / 2, yb)], fill=ink["mess"])
    dr.polygon([(x + w * 0.1, yb - h), (x + w / 2, yb - h * 0.6), (x + w / 2, yb), (x + w * 0.2, yb)],
               fill=ink["mess_dark"])
    dr.rectangle([x - w * 0.22, yb - h * 0.5, x - w * 0.05, yb], fill=ink["mess_dark"])


def helicopter(dr, x, yb, w, ink):
    """Light helicopter parked on the pad: cabin bubble, tail boom, skids, rotor."""
    h = w * 0.3
    dr.line([(x - w * 0.42, yb), (x + w * 0.1, yb)], fill=ink["heli_dark"], width=max(2, int(w * 0.03)))
    dr.ellipse([x - w * 0.4, yb - h * 1.15, x + w * 0.05, yb - h * 0.12], fill=ink["heli"])
    dr.chord([x - w * 0.42, yb - h * 1.1, x - w * 0.12, yb - h * 0.2], 90, 270, fill=ink["glass"])
    dr.polygon([(x, yb - h * 0.9), (x + w * 0.55, yb - h * 0.82), (x + w * 0.55, yb - h * 0.68), (x, yb - h * 0.45)],
               fill=ink["heli"])
    dr.polygon([(x + w * 0.5, yb - h * 1.2), (x + w * 0.58, yb - h * 1.2), (x + w * 0.56, yb - h * 0.7)],
               fill=ink["heli_dark"])
    dr.line([(x - w * 0.6, yb - h * 1.25), (x + w * 0.4, yb - h * 1.25)], fill=ink["heli_dark"],
            width=max(2, int(w * 0.025)))


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    ink = INK["night" if is_night else "noon"]

    def f(img, sc, lab, ss):
        W, H = img.size
        u = W / 1280.0
        SS_Q[0] = int(ss) if float(ss).is_integer() else 1
        rng = np.random.default_rng(11)
        if is_night:
            from scipy import ndimage as ndi
            from PIL import Image as _I
            arr = np.asarray(img).copy()
            landm = lab < T.SKY0
            for ch in range(3):
                med = ndi.median_filter(arr[..., ch], size=5)
                arr[..., ch][landm] = med[landm]
            img = _I.fromarray(arr)
        top = floor_top(W, H, u)
        floor_y = np.array([top(x) for x in range(W)])
        img, wallm, crest = repaint_wall(img, lab, floor_y, WALL["night" if is_night else "noon"], u,
                                         np.random.default_rng(21), FRAME["summit_y"])
        img = wall_streaks(img, wallm, sc, ink, u, np.random.default_rng(5), is_night)
        sc.paint_base = np.asarray(img).copy()
        sk = crest
        # (a) mist wrapping the crest at the right and the lower wall at the left (drifting belts, ref-4)
        lay = mo.layer(img)
        yb = float(np.median(sk[int(0.84 * W):int(0.99 * W)])) + 40 * u
        sky.cloud_belt(lay, 0.80 * W, W + 60 * u, yb, 20, ink["mist"], SUN, seed=4, lobe=24)
        yb2 = float(floor_y[int(0.1 * W)]) - 120 * u
        sky.cloud_belt(lay, -60 * u, 0.30 * W, yb2, 16, ink["mist"], SUN, seed=9, lobe=22)
        img = mo.mark("face-mist", lay, img, dict(kind="drift", period_s=140, path=dict(dx=0.03)), depth="middle")
        dr = ImageDraw.Draw(img)
        # (b) the valley floor: olive tussock bench with a milky turquoise tarn and gravel shore
        xs = np.linspace(-10 * u, W + 10 * u, 140)
        dr.polygon([(x, top(x)) for x in xs] + [(W, H), (0, H)], fill=ink["tuss"][0])
        ty0 = top(0.5 * W) + 18 * u
        tt = np.linspace(0, 1, 60)
        txs = (0.13 + 0.54 * tt) * W
        upper = ty0 + 3 * u * np.sin(tt * 9.0) + 4 * u * (1 - np.sin(np.pi * tt))
        lower = ty0 + (6 + 30 * np.sin(np.pi * tt) ** 0.7 + 3 * np.sin(tt * 13.0)) * u
        tarn = list(zip(txs, upper)) + list(zip(txs[::-1], lower[::-1]))
        dr.polygon([(x, y + 5 * u) for (x, y) in tarn], fill=ink["gravel"])
        dr.polygon(tarn, fill=ink["tarn"][0])
        # the wall's dark mirror in the tarn: a band under the far shore with a ragged lower edge
        m0, m1 = 8, 52
        mir = list(zip(txs[m0:m1], upper[m0:m1] + 1 * u)) + \
            [(x, y + (8 + 5 * np.sin(x / (W * 0.02))) * u) for x, y in zip(txs[m0:m1][::-1], upper[m0:m1][::-1])]
        dr.polygon(mir, fill=ink["tarn"][2])
        lay = mo.layer(img)
        d2 = ImageDraw.Draw(lay)
        for k in range(9):
            gx = rng.uniform(0.25, 0.6) * W
            gy = ty0 + rng.uniform(16, 28) * u
            d2.line([(gx, gy), (gx + rng.uniform(10, 24) * u, gy)], fill=tuple(ink["tarn"][1]) + (255,),
                    width=max(2, int(2 * u)))
        img = mo.mark("tarn-glints", lay, img, dict(kind="glint", period_s=4), depth="near")
        dr = ImageDraw.Draw(img)
        for k in range(42):                                  # tussock clumps with straw tips
            tx = rng.uniform(0, W)
            tyy = top(tx) + rng.uniform(0.0, 1.0) ** 1.3 * (H - top(tx))
            if 0.12 * W < tx < 0.68 * W and ty0 - 6 * u < tyy < ty0 + 42 * u:
                continue
            tussock(dr, tx, tyy, rng.uniform(20, 38) * u * (0.6 + 0.8 * (tyy - top(tx)) / (H - top(tx))), ink, rng)
        for (cx, fy, w) in [(0.04, 0.70, 150), (0.56, 0.86, 130), (0.80, 0.86, 120), (0.33, 0.92, 90),
                            (0.12, 0.95, 110), (0.71, 0.97, 80)]:   # angular karst blocks
            cx = cx * W
            cy = top(cx) + fy * (H - top(cx))
            slab(dr, cx, cy, w * u, ink, rng)
        # (c) base camp on the far side of the tarn, right: dome tents, mess tent, flag, helicopter pad
        bx = 0.76 * W
        by = top(bx) + 10 * u
        lit = []
        for k, (dx, w) in enumerate([(-80, 34), (-40, 30), (60, 34), (96, 28)]):
            c = k % 3
            dome_tent(dr, bx + dx * u, by + (k % 2) * 4 * u, w * u, ink["tent"][c], ink["tent_dark"][c])
            lit.append((bx + dx * u - 10 * u, by - 12 * u, bx + dx * u + 10 * u, by))
        mess_tent(dr, bx + 14 * u, by + 2 * u, 64 * u, ink)
        lit.append((bx - 10 * u, by - 20 * u, bx + 40 * u, by))
        life.flag(img, bx - 110 * u, by, 52 * u, ink["flag"])
        dr = ImageDraw.Draw(img)
        if not is_night:
            hx = 0.90 * W
            hy = top(hx) + 26 * u
            dr.ellipse([hx - 48 * u, hy - 4 * u, hx + 40 * u, hy + 6 * u], fill=ink["gravel"])
            helicopter(dr, hx, hy, 86 * u, ink)
            for k, px in enumerate([0.70, 0.84]):
                life.person(img, px * W, top(px * W) + 16 * u, 22 * u, ink["coat"][k], skin=ink["skin"],
                            face=1 if k % 2 else -1)
            lay = mo.layer(img)
            for (bx_, by_, sp) in [(0.22, 0.46, 12), (0.25, 0.49, 10)]:
                life.bird(lay, bx_ * W, by_ * H, sp * u, ink["bird"])
            img = mo.mark("pipits", lay, img, dict(kind="cross", period_s=16, path=dict(dx=0.25)), depth="middle")
        else:
            lay = mo.layer(img)
            d = ImageDraw.Draw(lay)
            for k, (dx, w) in enumerate([(-80, 34), (-40, 30), (60, 34), (96, 28)]):
                x0 = bx + dx * u
                d.chord([x0 - w * u * 0.3, by - w * u * 0.5, x0 + w * u * 0.3, by + w * u * 0.1], 180, 360,
                        fill=tuple(night.WINDOW) + (255,))
            d.rectangle([bx - 4 * u, by - 18 * u, bx + 24 * u, by - 6 * u], fill=tuple(night.WINDOW) + (255,))
            img = mo.mark("tent-glow", lay, img, dict(kind="twinkle", period_s=6), depth="near")
        q = SS_Q[0]
        fgm = np.any(np.asarray(img) != sc.paint_base, axis=2)   # mist, camp, people drawn over the wall
        if q > 1 and not os.environ.get("TRAIL_CAPTURE"):   # trail_export compares canvases at full size
            from PIL import Image as _I  # hundreds of rib edges read as check.py specks); the rest keeps Lanczos
            out = (W // q, H // q)
            smooth = np.asarray(img.resize(out, _I.LANCZOS, reducing_gap=None)).copy()
            crisp = np.asarray(img.resize(out, _I.NEAREST))
            wm = np.asarray(_I.fromarray((wallm & ~fgm).astype(np.uint8) * 255).resize(out, _I.BOX)) > 250
            smooth[wm] = crisp[wm]
            img = _I.fromarray(smooth)
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "noon" in which:
        shots = shots[:1]
        which = which + ["app"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
