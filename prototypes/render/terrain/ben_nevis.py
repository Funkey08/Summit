"""Ben Nevis from Corpach (Annat shore) across the head of Loch Linnhe, as a terrain screen-print poster.

references/ben-nevis/notes.md + ref-1..6: a heavy whaleback 3-4x wider than tall, flat summit plateau sloping
gently right, Carn Dearg a step on its left shoulder, Meall an t-Suidhe's smooth olive dome in front; dull
grey-brown above ~700 m, olive-brown heather and deer grass below; spring snow streaks in the gullies (May,
ref-1). The calm sea loch mirrors it; on the far shore a thin bright strip of white harled houses with grey
slate roofs (Caol, Inverlochy, Fort William) over dark birch; Cow Hill's conifer blocks. Near: shingle and
weed shore, gorse with yellow flowers, pink thrift, the rusting Corpach wreck at left, one birch at the right.
_culture/notes.md: Highland cattle, the West Highland line (the Jacobite: black loco, maroon coaches).

Motion layers (each its own function, see MOTION): cloud drift, loch shimmer, steam from the train, gulls.

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python ben_nevis.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import kit, motion, palettes as P, rock  # noqa: E402,F401

FRAME = dict(fov=27.0, exag=1.3, summit_x=0.62, summit_y=0.27)
# the loch level from a point on the head of Loch Linnhe between Corpach and Caol
T.PEAKS["ben-nevis"]["water"] = dict(T.PEAKS["ben-nevis"]["water"], probe=(56.8335, -5.1200))

LAND = dict(
    treeline=420, forest_slope=30, grass_slope=89, grass_below=900,
    # May (ref-1): snow lies only in the high gullies and on the plateau rim
    snow=dict(line=1070, amp=50, wavelength_m=420, slope_lo=28, slope_max=46, slope_m_per_deg=14,
              sun_az=200, aspect_m=120, seed=4),
    haze_km=[3.0, 6.0, 9.0], lake_tol=3.4, lake_max_m=6000, mode=9, min_area=1200,
    flat_tone={2: 1}, refl_fit=0.93,
    # heather/deer-grass light and shade as a few broad slopes, not camouflage (box vote over 5% of the width)
    shade_clean=dict(area=0.03, elong=3.0, lit_area=0.02, mats=[T.GRASS, T.ROCK]),
    tone_smooth=dict(k=0.05, mats=[T.ROCK]),
    # poster licence (fuji.py): Meall an t-Suidhe and the foothills squeezed, the freed rows given to the loch
    squash=(0.44, 0.45, True),
)

# night: the moonlit heather slopes as one calm ink (light/shade patches read as camouflage at night)
LAND_NIGHT = dict(LAND, flat_tone={T.FOREST: 1, T.GRASS: 1})

DAY = dict(
    # a bright May morning after rain: cool blue sky with high fair cumulus, sun from the south-west
    # c3 (audit sev 1: washed-out grey/khaki, no light and shade): the sun rakes from the south (right of the
    # view east up the glen), lower, so the west faces we see split into lit spurs and cool shaded corries
    sun_az=168, sun_alt=30, tone_edges=[0.42, 0.74],
    sky=[(232, 236, 236), (212, 224, 232), (184, 208, 228), (156, 190, 222), (130, 172, 214),
         (108, 154, 204), (90, 138, 196), (76, 124, 188)],
    sky_grad=[(232, 236, 234), (188, 210, 228), (118, 162, 212), (70, 116, 186)], sky_stops=[0, 0.1, 0.45, 1],
    haze=(176, 192, 206), haze_amt=[0.0, 0.10, 0.20, 0.32], snow_haze=0.06,
    # library ramps (STYLE.md sec. 2): granite/andesite massif, moor heather, pine plantation
    pal=P.style_pal("noon", snow="snow", rock="rock_granite", forest="forest_pine", grass="moor"),
    water=(70, 98, 124), water_mix=0.32, water_dark=0.92, ripple=(232, 238, 240),
    ink=dict(shingle=[(104, 96, 88), (138, 128, 114), (78, 70, 66)], weed=(92, 82, 46), grass=(98, 126, 62),
             gorse=[(44, 66, 40), (64, 88, 46)], gorse_fl=(246, 206, 52), thrift=(232, 150, 176),
             birch_bark=(232, 230, 222), birch_mark=(60, 56, 56), birch_leaf=[(78, 112, 52), (116, 148, 64)],
             hull=(44, 40, 44), hull_rust=(158, 82, 46), hull_band=(230, 226, 214), cabin=(220, 216, 204),
             cabin_dark=(62, 60, 66), mast=(54, 52, 58),
             harl=(244, 242, 234), harl_shade=(200, 202, 206), slate=(84, 88, 100), spire=(110, 112, 120),
             loco=(30, 30, 34), coach=(118, 34, 42), coach_roof=(70, 70, 74), steam=(244, 244, 240),
             cattle=(176, 92, 48), cattle_dark=(118, 58, 34), horn=(232, 220, 190),
             gull=(248, 248, 246), cloud=[(250, 250, 248), (214, 222, 232)], window=None),
)

NIGHT = dict(DAY, stars=True, n_stars=100, moon=(170.0, 30.0, 10.0), moon_xy=(0.70, 0.10), moon_light=False,
             lights=dict(n=60, clusters=7, dmin=1500, dmax=6500, hmax=80, slope_max=8, radius=34, seed=4,
                         colour=(255, 200, 120), glow=(70, 60, 90)))
NIGHT = T.moonlit_indigo(NIGHT)
NIGHT["moon_path_style"] = "shimmer"
NIGHT["ripple_every"] = 100000                   # fewer ripple dashes at night (check.py specks)
NIGHT.pop("lights", None)                     # layer_windows lights the town strip itself (engine dots were specks)
NIGHT["shimmer_alpha"] = 0.1                  # a fainter moon shimmer (its dashes counted as specks)
NIGHT["ink"] = dict(DAY["ink"],
                    shingle=[(26, 26, 54), (40, 40, 74), (18, 18, 40)], weed=(30, 30, 50), grass=(24, 30, 56),
                    gorse=[(12, 14, 34), (22, 26, 52)], gorse_fl=(120, 116, 110), thrift=(96, 80, 120),
                    birch_bark=(150, 150, 190), birch_mark=(20, 20, 44), birch_leaf=[(44, 48, 92), (44, 48, 92)],
                    hull=(14, 14, 32), hull_rust=(60, 42, 64), hull_band=(130, 130, 170), cabin=(120, 122, 166),
                    cabin_dark=(20, 20, 44), mast=(20, 20, 42),
                    harl=(120, 124, 170), harl_shade=(80, 82, 130), slate=(30, 32, 64), spire=(40, 42, 80),
                    loco=(10, 10, 24), coach=(52, 30, 60), coach_roof=(26, 26, 50), steam=(150, 150, 196),
                    cattle=(70, 50, 70), cattle_dark=(40, 30, 50), horn=(150, 146, 170),
                    gull=(170, 170, 210), cloud=[(120, 118, 180), (90, 90, 150)], window=(255, 206, 128))

DUSK = dict(DAY, sun_az=300, sun_alt=5, tone_edges=[0.35, 0.65],
            sky_grad=[(252, 206, 160), (236, 170, 150), (150, 140, 180), (70, 80, 140)], sky_stops=[0, 0.12, 0.45, 1],
            haze=(200, 160, 170), haze_amt=[0.0, 0.16, 0.3, 0.42],
            pal=dict(snow=[(170, 150, 190), (240, 198, 190), (255, 228, 208)],
                     rock=[(82, 62, 92), (126, 86, 104), (178, 116, 112)],
                     forest=[(36, 36, 60), (48, 46, 70), (62, 56, 78)],
                     grass=[(84, 66, 80), (124, 88, 88), (172, 116, 96)]),
            water=(96, 90, 140), water_mix=0.38, ripple=(252, 220, 196))
DUSK["ink"] = dict(DAY["ink"], shingle=[(70, 56, 70), (96, 76, 84), (50, 40, 56)], grass=(70, 70, 64),
                   gorse=[(36, 38, 50), (54, 54, 60)], cloud=[(252, 214, 190), (210, 160, 170)],
                   harl=(250, 220, 200), slate=(80, 70, 96))


def _fl(a):
    if isinstance(a, (list, tuple)):
        return [_fl(b) for b in a] if isinstance(a, list) else tuple(_fl(b) for b in a)
    if isinstance(a, np.generic):
        return a.item()
    return a


class _Draw:
    """ImageDraw with numpy scalars converted to Python numbers (PIL on Python 3.14 rejects np.float64)."""

    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def __getattr__(self, name):
        fn = getattr(self.d, name)

        def g(xy, *a, **k):
            k = {kk: (tuple(int(c) for c in vv) if kk == "fill" and isinstance(vv, (tuple, list, np.ndarray)) else
                      _fl(vv)) for kk, vv in k.items()}
            return fn(_fl(list(xy) if not isinstance(xy, list) else xy), *[_fl(x) for x in a], **k)
        return g


def _mark(mo, name, img, draw, spec, depth, clip=None):
    """Draw one moving thing into its own RGBA layer and register it (tlib.motion, STYLE.md sec. 10)."""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw(lay)
    if clip is not None:
        a = np.asarray(lay).copy()
        a[~clip, 3] = 0
        lay = Image.fromarray(a, "RGBA")
    return mo.mark(name, lay, img, spec, depth=depth)


def far_shore(lab, H, W):
    """Per column the first water row (the far shore line), smoothed; H where no water."""
    from scipy import ndimage as ndi
    wat = lab == T.WATER_L
    anyc = wat.any(axis=0)
    top = np.where(anyc, np.argmax(wat, axis=0), H).astype(np.float32)
    return ndi.median_filter(top, size=max(3, W // 60), mode="nearest")


# ---------------------------------------------------------------- still layers
def _harl_inks(tod):
    k = dict(P.culture_inks("british", tod))
    k["wall"] = P.ramp("#e8e6de" if tod != "night" else "#7c80b4", 3, 0.10, 0.06)   # white harled walls
    return k


def town_strip(img, shore, ink, ss, rng, tod="noon", lit_out=None):
    """Caol / Inverlochy / Fort William: clusters of white harled houses with slate gables (tlib.kit british,
    >= 7 app px: middle-band grain), 7 clusters of 3-6 with fields/woods between; <= 40 houses."""
    W, H = img.size
    u = W / 1280.0
    inks = _harl_inks(tod)
    night = tod == "night"
    n = 0
    for cx in [0.05, 0.16, 0.30, 0.44, 0.60, 0.78, 0.90]:
        x = cx * W + u * rng.uniform(-15, 15)
        for k in range(int(rng.integers(3, 7))):
            col = int(min(W - 1, max(0, x)))
            sy = shore[col]
            if sy < H - 2 and n < 40:
                w = u * rng.uniform(7.0, 10.0)
                r = kit.house(img, x, sy - u * 0.5, w, "british", inks, sun="left", night=night, lit=0.7,
                              rng=np.random.default_rng(n + 5), flip=bool(k % 2))
                if lit_out is not None and r:
                    lit_out.extend(r)
                n += 1
                x += w + u * rng.uniform(1.0, 4.0)
    return img


def town_strip_old(img, shore, ink, ss, rng):
    """Caol / Inverlochy / Fort William: a thin bright line of white harled houses with slate roofs over a dark
    band of birch, in clusters with gaps (fields between), a church spire; ~6 px houses at the app size."""
    W, H = img.size
    d = _Draw(img)
    u = W / 1280.0
    x = 0.0
    while x < W:
        run = u * rng.uniform(40, 140)
        if rng.random() < 0.35:                        # a gap: fields / shore woods
            x += run * 0.7
            continue
        xe = min(W, x + run)
        xx = x
        while xx < xe:
            col = int(min(W - 1, xx))
            sy = shore[col]
            if sy >= H - 2:
                xx += u * 6
                continue
            w = u * rng.uniform(4.0, 9.0)
            h = u * rng.uniform(3.0, 5.0)
            base = sy - u * 1.0
            d.rectangle([xx, base - h, xx + w, base], fill=ink["harl"])
            d.rectangle([xx + w * 0.6, base - h, xx + w, base], fill=ink["harl_shade"])
            d.polygon([(xx - u * 0.5, base - h), (xx + w + u * 0.5, base - h), (xx + w - u, base - h - u * 2.2),
                       (xx + u, base - h - u * 2.2)], fill=ink["slate"])
            xx += w + u * rng.uniform(0.5, 3.0)
        x = xe
    return img


def shore_woods(img, shore, cols, rng):
    """Birch/alder woods behind the far-shore houses: a dark band with a billowed crown edge, rising a little
    toward Cow Hill, plus flat-topped Sitka plantation blocks with straight edges on the right (notes: Cow Hill),
    so Meall an t-Suidhe's foot is not one flat olive slab."""
    W, H = img.size
    u = W / 1280.0
    d = _Draw(img)
    pts = []
    x = 0.0
    while x < W:
        w = u * rng.uniform(6, 14)
        col = int(min(W - 1, x))
        top = shore[col] - u * (7 + 10 * max(0.0, (x / W - 0.55)) / 0.45 * 2.2)
        a = u * rng.uniform(1.5, 3.5)
        for i in range(7):
            t = i / 6
            pts.append((x + w * t, top - a * math.sin(math.pi * t) ** 0.8))
        x += w * rng.uniform(0.75, 0.95)
    base = [(xx, shore[int(min(W - 1, xx))] + u) for xx in np.linspace(W, 0, 64)]
    d.polygon(pts + base, fill=cols[1])
    # Cow Hill: the darker Sitka plantation as the band's own rising right end (free-standing blocks read as
    # floating billboards in the c1 draft)
    pts2 = []
    x = 0.62 * W
    while x < W:
        w = u * rng.uniform(5, 9)
        col = int(min(W - 1, x))
        top = shore[col] - u * (9 + 30 * (x / W - 0.62) / 0.38)
        for i in range(5):
            t = i / 4
            pts2.append((x + w * t, top - u * 2.5 * (1 - abs(2 * t - 1))))
        x += w
    base2 = [(xx, shore[int(min(W - 1, xx))] - u * 4) for xx in np.linspace(W, 0.62 * W, 32)]
    d.polygon(pts2 + base2, fill=cols[0])


def spire(img, x, shore_y, ink, ss):
    W, H = img.size
    u = W / 1280.0
    d = _Draw(img)
    b = shore_y - u
    d.rectangle([x - u * 2.5, b - u * 9, x + u * 2.5, b], fill=ink["harl"])
    d.polygon([(x - u * 2.5, b - u * 9), (x + u * 2.5, b - u * 9), (x, b - u * 20)], fill=ink["spire"])


def train(img, x0, shore_y, ink, ss, cars=5):
    """The Jacobite on the West Highland line along the far shore: black loco, maroon coaches, steam."""
    W, H = img.size
    u = W / 1280.0
    d = _Draw(img)
    b = shore_y - u * 1.0
    x = x0
    d.rectangle([x, b - u * 4.5, x + u * 12, b], fill=ink["loco"])
    d.rectangle([x + u * 1, b - u * 7, x + u * 3, b - u * 4.5], fill=ink["loco"])
    d.rectangle([x + u * 8, b - u * 7, x + u * 12, b - u * 4], fill=ink["loco"])
    x += u * 13
    for _ in range(cars):
        d.rectangle([x, b - u * 5, x + u * 13, b], fill=ink["coach"])
        d.rectangle([x, b - u * 5.8, x + u * 13, b - u * 5], fill=ink["coach_roof"])
        x += u * 14
    return img


def layer_steam(img, x0, shore_y, ink, phase=0.0):
    """Motion: the loco's steam plume (puffs drift back along the train and fade)."""
    W, H = img.size
    u = W / 1280.0
    d = _Draw(img)
    for i in range(5):
        r = u * (2.5 + 1.4 * i)
        cx = x0 + u * 2 + u * 7 * i + u * 7 * phase
        cy = shore_y - u * (10 + 3.2 * i)
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=ink["steam"])
    return img


def wreck(img, x, base, s, ink):
    """The Corpach wreck (Golden Harvest): black hull with rust, white band, wheelhouse, a mast with stays."""
    d = _Draw(img)
    hull = [(x - s * 1.0, base - s * 0.55), (x + s * 0.95, base - s * 0.62), (x + s * 0.80, base - s * 0.08),
            (x - s * 0.82, base)]
    d.polygon(hull, fill=ink["hull"])
    d.polygon([(x - s * 0.95, base - s * 0.42), (x + s * 0.9, base - s * 0.48), (x + s * 0.86, base - s * 0.36),
               (x - s * 0.9, base - s * 0.30)], fill=ink["hull_rust"])
    d.polygon([(x - s * 1.0, base - s * 0.55), (x + s * 0.95, base - s * 0.62), (x + s * 0.94, base - s * 0.57),
               (x - s * 0.99, base - s * 0.50)], fill=ink["hull_band"])
    d.rectangle([x + s * 0.1, base - s * 0.95, x + s * 0.55, base - s * 0.58], fill=ink["cabin"])
    d.rectangle([x + s * 0.15, base - s * 0.88, x + s * 0.5, base - s * 0.80], fill=ink["cabin_dark"])
    d.rectangle([x + s * 0.05, base - s * 1.0, x + s * 0.6, base - s * 0.95], fill=ink["hull"])
    d.line([(x - s * 0.35, base - s * 0.55), (x - s * 0.30, base - s * 1.9)], fill=ink["mast"], width=max(2, int(s * 0.04)))
    d.line([(x - s * 0.30, base - s * 1.9), (x - s * 0.95, base - s * 0.56)], fill=ink["mast"], width=max(1, int(s * 0.012)))
    d.line([(x - s * 0.30, base - s * 1.9), (x + s * 0.3, base - s * 0.96)], fill=ink["mast"], width=max(1, int(s * 0.012)))
    d.line([(x - s * 0.55, base - s * 1.45), (x - s * 0.05, base - s * 1.45)], fill=ink["mast"], width=max(1, int(s * 0.03)))


def shore(img, ink, ss, rng, top_frac=0.90):
    """Near shingle shore with a weed line, rough grass verge at the bottom, gorse mounds and thrift."""
    W, H = img.size
    d = _Draw(img)
    y0 = top_frac * H
    pts = [(-10, y0 + H * 0.01)]
    for i in range(41):
        x = i / 40 * W
        pts.append((x, y0 + H * (0.006 * math.sin(i * 0.9) + 0.004 * math.sin(i * 2.3))))
    pts += [(W + 10, H + 10), (-10, H + 10)]
    d.polygon(pts, fill=ink["shingle"][1])
    # weed line at the tide edge and darker wet shingle
    d.polygon([(p[0], p[1]) for p in pts[1:42]] + [(p[0], p[1] + H * 0.008) for p in reversed(pts[1:42])],
              fill=ink["weed"])
    for _ in range(int(110 * W / 2560)):
        x = rng.uniform(0, W)
        y = rng.uniform(y0 + H * 0.02, 0.925 * H)
        r = H * rng.uniform(0.003, 0.006) * (0.6 + (y - y0) / (H - y0))
        d.ellipse([x - r * 1.4, y - r, x + r * 1.4, y + r * 0.6], fill=ink["shingle"][rng.integers(0, 3, 1)[0] % 3 and 2 or 0])
    # grass verge bottom-right rising
    d.polygon([(0.55 * W, H + 5), (0.62 * W, H - H * 0.03), (0.78 * W, H - H * 0.055), (W + 5, H - H * 0.07),
               (W + 5, H + 5)], fill=ink["grass"])
    return img


def gorse(img, x, base, w, ink, rng):
    d = _Draw(img)
    for i in range(5):
        cx = x + (i - 2) / 2 * w * 0.35
        r = w * rng.uniform(0.25, 0.35)
        d.ellipse([cx - r, base - r * 1.3, cx + r, base + r * 0.3], fill=ink["gorse"][i % 2])
    for _ in range(int(w * 0.6) if ink.get("window") is None else 0):
        a = rng.uniform(math.pi, 2 * math.pi)
        rr = rng.uniform(0.1, 0.55) * w
        fx, fy = x + rr * math.cos(a), base - w * 0.25 + rr * 0.6 * math.sin(a)
        f = max(1.5, w * 0.02)
        d.ellipse([fx - f, fy - f, fx + f, fy + f], fill=ink["gorse_fl"])


def thrift(img, x, base, s, ink):
    d = _Draw(img)
    d.ellipse([x - s, base - s * 0.5, x + s, base + s * 0.3], fill=ink["gorse"][1])
    for k in range(5):
        fx = x + (k - 2) * s * 0.35
        d.ellipse([fx - s * 0.18, base - s * 0.85, fx + s * 0.18, base - s * 0.5], fill=ink["thrift"])


def birch(img, x, base, h, ink, rng):
    """Downy birch at the right edge: white bark with dark marks, a loose drooping crown in two greens."""
    d = _Draw(img)
    tw = h * 0.025
    d.polygon([(x - tw, base), (x + tw, base), (x + tw * 0.4 - h * 0.03, base - h * 0.9),
               (x - h * 0.035, base - h * 1.0), (x - tw * 0.4 - h * 0.03, base - h * 0.9)], fill=ink["birch_bark"])
    for k in range(9):
        y = base - h * rng.uniform(0.08, 0.8)
        d.rectangle([x - tw - h * 0.03 * (base - y) / h, y, x + tw * 0.3, y + h * 0.008], fill=ink["birch_mark"])
    for b in range(12):
        by = base - h * (0.46 + 0.045 * b)
        side = -1 if b % 2 else 1
        L = h * rng.uniform(0.12, 0.22)
        bx0 = x - h * 0.03 * (base - by) / h
        ex, ey = bx0 + side * L, by - L * 0.35
        d.line([(bx0, by), (ex, ey)], fill=ink["birch_bark"], width=max(2, int(h * 0.008)))
        for k in range(12 if ink.get("window") is None else 4):   # a hanging curtain (night: 4 broad strands)
            t = (k + 0.5) / (12 if ink.get("window") is None else 4)
            px, py = bx0 + (ex - bx0) * t + rng.uniform(-1, 1) * h * 0.01, by + (ey - by) * t
            ln = h * rng.uniform(0.03, 0.13) * (1.2 - 0.5 * t)
            w = h * rng.uniform(0.006, 0.011) * (1.0 if ink.get("window") is None else 2.4)
            d.ellipse([px - w, py - w * 0.5, px + w, py + ln], fill=ink["birch_leaf"][(b + k) % 2])


def cattle(img, x, base, s, ink, face=1):
    """A shaggy Highland cow: rust-red body, fringe, wide pale horns."""
    d = _Draw(img)
    d.rounded_rectangle([x - s * 0.7, base - s * 0.8, x + s * 0.6, base - s * 0.3], radius=s * 0.2, fill=ink["cattle"])
    for lx in (-0.55, -0.35, 0.3, 0.45):
        d.rectangle([x + lx * s, base - s * 0.35, x + lx * s + s * 0.1, base], fill=ink["cattle_dark"])
    hx = x + face * s * 0.75
    d.ellipse([hx - s * 0.22, base - s * 0.85, hx + s * 0.22, base - s * 0.45], fill=ink["cattle"])
    d.line([(hx - s * 0.4, base - s * 0.95), (hx - s * 0.1, base - s * 0.8), (hx + s * 0.1, base - s * 0.8),
            (hx + s * 0.4, base - s * 0.95)], fill=ink["horn"], width=max(1, int(s * 0.07)))
    d.chord([hx - s * 0.22, base - s * 0.85, hx + s * 0.22, base - s * 0.55], 180, 360, fill=ink["cattle_dark"])


# ---------------------------------------------------------------- motion layers
MOTION = {
    "clouds": dict(kind="drift", period_s=300, path="cumulus drift right over the plateau, wraps", fn="layer_clouds"),
    "loch_shimmer": dict(kind="shimmer", period_s=5, path="engine ripples / moon shimmer flicker in place",
                         fn="terrain.render water"),
    "steam": dict(kind="puff", period_s=3, path="train steam puffs drift back and fade", fn="layer_steam"),
    "gulls": dict(kind="fly", period_s=25, path="two herring gulls glide left over the loch", fn="layer_gulls"),
}


def layer_clouds(img, sc, ink, lab, phase=0.0):
    """Fair cumulus behind the plateau (right) and one over the Mamores (left, low); title sky kept calm.
    Drawn into a transparent layer; the caller clips it to the sky (clouds stay behind the land)."""
    W, H = img.size
    d = _Draw(img)
    rng = np.random.default_rng(21)
    for cx, cy, cw in [(0.87, 0.36, 0.16), (0.30, 0.355, 0.10)]:
        cx = ((cx + phase) % 1.2) * W
        base = cy * H
        x = cx - cw * W / 2
        while x < cx + cw * W / 2:
            q = max(0.0, 1 - abs((x - cx) / (cw * W / 2)))
            r = cw * W * rng.uniform(0.07, 0.14) * (0.4 + q ** 0.35)
            d.ellipse([x - r, base - r * 1.3, x + r, base + r * 0.25], fill=ink["cloud"][0])
            x += r * rng.uniform(0.7, 1.1)
        d.rectangle([cx - cw * W / 2, base - 2, cx + cw * W / 2, base + 0.006 * H], fill=ink["cloud"][1])
    return img


def layer_gulls(img, ink, pts):
    d = _Draw(img)
    for x, y, s in pts:
        d.line([(x - s, y - s * 0.3), (x - s * 0.4, y - s * 0.4), (x, y)], fill=ink["gull"], width=max(1, int(s * 0.18)))
        d.line([(x, y), (x + s * 0.4, y - s * 0.4), (x + s, y - s * 0.3)], fill=ink["gull"], width=max(1, int(s * 0.18)))


def boundary_spurs(img, lab, rng):
    """Break the straight moor/rock contour (grass_below) into spurs and scree: per column the rock->moor
    boundary row moves by a jagged profile (scree aprons down in the gullies, moor tongues up the spurs),
    each column filled with its own rock/moor ink so the haze steps stay."""
    from scipy import ndimage as ndi
    arr = np.asarray(img).copy()
    H, W = lab.shape
    terr = (lab < T.WATER_L) & (lab > 0)
    mat = np.where(terr, (lab.astype(np.int32) - 1) // (3 * T.NH), -1)
    rockm, grass = mat == T.ROCK, mat == T.GRASS
    u = W / 1280.0
    prof = np.zeros(W, np.float32)
    x = 0.0
    while x < W:
        spur = rng.random() < 0.6                    # moor spurs: broad rounded; screes: narrow fans
        wdt = u * (rng.uniform(50, 150) if spur else rng.uniform(16, 40))
        amp = u * (-rng.uniform(8, 36) if spur else rng.uniform(10, 26))
        xs = np.arange(int(x), int(min(W, x + wdt)))
        t = (xs - x) / wdt
        prof[xs] += amp * np.clip(1 - np.abs(2 * t - 1), 0, 1) ** (0.6 if spur else 1.8)
        x += wdt * rng.uniform(0.9, 1.6)
    prof = ndi.uniform_filter1d(prof, max(3, int(3 * u)))
    for c in range(W):
        rc, gc = rockm[:, c], grass[:, c]
        bd = np.nonzero(rc[:-1] & gc[1:])[0]
        if len(bd) == 0:
            continue
        yb = int(bd[0]) + 1
        o = int(prof[c])
        if o > 0:                                   # scree down into the moor
            src = arr[max(0, yb - 3), c].copy()
            ye = min(H, yb + o)
            seg = arr[yb:ye, c]
            seg[grass[yb:ye, c]] = src
            arr[yb:ye, c] = seg
        elif o < 0:                                 # moor tongue up the spur
            src = arr[min(H - 1, yb + 3), c].copy()
            y0 = max(0, yb + o)
            seg = arr[y0:yb, c]
            seg[rockm[y0:yb, c]] = src
            arr[y0:yb, c] = seg
    return Image.fromarray(arr)


def layer_windows(img, shore, ink, rng):
    """Night: lit windows along the town strip (60-80% of houses), warm points just above the shore line."""
    if not ink.get("window"):
        return img
    W, H = img.size
    u = W / 1280.0
    d = _Draw(img)
    for x in np.arange(0, W, u * 7):
        sy = shore[int(x)]
        if sy >= H - 2 or rng.random() > 0.55:
            continue
        y = sy - u * rng.uniform(2.0, 4.0)
        d.rectangle([x, y, x + u * 1.6, y + u * 1.4], fill=ink["window"])
    return img


# ---------------------------------------------------------------- the scene
def remirror(img, base, lab, style):
    """c3: spurs/woods are painted after the engine's mirror, so the loch showed the old straight contour.
    Re-mirror every water pixel whose source pixel changed since `base`, with the engine's axis and fit."""
    arr = np.asarray(img).astype(np.float32)
    b = base.astype(np.float32)
    H, W = lab.shape
    wat = lab == T.WATER_L
    if not wat.any() or not LAND.get("refl_fit"):
        return img
    ys, xs = np.nonzero(wat)
    top = np.full(W, H - 1)
    np.minimum.at(top, xs, ys)
    ax = float(np.median(top[top < H - 1]))
    land = (lab < T.WATER_L) & (lab > 0)
    rows = np.nonzero(land.any(axis=1))[0]
    s_row = float(rows.min()) if len(rows) else 0.3 * H
    k = (ax - (s_row - 0.03 * H)) / max(1.0, LAND["refl_fit"] * H - ax)
    yr = np.clip(np.round(ax - (ys - ax) * k).astype(int), 0, H - 1)
    src_new, src_old = arr[yr, xs], b[yr, xs]
    ch = (np.abs(src_new - src_old).sum(axis=1) > 6) & land[yr, xs]
    wt = np.array(style["water"], np.float32)
    refl = (src_new * (1 - style["water_mix"]) + wt * style["water_mix"]) * style.get("water_dark", 0.92)
    out = arr.copy()
    out[ys[ch], xs[ch]] = refl[ch]
    return Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8))


def extras(style, mo=None):
    ink = style["ink"]
    night = bool(style.get("stars"))
    mo = mo or motion.Motion("ben-nevis", "x")

    def f(img, sc, lab, ss):
        W, H = img.size
        u = W / 1280.0
        rng = np.random.default_rng(7)
        img = _mark(mo, "clouds", img, lambda lay: layer_clouds(lay, sc, ink, lab),
                    dict(kind="drift", period_s=300, path=dict(dx=0.06)), "sky", clip=lab >= T.SKY0)
        if night:                                   # the mirror's +-1 dither at night = 2000 specks: flatten it
            from scipy import ndimage as ndi
            arr = np.asarray(img).copy()
            wat = lab == T.WATER_L
            for ch in range(3):
                med = ndi.median_filter(arr[..., ch], size=7)
                arr[..., ch][wat] = med[wat]
            img = Image.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        sh = far_shore(lab, H, W)
        shore_woods(img, sh, style["pal"]["forest"], np.random.default_rng(11))
        img = boundary_spurs(img, lab, np.random.default_rng(21))
        img = remirror(img, sc.paint_base, lab, style)
        img = town_strip(img, sh, ink, ss, rng, tod=("night" if night else style.get("tod", "noon")))
        sp_x = int(0.74 * W)
        spire(img, sp_x, sh[sp_x], ink, ss)
        tx = int(0.18 * W)
        ty = sh[tx + int(40 * u)]
        img = _mark(mo, "jacobite-train", img, lambda lay: train(lay, tx, ty, ink, ss),
                    dict(kind="cross", period_s=60, path=dict(dx=0.5, along="far shore")), "water")
        if not night:
            img = _mark(mo, "steam", img, lambda lay: layer_steam(lay, tx, ty, ink),
                        dict(kind="smoke", period_s=3), "water")
        if night:
            img = _mark(mo, "windows", img, lambda lay: lay,   # kit.house lights 70% of windows in the still
                        dict(kind="twinkle", period_s=5), "water")
        img = shore(img, ink, ss, rng)
        wreck(img, 0.13 * W, 0.955 * H, 0.085 * W, ink)
        for gx, gw in [(0.36, 0.05), (0.48, 0.035), (0.70, 0.06)]:
            gorse(img, gx * W, 0.99 * H, gw * W, ink, rng)
        for tx_, ty_ in ([(0.27, 0.95), (0.31, 0.97), (0.56, 0.96), (0.62, 0.985)] if not night else []):
            thrift(img, tx_ * W, ty_ * H, 0.008 * W, ink)
        cattle(img, 0.82 * W, 0.965 * H, 0.03 * W, ink, face=-1)
        cattle(img, 0.875 * W, 0.975 * H, 0.026 * W, ink, face=-1)
        birch(img, 0.975 * W, 1.0 * H, 0.52 * H, ink, np.random.default_rng(5))
        if not night:
            img = _mark(mo, "gulls", img,
                        lambda lay: layer_gulls(lay, ink, [(0.42 * W, 0.62 * H, 0.012 * W), (0.47 * W, 0.6 * H, 0.009 * W)]),
                        dict(kind="cross", period_s=25, path=dict(dx=-0.4)), "water")
        return img
    return f


def main():
    t0 = time.time()
    sc = T.Scene("ben-nevis", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                 summit_y=FRAME["summit_y"], dmax_km=60, d0=0.5)
    sc.lake = 1.6                                  # sea level in GLO-30 (the probe hit a 3 m tidal flat)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st, land in (("h12.00", DAY, LAND), ("h21.00", NIGHT, LAND_NIGHT)):
            mo = motion.Motion("ben-nevis", hour)
            T.render(sc, st, land, (1280, 820), 2, f"{T.OUT}/ben-nevis-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/ben-nevis.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
