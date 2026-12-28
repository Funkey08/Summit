"""Mount Sinai (Jebel Musa, 2,285 m) from Jebel ed-Deir: the terrain set (STYLE.md), built on _template.py.

From the hermitage slope of Jebel ed-Deir (1,932 m) looking SSW across the Wadi ed-Deir at the lumpy red-granite
massif. No snow (March), no green except the monastery garden. Poster licence (references/mount-sinai/notes.md:
the monastery lies 45 deg right of centre, at the frame edge, deep in the valley): Saint Catherine's is drawn at
the lower right on the wadi floor, seen from above. Camel Path zigzags up the east (left) flank with stone tea
huts; Steps of Repentance in the gully; Holy Trinity chapel + the small mosque on the summit knob. Night: the
classic night ascent (headlamp string, crowd at the summit), the monastery lit; dawn h06.00: sunrise on the top.

Run: TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow --with scipy --with tifffile \
     --with imagecodecs --with pyproj python mount_sinai.py [app] [wall]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, rock, sky  # noqa: E402,F401

PEAK = "mount-sinai"
CULTURE = "middle_eastern"
SUN = "left"

FRAME = dict(fov=50.0, exag=1.05, summit_x=0.62, summit_y=0.30, dmax_km=45, d0=0.25)

LAND = dict(
    treeline=0, forest_slope=0, grass_slope=0.0, grass_below=0,
    snow=dict(line=9000, amp=10, wavelength_m=500, slope_lo=30, slope_max=40, slope_m_per_deg=10,
              sun_az=120, aspect_m=10, seed=3),
    haze_km=[1.2, 3.2, 9.0], lake_tol=0.01, lake_max_m=1, mode=9, min_area=900,
    tone_smooth=dict(k=0.08, mats=[T.ROCK]),
    shade_clean=dict(area=0.02, elong=3.0, lit_area=0.02, mats=[T.ROCK]),
)

# named scene ramps (STYLE.md sec. 2: start from a house ramp, hue-shift toward the photos)
RAMPS = dict(
    noon=dict(rock_sinai=[P.hexrgb("#94636a"), P.hexrgb("#c48670"), P.hexrgb("#e0b29a")],  # salmon granite
              sand=P.ramp("#d8bf98", 3, 0.08, 0.06), dyke=P.hexrgb("#4a3a44"),
              shrub=P.ramp("#8a9478", 3, 0.10, 0.06), cypress=P.RAMPS["noon"]["forest_cedar"]),
    dawn=dict(rock_sinai=[P.hexrgb("#7c4a62"), P.hexrgb("#c46450"), P.hexrgb("#ec9c70")],  # first sun
              sand=P.ramp("#d89a80", 3, 0.08, 0.06), dyke=P.hexrgb("#4a2a40"),
              shrub=P.ramp("#7a7468", 3, 0.10, 0.06), cypress=P.RAMPS["dawn"]["forest_cedar"]),
    night=dict(rock_sinai=[P.hexrgb("#2c2852"), P.hexrgb("#3e3868"), P.hexrgb("#57507e")],
               sand=P.ramp("#55507e", 3, 0.06, 0.04), dyke=P.hexrgb("#1a1838"),
               shrub=P.ramp("#2a2c52", 3, 0.05, 0.04), cypress=P.RAMPS["night"]["forest_cedar"]),
)


def _pal(tod):
    r = RAMPS[tod]["rock_sinai"]
    return dict(snow=list(P.RAMPS[tod]["snow"]), rock=list(r), forest=list(P.RAMPS[tod]["forest_acacia"]),
                grass=list(RAMPS[tod]["sand"]))


DAY = dict(
    sun_az=112, sun_alt=34, tone_edges=[0.50, 0.80],
    sky=[(236, 226, 206)] * 8,
    sky_grad=[(240, 228, 206), (196, 212, 226), (96, 150, 214), (44, 96, 182)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(214, 196, 200), haze_amt=[0.0, 0.18, 0.34, 0.52], snow_haze=0.2,
    pal=_pal("noon"), water=(90, 120, 150), water_mix=0.4, water_dark=0.94, ripple=(240, 240, 230), tod="noon",
)
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=40, moon=(100.0, 32.0, 10.0), moon_xy=(0.84, 0.14)),
                  moon_light=False, tod="night")
NIGHT["tod"] = "night"
DAWN = dict(DAY, sun_az=95, sun_alt=4, tone_edges=[0.40, 0.70], tod="dawn",
            sky_grad=[(252, 196, 150), (240, 166, 150), (150, 140, 190), (64, 74, 150)], sky_stops=[0, 0.12, 0.45, 1],
            haze=(214, 160, 170), haze_amt=[0.0, 0.16, 0.30, 0.46], pal=_pal("dawn"))

BLD = dict(  # building inks (granite walls, lead roof, orange tile, white tower), per time of day
    noon=dict(wall=P.ramp("#b89a7c", 3, 0.10, 0.06), lead=P.ramp("#8a8c94", 3, 0.10, 0.04),
              tile=P.ramp("#c0683c", 3, 0.10, 0.06), white=P.ramp("#ece6da", 3, 0.08, 0.04),
              opening=P.hexrgb("#3a2a2a"), window=None),
    dawn=dict(wall=P.ramp("#c8866c", 3, 0.10, 0.06), lead=P.ramp("#8a7a90", 3, 0.10, 0.04),
              tile=P.ramp("#c85a3c", 3, 0.10, 0.06), white=P.ramp("#f2cfc0", 3, 0.08, 0.04),
              opening=P.hexrgb("#3a2230"), window=(255, 210, 132)),
    night=dict(wall=P.ramp("#8a6e86", 3, 0.08, 0.04), lead=P.ramp("#3a3a66", 3, 0.06, 0.04),
               tile=P.ramp("#5a3a5e", 3, 0.06, 0.04), white=P.ramp("#8c8cbc", 3, 0.07, 0.04),
               opening=P.hexrgb("#16142e"), window=(255, 210, 132)),
)
LIFE = dict(
    noon=dict(camel=P.ramp("#c09a6a", 3, 0.10, 0.06), robe=(238, 234, 226), keff=(200, 60, 56), rug=(196, 70, 40),
              skin=(150, 104, 74), coat=[(220, 70, 50), (60, 110, 170), (236, 200, 60)], bird=(40, 36, 44),
              path=P.hexrgb("#e4d2b2")),
    dawn=dict(camel=P.ramp("#b8785a", 3, 0.10, 0.06), robe=(244, 214, 200), keff=(190, 60, 64), rug=(186, 60, 44),
              skin=(150, 96, 74), coat=[(220, 70, 60), (70, 90, 160), (236, 190, 80)], bird=(50, 36, 54),
              path=P.hexrgb("#e8b49a")),
    night=dict(camel=P.ramp("#4a4270", 3, 0.06, 0.04), robe=(120, 120, 164), keff=(80, 50, 80), rug=(80, 46, 70),
               skin=(70, 56, 80), coat=[(60, 50, 90)] * 3, bird=(20, 20, 40), path=P.hexrgb("#6a6894")),
)


class _D:  # ImageDraw that accepts numpy scalars (PIL on 3.14)
    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def __getattr__(self, k):
        f = getattr(self.d, k)

        def g(xy, *a, **kw):
            xy = [(float(p[0]), float(p[1])) for p in xy] if isinstance(xy[0], (tuple, list)) else [float(v) for v in xy]
            if "fill" in kw and kw["fill"] is not None:
                kw["fill"] = tuple(int(v) for v in kw["fill"])
            return f(xy, *a, **kw)
        return g


def skyline(lab):
    """Per column the first land row (canvas px)."""
    land = lab < T.SKY0
    return np.where(land.any(0), np.argmax(land, 0), lab.shape[0]).astype(np.float32)


# ---------------------------------------------------------------- the massif: dykes, gullies, path, landmarks
def dykes(img, lab, ink, sx, sy, u, crack=None):
    """Black basalt dykes: a few long straight bands cutting the granite (2-3 app px), clipped to land."""
    W, H = img.size
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(9)
    for (x0, y0, x1, y1, w) in [(0.02, 0.10, 0.09, 0.22, 2.6), (0.20, 0.10, 0.27, 0.19, 2.2),
                                (-0.30, 0.22, -0.25, 0.30, 2.2)]:          # a few short basalt dykes
        pts = [(sx + (x0 + (x1 - x0) * t) * W + rng.normal(0, 1.2 * u), sy + (y0 + (y1 - y0) * t) * H)
               for t in np.linspace(0, 1, 6)]
        d.line(pts, fill=255, width=int(w * u))
    m2 = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m2)
    sk = skyline(lab)
    for k in range(26):                          # vertical fracture lines down the hero's domes (2 app px)
        x = sx + rng.normal(0, 0.16) * W
        if not 0 < x < W - 1:
            continue
        top = sk[int(x)] + rng.uniform(8, 60) * u
        if top > 0.72 * H:
            continue
        ln = rng.uniform(40, 110) * u
        pts = [(x + rng.normal(0, 1.0 * u) + 0.08 * t * ln, top + t * ln) for t in np.linspace(0, 1, 5)]
        d.line(pts, fill=255, width=int(3 * u))
    arr = np.asarray(img).copy()
    arr[(np.asarray(m2) > 0) & (lab < T.SKY0)] = crack if crack is not None else ink   # cracks: the shade ink
    arr[(np.asarray(m) > 0) & (lab < T.SKY0)] = ink
    return Image.fromarray(arr)


def dome_skyline(img, lab, R, u, sx, sy):
    """c3: Jebel Musa reads as a cluster of rounded granite domes, not one pyramid. Re-cut the hero's skyline as
    the union of circular dome tops seated on the data skyline (saddles dip between them); land cut away -> the
    sky of that row (sampled at the left edge), sky filled in -> the rock's lit ink. The summit dome keeps the
    summit pixel so the chapel stays seated."""
    from scipy import ndimage as ndi
    W, H = img.size
    sk = ndi.uniform_filter1d(skyline(lab).astype(np.float32), max(3, int(5 * u)))
    arr = np.asarray(img).copy()
    land = lab < T.SKY0
    s_top = float(sk[int(sx)])
    top = np.full(W, np.inf, np.float32)
    xs = np.arange(W, dtype=np.float32)
    rng = np.random.default_rng(31)
    cxs = [sx]
    for side in (-1, 1):
        x = sx
        for k in range(4):
            x += side * rng.uniform(64, 90) * u
            if 0 < x < W - 1:
                cxs.append(x)
    for cx in cxs:
        r = (58 if cx == sx else rng.uniform(46, 70)) * u
        yt = s_top if cx == sx else max(s_top + 10 * u, float(sk[int(cx)]) - 5 * u)
        if yt > 0.62 * H:
            continue
        dx = np.abs(xs - cx)
        q = 0.8 if cx == sx else 0.7                   # flatter shoulder domes (round, not cloud puffs)
        # dome cap (circle) out to 0.8 r, then a straight skirt at the cap's edge slope: the union of domes has
        # saddles, never vertical steps
        e = 0.8 * r
        cap = yt + q * (r - np.sqrt(np.maximum(r * r - np.minimum(dx, e) ** 2, 0)))
        t = cap + np.maximum(dx - e, 0) * q * 1.33
        top = np.minimum(top, t)
    x0, x1 = int(min(cxs) + 30 * u), int(max(cxs) - 30 * u)
    top = np.where(np.isfinite(top), top, sk)
    ramp = np.clip(np.minimum(xs - x0, x1 - xs) / (60 * u), 0, 1)   # blend into the data skyline at the ends
    top = sk + (top - sk) * ramp
    top = ndi.uniform_filter1d(top, max(3, int(9 * u)))
    lit = np.array(R["rock_sinai"][2], np.uint8)
    for c in range(max(0, x0), min(W, x1)):
        if not np.isfinite(top[c]):
            continue
        nt = int(round(top[c]))
        ot = int(sk[c])
        if nt > ot:                                    # cut: land above the new dome top -> sky
            for y in range(ot - 2, nt):
                if 0 <= y < H and land[y, c]:
                    arr[y, c] = arr[y, 2]
        elif nt < ot:                                  # fill: sky under the dome top -> lit granite
            for y in range(nt, ot + 2):
                if 0 <= y < H and not land[y, c]:
                    arr[y, c] = arr[min(H - 1, ot + 4), c] if land[min(H - 1, ot + 4), c] else lit
    return Image.fromarray(arr)


def domes(img, lab, R, u, sx, sy):
    """Jebel Musa is a cluster of rounded granite domes, not a pyramid: under every skyline bump a lit dome cap
    (sun side) with a shade crescent on the far side, and 1-2 exfoliation sheets (concentric arcs) below it in
    the crack ink. Clipped to land; the summit knob gets the cleanest cap."""
    from scipy import ndimage as ndi
    W, H = img.size
    sk = skyline(lab)
    sks = ndi.uniform_filter1d(sk, max(3, int(6 * u)))
    win = int(46 * u)
    lit = Image.new("L", img.size, 0)
    shd = Image.new("L", img.size, 0)
    crk = Image.new("L", img.size, 0)
    dl, ds, dc = ImageDraw.Draw(lit), ImageDraw.Draw(shd), ImageDraw.Draw(crk)
    for x in range(win, W - win, int(4 * u)):
        seg = sks[x - win:x + win]
        if sks[x] > seg.min() + 0.5 or sks[x] > 0.66 * H:
            continue
        drop = min(sks[x - win], sks[x + win]) - sks[x]
        if drop < 10 * u:
            continue
        r = min(win, drop * 1.6)
        y = sks[x]
        dl.ellipse([x - r, y - 0.02 * r, x + r * 0.55, y + r * 0.9], fill=255)
        ds.chord([x - r * 0.1, y - 0.02 * r, x + r * 1.05, y + r * 1.0], -80, 80, fill=255)
        for k, f in enumerate((1.25, 1.7)):
            dc.arc([x - r * f, y + r * 0.15 * k, x + r * f, y + r * (0.9 + 0.55 * f)], 200, 330, fill=255,
                   width=int(3 * u))
    land = lab < T.SKY0
    arr = np.asarray(img).copy()
    rk = R["rock_sinai"]
    arr[(np.asarray(lit) > 0) & land] = rk[2]
    arr[(np.asarray(shd) > 0) & land] = rk[0]
    arr[(np.asarray(crk) > 0) & land] = P.mix(rk[0], R["dyke"], 0.35)
    return Image.fromarray(arr)


def sand_gullies(img, lab, R, u, sx):
    """Pale sand-filled gullies (notes: 'gullies are full of pale sand-coloured scree'): from each skyline saddle
    between two domes a narrow scree tongue (tlib.rock.apron in the sand ramp) runs down the face."""
    from scipy import ndimage as ndi
    W, H = img.size
    sk = ndi.uniform_filter1d(skyline(lab), max(3, int(8 * u)))
    win = int(50 * u)
    xs = []
    for x in range(win, W - win, int(4 * u)):
        seg = sk[x - win:x + win]
        if sk[x] >= seg.max() - 0.5 and sk[x] - min(sk[x - win], sk[x + win]) > 8 * u and sk[x] < 0.62 * H:
            if not xs or x - xs[-1] > 2 * win:
                xs.append(x)
    land = lab < T.SKY0
    lay = img.copy()
    for i, x in enumerate(xs[:5]):
        y0 = sk[x] + 10 * u
        rock.apron(lay, x, y0, y0 + (90 + 30 * (i % 2)) * u, 2.5 * u, R["sand"], seed=20 + i)
    arr, la = np.asarray(img).copy(), np.asarray(lay)
    arr[land] = la[land]
    return Image.fromarray(arr), xs


def camel_path(sx, sy, W, H):
    """The Camel Path: from the wadi at the lower left, zigzags up the east (left) flank to Elijah's Basin,
    then the last 750 steps up the summit knob. Points in canvas px, bottom -> top."""
    pts = [(0.30, 0.86), (0.36, 0.80), (0.31, 0.75), (0.38, 0.70), (0.33, 0.655), (0.41, 0.615), (0.37, 0.57),
           (0.45, 0.535), (0.42, 0.50), (0.50, 0.47), (0.535, 0.43), (0.565, 0.385), (0.60, 0.345)]
    out = []
    for fx, fy in pts:
        out.append((fx * W, fy * H))
    out.append((sx - 0.006 * W, sy + 0.012 * H))
    return out


def draw_path(img, pts, ink, u):
    d = _D(img)
    for a, b in zip(pts[:-1], pts[1:]):
        d.line([a, b], fill=ink, width=int(2.6 * u))
    # Steps of Repentance: a broken dotted stair up the gully from the right (monastery side) to Elijah's Basin
    # c3: the long straight pale line read as a scratch from the summit: now short broken flights that wind up
    # the gully (switchbacks every ~25 px, gaps between flights), ending well below the basin
    x0, y0 = pts[9]
    W_, H_ = img.size
    rng = np.random.default_rng(17)
    for k in range(11):
        t0, t1 = k / 11.0, (k + 0.62) / 11.0
        xa = x0 + 0.20 * W_ * (1 - t0) ** 1.3 + (9 if k % 2 else -9) * u
        xb = x0 + 0.20 * W_ * (1 - t1) ** 1.3 + (-9 if k % 2 else 9) * u
        ya, yb = y0 + 0.27 * H_ * (1 - t0), y0 + 0.27 * H_ * (1 - t1)
        d.line([(xa, ya), (xb, yb)], fill=ink, width=int(2 * u))


def tea_hut(img, x, base, w, B, night_, lit_out):
    """Rough stone tea hut with a flat plank roof and a striped awning (the Camel Path's Bedouin cafés)."""
    d = _D(img)
    h = w * 0.55
    d.rectangle([x - w / 2, base - h, x + w / 2, base], fill=B["wall"][2])
    d.rectangle([x + w * 0.1, base - h, x + w / 2, base], fill=B["wall"][0])
    d.rectangle([x - w * 0.6, base - h - w * 0.12, x + w * 0.6, base - h], fill=B["lead"][0])
    d.rectangle([x - w * 0.25, base - h * 0.6, x - w * 0.05, base], fill=B["opening"] if not night_ else B["window"])
    if night_:
        lit_out.append((x - w * 0.25, base - h * 0.6, x - w * 0.05, base))


def summit_chapel(img, sx, sy, u, B, night_, lit_out):
    """Holy Trinity chapel (granite, gable roof, small belfry) and the small mosque beside it on the knob."""
    u = u * 1.45                                   # poster scale: the summit landmark must read at 1280
    d = _D(img)
    w, h = 16 * u, 8 * u
    x0 = sx - w * 0.9
    base = sy + 3.0 * u
    d.rectangle([x0, base - h, x0 + w, base], fill=B["wall"][2])
    d.rectangle([x0 + w * 0.65, base - h, x0 + w, base], fill=B["wall"][0])
    d.polygon([(x0 - u, base - h), (x0 + w + u, base - h), (x0 + w * 0.75, base - h - 4 * u),
               (x0 + w * 0.25, base - h - 4 * u)], fill=B["lead"][1])
    d.rectangle([x0 + w * 0.08, base - h - 8 * u, x0 + w * 0.22, base - h], fill=B["white"][2])   # belfry
    d.rectangle([x0 + w * 0.13 - 0.6 * u, base - h - 11 * u, x0 + w * 0.17 + 0.6 * u, base - h - 8 * u],
                fill=B["white"][0])
    # mosque: a small flat-roofed block with a stub minaret
    mx = x0 + w + 2.0 * u
    d.rectangle([mx, base - 6 * u, mx + 9 * u, base], fill=B["wall"][1])
    d.rectangle([mx + 6.5 * u, base - 6 * u, mx + 9 * u, base], fill=B["wall"][0])
    d.rectangle([mx + 1 * u, base - 10 * u, mx + 3.2 * u, base - 6 * u], fill=B["white"][1])
    if night_:
        for wx in (x0 + w * 0.35, x0 + w * 0.5):
            d.rectangle([wx, base - h * 0.6, wx + 2 * u, base - h * 0.3], fill=B["window"])
            lit_out.append((wx, base - h * 0.6, wx + 2 * u, base - h * 0.3))


# ---------------------------------------------------------------- the wadi and the monastery (lower right)
def wadi(img, W, H, S, u):
    """The sandy Wadi ed-Deir floor at the lower right, seen from above: a pale wedge with a darker edge."""
    d = _D(img)
    top = lambda x: H * (0.775 - 0.03 * (x / W - 0.62) / 0.38)       # noqa: E731
    pts = [(0.60 * W, H * 0.80)] + [(x, top(x)) for x in np.linspace(0.62 * W, W, 12)] + [(W, H * 0.90), (0.66 * W, H * 0.90)]
    d.polygon(pts, fill=S[1])
    d.polygon([(0.60 * W, H * 0.80)] + [(x, top(x) + 3 * u) for x in np.linspace(0.62 * W, W, 12)] +
              [(W, top(W) + 6 * u), (0.62 * W, H * 0.805)], fill=S[2])
    return top


def wadi_lip(img, top, W, H, rk, u, rng):
    """The talus where the massif meets the wadi floor: a broken band of boulders along the floor's back edge
    (lit tops toward the sun, shade sides), so the sand lies IN the valley instead of floating as a plate."""
    d = _D(img)
    x = 0.60 * W
    while x < W:
        r = rng.uniform(7, 17) * u
        y = top(x) + rng.uniform(-2, 7) * u
        d.ellipse([x - r, y - r * 0.9, x + r, y + r * 0.5], fill=rk[1])
        d.chord([x - r, y - r * 0.9, x + r, y + r * 0.5], -70, 110, fill=rk[0])
        d.ellipse([x - r * 0.8, y - r * 0.85, x + r * 0.1, y - r * 0.35], fill=rk[2])
        x += r * rng.uniform(1.4, 3.6) + (rng.uniform(20, 60) * u if rng.random() < 0.3 else 0)
    # the slope edge on the left: the near granite spills into the sand as a rounded, bouldery tongue
    ys = np.linspace(top(0.6 * W) - 2 * u, H * 0.90, 9)
    edge = [(0.60 * W + (0.035 * W) * np.sin((y - ys[0]) / (ys[-1] - ys[0]) * 2.6) + rng.uniform(-3, 3) * u, y)
            for y in ys]
    d.polygon([(0.59 * W, ys[0])] + edge + [(0.57 * W, H * 0.90)], fill=rk[1])
    for (ex, ey) in edge[1:-1:2]:
        r = rng.uniform(6, 11) * u
        d.ellipse([ex - r, ey - r * 0.9, ex + r, ey + r * 0.4], fill=rk[0])
        d.ellipse([ex - r, ey - r * 0.88, ex + r * 0.4, ey + r * 0.25], fill=rk[1])
        d.ellipse([ex - r * 0.8, ey - r * 0.85, ex, ey - r * 0.35], fill=rk[2])


def monastery(img, cx, base, w, B, R, sun, night_, lit_out, rng):
    """Saint Catherine's: battered granite fortress walls (seen from above, the far wall higher on the slope),
    the basilica's grey lead gable, the orange-tiled north wing, the white bell tower and the minaret side by
    side, and the dark cypress garden spilling out at the left (the only green in the scene)."""
    d = _D(img)
    s = w / 150.0
    x0, x1 = cx - w / 2, cx + w / 2
    hf = 22 * s                     # front wall height
    depth = 26 * s                  # courtyard depth seen from above
    # garden first (behind/left): cypress spires + olive domes
    for k in range(9):
        gx = x0 - 34 * s + k * 5.2 * s + rng.uniform(-1, 1) * s
        gb = base - depth * 0.4 + rng.uniform(-3, 3) * s
        forests.tree(d.d, gx, gb, (26 + rng.uniform(0, 14)) * s, "cypress", R["cypress"], sun=sun, rng=rng, s=s)
    for k in range(4):
        ox = x0 - 30 * s + k * 9 * s + rng.uniform(-2, 2) * s
        ob = base + 2 * s + rng.uniform(-4, 3) * s
        rr = rng.uniform(3.0, 5.0) * s
        d.ellipse([ox - rr, ob - 1.7 * rr, ox + rr, ob], fill=R["shrub"][0])
        d.ellipse([ox - rr * 0.9, ob - 1.7 * rr, ox + rr * 0.25, ob - 0.6 * rr], fill=R["shrub"][1])
    # far wall (top of the enclosure), then the courtyard roofs, then the front wall
    d.polygon([(x0 + 4 * s, base - hf - depth), (x1 - 4 * s, base - hf - depth - 3 * s),
               (x1 - 4 * s, base - hf - depth + 6 * s), (x0 + 4 * s, base - hf - depth + 7 * s)], fill=B["wall"][1])
    d.rectangle([x0 + 6 * s, base - hf - depth + 6 * s, x1 - 6 * s, base - hf], fill=B["wall"][2])   # courtyard
    # north wing: orange tiles along the back
    d.rectangle([x0 + 10 * s, base - hf - depth + 4 * s, x0 + 70 * s, base - hf - depth + 12 * s], fill=B["tile"][1])
    d.rectangle([x0 + 10 * s, base - hf - depth + 10 * s, x0 + 70 * s, base - hf - depth + 13 * s], fill=B["tile"][0])
    # basilica: long grey lead gable, lit and shade planes
    bx0, bx1, by = x0 + 40 * s, x0 + 112 * s, base - hf - 6 * s
    d.polygon([(bx0, by), (bx1, by), (bx1 - 3 * s, by - 9 * s), (bx0 + 3 * s, by - 9 * s)], fill=B["lead"][2])
    d.polygon([(bx0, by), (bx1, by), (bx1 - 2 * s, by - 4 * s), (bx0 + 2 * s, by - 4 * s)], fill=B["lead"][0])
    # bell tower (white, at the basilica's west end) and the minaret beside it
    tx = bx0 + 6 * s
    d.rectangle([tx - 4 * s, by - 30 * s, tx + 4 * s, by], fill=B["white"][2])
    d.rectangle([tx + 1.5 * s, by - 30 * s, tx + 4 * s, by], fill=B["white"][0])
    d.polygon([(tx - 5 * s, by - 30 * s), (tx + 5 * s, by - 30 * s), (tx, by - 38 * s)], fill=B["lead"][1])
    d.rectangle([tx - 1.2 * s, by - 26 * s, tx + 1.2 * s, by - 22 * s], fill=B["opening"])
    mx = tx + 16 * s
    d.rectangle([mx - 2.4 * s, by - 26 * s, mx + 2.4 * s, by], fill=B["white"][1])
    d.rectangle([mx - 3.4 * s, by - 26 * s, mx + 3.4 * s, by - 24 * s], fill=B["white"][2])
    d.polygon([(mx - 2.4 * s, by - 26 * s), (mx + 2.4 * s, by - 26 * s), (mx, by - 31 * s)], fill=B["white"][2])
    # a few garden cypresses inside the walls
    for gx in (x1 - 30 * s, x1 - 22 * s, x1 - 16 * s):
        forests.tree(d.d, gx, base - hf - 2 * s, 24 * s, "cypress", R["cypress"], sun=sun, rng=rng, s=s)
    # front wall: battered granite with a darker sun-shade return at the right and a buttress rhythm
    d.polygon([(x0, base), (x1, base), (x1 - 3 * s, base - hf), (x0 + 3 * s, base - hf)], fill=B["wall"][1])
    d.polygon([(x1 - 14 * s, base), (x1, base), (x1 - 3 * s, base - hf), (x1 - 14 * s, base - hf)], fill=B["wall"][0])
    d.rectangle([x0 + 3 * s, base - hf, x1 - 3 * s, base - hf + 2.2 * s], fill=B["wall"][2])    # wall walk lit
    for k in range(5):
        bx = x0 + (18 + k * 26) * s
        d.rectangle([bx, base - hf, bx + 3 * s, base], fill=B["wall"][0])
    # small gate + windows
    d.rectangle([cx - 6 * s, base - 9 * s, cx - 1 * s, base], fill=B["opening"])
    wins = [(x0 + 30 * s, base - 16 * s), (x0 + 62 * s, base - 15 * s), (x0 + 92 * s, base - 17 * s),
            (x0 + 116 * s, base - 14 * s), (bx0 + 30 * s, by - 3 * s), (bx0 + 50 * s, by - 3 * s)]
    for i, (wx, wy) in enumerate(wins):
        on = night_ and i % 4 != 3
        d.rectangle([wx, wy, wx + 2.4 * s, wy + 3.6 * s], fill=B["window"] if on else B["opening"])
        if on:
            lit_out.append((wx, wy, wx + 2.4 * s, wy + 3.6 * s))
    d.rectangle([x0 - 2 * s, base, x1 + 2 * s, base + 2.5 * s], fill=B["opening"])     # dark foot


# ---------------------------------------------------------------- near ground: granite slabs, shrubs, life
def near_slabs(img, W, H, R, u, rng):
    """Jebel ed-Deir's own pink granite: a big rounded slab across the foot (calm, one dark ink at the very
    bottom), boulders on it with lit tops and shade sides; dark dyke cracks."""
    d = _D(img)
    rk = R["rock_sinai"]
    top = lambda x: H * (0.90 - 0.035 * np.sin(x / W * 3.2 + 0.4) - 0.02 * (x / W))   # noqa: E731
    xs = np.linspace(0, W, 40)
    d.polygon([(0, H)] + [(x, top(x)) for x in xs] + [(W, H)], fill=rk[1])
    d.polygon([(0, H)] + [(x, top(x) + 0.035 * H) for x in xs] + [(W, H)], fill=rk[0])
    for bx, bw, bh in [(0.04, 0.10, 0.07), (0.15, 0.06, 0.04), (0.88, 0.09, 0.08), (0.97, 0.07, 0.10)]:
        x, w, h = bx * W, bw * W, bh * H
        b = top(x) + 0.01 * H
        d.ellipse([x - w / 2, b - h, x + w / 2, b + h * 0.3], fill=rk[0])                  # shade body
        d.ellipse([x - w / 2, b - h * 0.98, x + w * 0.28, b + h * 0.25], fill=rk[1])        # crescent left in shade
        d.ellipse([x - w * 0.44, b - h * 0.95, x + w * 0.08, b - h * 0.4], fill=rk[2])       # sunlit cap
    # granite exfoliation: a few long shallow crack arcs across the near slab (above the calm foot rows)
    crack = P.mix(rk[0], R["dyke"], 0.25)
    for cx, cy, rw, a0, a1 in [(0.30, 0.935, 0.20, 200, 290), (0.62, 0.945, 0.16, 215, 320), (0.86, 0.93, 0.12, 205, 300)]:
        d.arc([cx * W - rw * W, cy * H - 0.05 * H, cx * W + rw * W, cy * H + 0.05 * H], a0, a1, fill=crack,
              width=int(3 * u))
    # a rock garden on the middle slope behind the camels (boulders in two sizes, grounded by a shade foot)
    for bx, by, br in [(0.58, 0.845, 16), (0.615, 0.852, 10), (0.25, 0.85, 12), (0.73, 0.84, 9), (0.205, 0.856, 8)]:
        x, y, r = bx * W, by * H, br * u
        d.ellipse([x - r * 1.3, y - r * 0.2, x + r * 1.3, y + r * 0.35], fill=rk[0])
        d.ellipse([x - r, y - r * 1.2, x + r, y + r * 0.2], fill=rk[0])
        d.ellipse([x - r, y - r * 1.2, x + r * 0.45, y + r * 0.1], fill=rk[1])
        d.ellipse([x - r * 0.8, y - r * 1.15, x + r * 0.05, y - r * 0.55], fill=rk[2])
    return top


def retama(img, x, base, h, ramp, rng):
    """Retama raetam: a loose fountain of grey-green whippy stems (no round blob)."""
    d = _D(img)
    for k in range(13):
        a = (k / 12.0 - 0.5) * 1.5 + rng.uniform(-0.08, 0.08)
        L = h * rng.uniform(0.7, 1.0)
        ex, ey = x + np.sin(a) * L * 0.6, base - np.cos(a) * L
        d.line([(x, base), (ex, ey)], fill=ramp[k % 2], width=max(2, int(h * 0.05)))
    d.ellipse([x - h * 0.15, base - h * 0.12, x + h * 0.15, base + h * 0.02], fill=ramp[0])


def camel(img, x, base, h, C, rug, face=1, sitting=False):
    """Dromedary in side view: one hump, long curved neck, a draped red rug. h = hump height (canvas px).
    Far legs in the shade ink, body mid, a lit sliver along the back; seated camels couched with folded legs."""
    d = _D(img)
    P_ = lambda pts: [(x + face * px * h, base + py * h) for px, py in pts]   # noqa: E731
    if sitting:
        d.polygon(P_([(-0.62, 0), (-0.64, -0.22), (-0.48, -0.42), (-0.14, -0.62), (0.12, -0.60), (0.36, -0.42),
                      (0.52, -0.22), (0.56, 0)]), fill=C[1])
        d.polygon(P_([(0.40, -0.30), (0.62, -0.46), (0.74, -0.74), (0.86, -0.84), (0.98, -0.80), (0.98, -0.73),
                      (0.84, -0.70), (0.72, -0.48), (0.54, -0.20)]), fill=C[1])
        d.polygon(P_([(-0.40, -0.48), (-0.14, -0.62), (0.12, -0.60), (0.22, -0.36), (-0.36, -0.30)]), fill=rug)
        d.polygon(P_([(-0.30, -0.36), (0.18, -0.40), (0.20, -0.34), (-0.30, -0.30)]), fill=(236, 200, 90) if C[1][0] > 90 else rug)
        d.polygon(P_([(-0.62, 0), (-0.60, -0.10), (0.50, -0.10), (0.56, 0)]), fill=C[0])
        return
    for lx, dx in ((-0.40, -0.04), (0.30, 0.02)):              # far legs (shade)
        d.line(P_([(lx + 0.06, -0.62), (lx + 0.04 + dx, -0.32), (lx + 0.06 + dx, 0)]), fill=C[0], width=max(2, int(h * 0.07)))
    d.polygon(P_([(-0.56, -0.70), (-0.42, -0.94), (-0.12, -1.18), (0.12, -1.12), (0.30, -0.94), (0.44, -0.84),
                  (0.42, -0.66), (0.26, -0.58), (-0.40, -0.58), (-0.56, -0.64)]), fill=C[1])
    d.polygon(P_([(0.34, -0.90), (0.56, -0.84), (0.72, -0.96), (0.80, -1.20), (0.92, -1.30), (1.06, -1.26),
                  (1.08, -1.18), (0.92, -1.15), (0.84, -1.02), (0.66, -0.76), (0.42, -0.70)]), fill=C[1])
    d.line(P_([(-0.40, -0.98), (-0.12, -1.18), (0.12, -1.12)]), fill=C[2], width=max(2, int(h * 0.04)))
    for lx, dx in ((-0.34, 0.03), (0.36, -0.02)):              # near legs (mid)
        d.line(P_([(lx, -0.62), (lx + dx, -0.32), (lx + dx * 1.6, 0)]), fill=C[1], width=max(2, int(h * 0.08)))
    d.line(P_([(-0.56, -0.70), (-0.62, -0.44)]), fill=C[0], width=max(2, int(h * 0.03)))           # tail
    d.polygon(P_([(-0.26, -1.08), (0.14, -1.10), (0.24, -0.76), (-0.30, -0.74)]), fill=rug)         # rug
    d.polygon(P_([(-0.28, -0.82), (0.22, -0.84), (0.23, -0.78), (-0.29, -0.76)]), fill=(236, 200, 90) if C[1][0] > 90 else rug)


def bedouin(img, x, base, h, L):
    """A Jebeliya guide: white robe, red-checked keffiyeh."""
    d = _D(img)
    d.polygon([(x - h * 0.2, base), (x + h * 0.2, base), (x + h * 0.12, base - h * 0.72), (x - h * 0.12, base - h * 0.72)],
              fill=L["robe"])
    d.ellipse([x - h * 0.11, base - h * 0.95, x + h * 0.11, base - h * 0.72], fill=L["skin"])
    d.polygon([(x - h * 0.14, base - h * 0.8), (x + h * 0.14, base - h * 0.8), (x + h * 0.1, base - h * 1.0),
               (x - h * 0.1, base - h * 1.0)], fill=L["keff"])
    d.polygon([(x - h * 0.14, base - h * 0.8), (x - h * 0.2, base - h * 0.55), (x - h * 0.1, base - h * 0.62)],
              fill=L["keff"])


def acacia(img, x, base, h, ramp):
    """Acacia raddiana: a thin forked trunk under a flat layered umbrella crown."""
    d = _D(img)
    d.line([(x, base), (x - h * 0.06, base - h * 0.55)], fill=(70, 54, 48) if ramp[0][0] > 40 else (20, 18, 38),
           width=max(2, int(h * 0.05)))
    d.line([(x - h * 0.05, base - h * 0.5), (x - h * 0.3, base - h * 0.82)], fill=(70, 54, 48) if ramp[0][0] > 40 else (20, 18, 38),
           width=max(2, int(h * 0.035)))
    d.line([(x - h * 0.05, base - h * 0.5), (x + h * 0.22, base - h * 0.86)], fill=(70, 54, 48) if ramp[0][0] > 40 else (20, 18, 38),
           width=max(2, int(h * 0.035)))
    d.ellipse([x - h * 0.62, base - h * 1.02, x + h * 0.52, base - h * 0.80], fill=ramp[0])
    d.ellipse([x - h * 0.58, base - h * 1.06, x + h * 0.40, base - h * 0.88], fill=ramp[1])
    d.ellipse([x - h * 0.5, base - h * 1.08, x + h * 0.05, base - h * 0.96], fill=ramp[2])


def layer_birds(lay, pts, ink):
    for x, y, s in pts:
        life.bird(lay, x, y, s, ink)
    return lay


# ---------------------------------------------------------------- the scene
def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    R, B, L = RAMPS[tod], BLD[tod], LIFE[tod]

    def f(img, sc, lab, ss):
        W, H = img.size
        u = W / 1280.0
        rng = np.random.default_rng(5)
        sx, sy = sc.summit_x * W, sc.summit_y * H
        sc.paint_base = np.asarray(img).copy()
        lit = []
        # domes(): tried at 05:00, the caps read as small hats on the bumps; kept out
        # sand_gullies(): tried 05:03, the aprons read as pale ghost cones; kept out
        # c3: the dyke/fracture strokes read as scratches (audit): dropped; the domes are cut into the skyline
        img = dome_skyline(img, lab, R, u, sx, sy)
        # the path, huts, the summit
        pts = camel_path(sx, sy, W, H)
        draw_path(img, pts, L["path"], u)
        for i in (2, 6, 10):
            tea_hut(img, pts[i][0] + 8 * u, pts[i][1] + 2 * u, 17 * u, B, is_night, lit)
        summit_chapel(img, sx, sy, u, B, is_night, lit)
        # the wadi and the monastery at the lower right (poster licence: real bearing at the frame edge)
        wtop = wadi(img, W, H, R["sand"], u)
        wadi_lip(img, wtop, W, H, R["rock_sinai"], u, np.random.default_rng(12))
        monastery(img, 0.80 * W, wtop(0.80 * W) + 30 * u, 165 * u, B, R, SUN, is_night, lit, rng)
        # pilgrims on the path (day) / the night ascent's headlamps
        if is_night or tod == "dawn":
            lay = mo.layer(img)
            hl = []
            for a, b in zip(pts[:-1], pts[1:]):
                n = int(rng.integers(2, 6))
                for k in range(n):
                    t = rng.random()
                    hl.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 1.5 * u))
            if tod == "dawn":
                hl = [p for p in hl if p[1] < H * 0.5][::2]
            for k in range(14):                                   # the crowd at the summit waiting for sunrise
                hl.append((sx - 22 * u + k * 3.2 * u, sy + 6 * u + (k % 3) * 1.2 * u))
            night.headlamps(lay, hl)
            img = mo.mark("headlamps", lay, img, dict(kind="blink", period_s=3, path=dict(along="Camel Path")),
                          depth="hero")
        else:
            for i, (k, c) in enumerate([(4, 0), (7, 1), (11, 2)]):
                a, b = pts[k], pts[k + 1]
                life.person(img, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 9 * u, L["coat"][c], skin=L["skin"],
                            face=1 if b[0] > a[0] else -1)
        # near ground
        ntop = near_slabs(img, W, H, R, u, rng)
        for rx, rh in [(0.22, 46), (0.27, 30), (0.52, 38), (0.70, 28)]:
            retama(img, rx * W, ntop(rx * W) + 6 * u, rh * u, R["shrub"], rng)
        acacia(img, 0.11 * W, ntop(0.11 * W) + 4 * u, 120 * u, R["shrub"])
        camel(img, 0.38 * W, ntop(0.38 * W) + 10 * u, 58 * u, L["camel"], L["rug"], face=-1)
        camel(img, 0.46 * W, ntop(0.46 * W) + 12 * u, 46 * u, L["camel"], L["rug"], face=1, sitting=True)
        bedouin(img, 0.415 * W, ntop(0.415 * W) + 11 * u, 50 * u, L)
        if is_night:                       # the guide's lantern on the rock beside the camels (warm, flat glow)
            d_ = _D(img)
            lx, ly = 0.437 * W, ntop(0.437 * W) + 10 * u
            d_.ellipse([lx - 16 * u, ly - 22 * u, lx + 16 * u, ly + 4 * u], fill=night.GLOW)
            d_.rectangle([lx - 3 * u, ly - 9 * u, lx + 3 * u, ly], fill=night.LAMP)
            d_.rectangle([lx - 3.5 * u, ly - 11 * u, lx + 3.5 * u, ly - 9 * u], fill=(30, 26, 46))
        if is_night:
            night.glows(img, lit, k=1.2)
            lay = mo.layer(img)
            d = ImageDraw.Draw(lay)
            for (a, b_, c, e) in lit:
                d.rectangle([a, b_, c, e], fill=tuple(B["window"]) + (255,))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=5), depth="middle")
            lay = mo.layer(img)
            smask = lab >= T.SKY0
            smask[: int(0.30 * H), : int(0.45 * W)] = False             # the title box stays calm
            sky.stars(lay, smask, 70, (240, 236, 220), seed=4)
            img = mo.mark("bright-stars", lay, img, dict(kind="twinkle", period_s=4), depth="sky")
        else:
            lay = mo.layer(img)
            layer_birds(lay, [(0.74 * W, 0.16 * H, 12 * u), (0.78 * W, 0.19 * H, 9 * u), (0.82 * W, 0.15 * H, 10 * u)],
                        L["bird"])
            img = mo.mark("ravens", lay, img, dict(kind="cross", period_s=30, path=dict(dx=-0.5)), depth="sky")
            lay = mo.layer(img)
            hx, hy = pts[6][0] + 8 * u, pts[6][1] - 6 * u
            life.smoke(lay, hx, hy, 26 * u, (236, 230, 222), seed=3)
            img = mo.mark("tea-hut-smoke", lay, img, dict(kind="smoke", period_s=4), depth="hero")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT), ("h06.00", DAWN)]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
