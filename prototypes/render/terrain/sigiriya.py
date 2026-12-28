"""Sigiriya (Lion Rock) from the western entrance of the water gardens, as a terrain screen-print poster.

references/sigiriya/notes.md + ref-1..6: an isolated sheer rock 180-200 m high, broader than tall (~2.2:1 with
its skirt), flat treed top, bulging overhanging walls, a rounded prow at the north (left) end and rounded
shoulders stepping down at the south (right) end; warm grey-brown gneiss with black water streaks under every
overhang, rust-orange flaked patches, and the orange-pink Mirror Wall gallery a third of the way up the cliff.
A low dense canopy skirt (boulder garden) at its foot; in front the formal water gardens: a straight red
laterite path on the axis, mown lawns, sunken brick-lined pools, rain trees, mangoes and palms.
_culture/notes.md: water-garden pools, macaques, frangipani, palms, egrets, white dagobas.

The DEM (30 m) smears a 1-km-away rock into a hill, so the cast supplies only the sky, the flat forest horizon
and the camera (the trail export projects onto it); the rock is painted as straight/rounded-edged planes
anchored on the summit pixel (half_dome.recompose's method), the skirt and the gardens over the flat plain.

Motion layers (each in its own function, see MOTION): cloud drift, pool shimmer, egrets flying, palm fronds.

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python sigiriya.py [app] [wall] [dawn]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import motion, palettes as P  # noqa: E402

FRAME = dict(fov=44.0, exag=1.0, summit_x=0.60, summit_y=0.33)

LAND = dict(treeline=2000, forest_slope=89, grass_slope=0, grass_below=0,
            haze_km=[1.5, 4.0, 10.0], mode=9, min_area=3000, flat_tone={2: 1})

# ---------------------------------------------------------------- palettes (place colours per time of day)
DAY = dict(
    # dry-season morning, clear (ref-5): humid white haze at the horizon to tropical blue
    sun_az=150, sun_alt=58, tone_edges=[0.5, 0.82],
    sky=[(238, 238, 228), (214, 226, 232), (178, 206, 230), (146, 186, 226), (116, 164, 218),
         (92, 142, 208), (72, 124, 198), (58, 108, 190)],
    sky_grad=[(238, 236, 224), (190, 214, 230), (110, 162, 216), (52, 104, 188)], sky_stops=[0, 0.1, 0.45, 1],
    haze=(196, 208, 206), haze_amt=[0.0, 0.25, 0.4, 0.55], snow_haze=0.1,
    pal=dict(rock=[(118, 104, 96), (162, 142, 124), (206, 186, 160)],
             forest=[(52, 92, 58), (70, 112, 64), (94, 132, 72)],
             grass=[(52, 92, 58), (70, 112, 64), (94, 132, 72)]),
    ink=dict(
        rock_mid=(158, 136, 118), rock_lit=(206, 186, 158), rock_shade=(112, 96, 92), rock_dark=(70, 60, 60),
        rock_orange=(190, 124, 84), mirror=(218, 148, 112), mirror_shade=(150, 104, 90),
        far_forest=[(150, 176, 150), (110, 146, 104)],
        top_tree=(46, 78, 48), skirt=[(34, 74, 46), (52, 98, 54), (86, 128, 64)],
        garden_tree=[(30, 66, 42), (48, 92, 50), (80, 124, 58)], trunk=(84, 64, 54),
        lawn=[(112, 150, 66), (128, 166, 74), (98, 136, 60)], path=(204, 124, 80), path_edge=(176, 100, 66),
        brick=(140, 74, 56), brick_top=(174, 102, 74), brick_dark=(96, 50, 44),
        water=(124, 170, 170), water_far=(150, 196, 204), glint=(236, 244, 240),
        palm=[(40, 84, 52), (74, 120, 60)], frangi=(246, 240, 226), frangi_eye=(246, 200, 90),
        stupa=(244, 242, 234), stupa_shade=(200, 202, 204), stupa_gold=(214, 170, 80),
        people=[(232, 168, 60), (206, 70, 60), (240, 236, 226), (60, 110, 170)], skin=(120, 80, 60),
        monkey=(150, 120, 96), egret=(250, 250, 246), egret_shade=(200, 204, 210), beak=(232, 180, 60),
        cloud=[(250, 250, 248), (222, 228, 236)], lamp=None),
)

NIGHT = T.moonlit_indigo(dict(DAY, stars=True, n_stars=110, moon=(240.0, 40.0, 10.0), moon_xy=(0.86, 0.13),
                              moon_light=False))
NIGHT["ink"] = dict(
    rock_mid=(70, 70, 130), rock_lit=(150, 150, 206), rock_shade=(48, 48, 102), rock_dark=(30, 30, 72),
    rock_orange=(96, 80, 132), mirror=(170, 140, 168), mirror_shade=(110, 92, 140),
    far_forest=[(40, 42, 92), (26, 30, 66)],
    top_tree=(16, 18, 44), skirt=[(14, 16, 42), (22, 26, 58), (36, 40, 82)],
    garden_tree=[(10, 12, 32), (18, 20, 48), (30, 34, 72)], trunk=(20, 18, 40),
    lawn=[(30, 36, 70), (36, 42, 80), (26, 30, 60)], path=(92, 76, 112), path_edge=(70, 58, 96),
    brick=(48, 38, 76), brick_top=(70, 58, 100), brick_dark=(28, 22, 52),
    water=(36, 40, 96), water_far=(58, 58, 128), glint=(236, 232, 210),
    palm=[(10, 12, 32), (24, 28, 62)], frangi=(170, 170, 210), frangi_eye=(170, 160, 150),
    stupa=(204, 206, 240), stupa_shade=(118, 120, 180), stupa_gold=(160, 140, 130),
    people=[(120, 90, 90), (90, 60, 80), (150, 150, 180), (60, 70, 120)], skin=(50, 40, 60),
    monkey=(60, 54, 80), egret=(200, 204, 236), egret_shade=(140, 144, 190), beak=(150, 130, 110),
    cloud=[(120, 118, 184), (92, 90, 160)], lamp=(255, 206, 130), lamp_glow=(120, 96, 110),
)

DAWN = dict(DAY, sun_az=100, sun_alt=8,
            sky_grad=[(252, 214, 170), (240, 190, 170), (160, 160, 200), (70, 92, 160)], sky_stops=[0, 0.12, 0.45, 1],
            sky=[(252, 214, 170)] + DAY["sky"][1:], haze=(220, 190, 180))
DAWN["ink"] = dict(DAY["ink"],
                   rock_mid=(150, 112, 112), rock_lit=(196, 150, 130), rock_shade=(108, 84, 100),
                   rock_dark=(70, 52, 70), rock_orange=(180, 104, 80), mirror=(214, 136, 116),
                   skirt=[(30, 54, 50), (44, 72, 56), (70, 96, 66)],
                   far_forest=[(196, 170, 176), (130, 130, 130)],
                   garden_tree=[(28, 48, 44), (40, 66, 50), (64, 92, 60)],
                   lawn=[(96, 124, 72), (110, 138, 80), (84, 112, 64)], path=(200, 120, 92),
                   water=(196, 170, 170), water_far=(226, 196, 180),
                   cloud=[(252, 222, 196), (226, 176, 170)])

# ---- onto the library (STYLE.md sec. 2): the rock from the house rock_gneiss ramp (hue-shifted toward the photos'
# warm grey-orange by name), every canopy from forest_tropical; the far forest a hazed tropical light ink.
def _onlib(ink, tod, k, haze):
    g, ft = P.RAMPS[tod]["rock_gneiss"], P.RAMPS[tod]["forest_tropical"]
    out = dict(ink)
    for i, n in enumerate(("rock_shade", "rock_mid", "rock_lit")):
        out[n] = P.mix(g[i], ink[n], k)                     # rock_sigiriya = rock_gneiss -> photo, by name
    out["skirt"], out["garden_tree"], out["palm"], out["top_tree"] = list(ft), list(ft), [ft[0], ft[1]], ft[0]
    out["far_forest"] = [P.mix(ft[2], haze, 0.62), P.mix(ft[1], haze, 0.45)]
    return out


DAY["ink"] = _onlib(DAY["ink"], "noon", 0.8, DAY["haze"])
DAY["ink"]["lawn"] = [tuple(int(c * 0.92) for c in col) for col in DAY["ink"]["lawn"]]   # near a step darker
DAWN["ink"] = _onlib(DAWN["ink"], "dawn", 0.8, DAWN["haze"])
NIGHT["ink"] = _onlib(NIGHT["ink"], "night", 0.75, (40, 42, 92))
for _st, _tod in ((DAY, "noon"), (NIGHT, "night")):
    _st["pal"] = dict(_st["pal"], forest=list(P.RAMPS[_tod]["forest_tropical"]),
                      grass=list(P.RAMPS[_tod]["forest_tropical"]))

# The rock outline in units of the cliff height Hc (x right, y down) from the summit pixel. Traced from ref-4
# (west face telephoto) and ref-1/ref-5: flat top dipping gently north, rounded overhanging prow on the left,
# south end stepping down in two rounded shoulders on the right; the foot is hidden in the skirt.
ROCK = [(-1.02, 1.05), (-1.04, 0.86), (-1.10, 0.66), (-1.15, 0.46), (-1.14, 0.30), (-1.10, 0.17), (-1.02, 0.08),
        (-0.90, 0.035), (-0.60, 0.02), (-0.25, 0.0), (0.10, 0.0), (0.45, 0.01), (0.72, 0.03), (0.92, 0.07),
        (1.02, 0.14), (1.06, 0.24), (1.12, 0.30), (1.20, 0.38), (1.24, 0.50), (1.25, 0.66), (1.29, 0.74),
        (1.32, 0.88), (1.30, 1.05)]
HC = 0.25            # cliff height as a fraction of the frame height
FAR_Y = 1.12          # the far forest horizon, in cliff heights below the summit


def _rock_xy(sx, sy, hc, pts):
    return [(sx + x * hc, sy + y * hc) for x, y in pts]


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


def _poly_mask(W, H, pts):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m) > 127


def _scallop_top(x0, x1, base, amp, lobe, rng):
    """Billowed canopy outline: list of (x, y) from x0 to x1 along domes of mixed sizes."""
    pts = []
    x = x0
    while x < x1:
        w = lobe * rng.uniform(0.6, 1.4)
        a = amp * rng.uniform(0.5, 1.0)
        for i in range(9):
            t = i / 8
            pts.append((x + w * t, base - a * math.sin(math.pi * t) ** 0.7))
        x += w * rng.uniform(0.7, 0.95)
    return pts


# ---------------------------------------------------------------- still layers
def paint_rock(img, sc, ink, ss):
    W, H = img.size
    sx, sy = sc.summit_x * W, sc.summit_y * H
    hc = HC * H
    arr = np.asarray(img).astype(np.float32)
    outline = _rock_xy(sx, sy, hc, ROCK)
    rock = _poly_mask(W, H, outline)
    yy = np.arange(H, dtype=np.float32)[:, None]
    xx = np.arange(W, dtype=np.float32)[None, :]
    u = (xx - sx) / hc
    v = (yy - sy) / hc
    arr[rock] = ink["rock_mid"]
    # upper bulge catches the high sun: a lit band under the rim with a wavy lower edge
    lit_lo = 0.30 + 0.05 * np.sin(u * 4.1 + 0.5) + 0.03 * np.sin(u * 9.0)
    arr[rock & (v < lit_lo)] = ink["rock_lit"]
    # the overhang under the bulge: a dark band, then the middle face; a second, lower bulge lit again
    sh_lo = lit_lo + 0.07 + 0.02 * np.sin(u * 6.3 + 1.0)
    arr[rock & (v >= lit_lo) & (v < sh_lo)] = ink["rock_shade"]
    low_lit = (v > 0.50 + 0.04 * np.sin(u * 3.3)) & (v < 0.60 + 0.03 * np.sin(u * 5.1 + 2))
    arr[rock & low_lit] = np.array(ink["rock_lit"]) * 0.5 + np.array(ink["rock_mid"]) * 0.5
    # north prow turned from the sun (left third), the south shoulders lit (right)
    prow = rock & (u < -0.78 + 0.08 * np.sin(v * 5.0))
    arr[prow & (v >= lit_lo)] = ink["rock_shade"]
    arr[prow & (v < lit_lo)] = ink["rock_mid"]
    sh_r = rock & (u > 1.05) & (v > 0.32)
    arr[sh_r] = np.array(ink["rock_lit"]) * 0.6 + np.array(ink["rock_mid"]) * 0.4
    # rust-orange flaked patches (fixed shapes from ref-4: left-centre, centre-right, low right)
    for cx, cy, rw, rh, ph in [(0.25, 0.40, 0.24, 0.10, 1.7)]:   # one rust flake (far band calm)
        ang = np.arctan2(v - cy, u - cx)
        rr = np.hypot((u - cx) / rw, (v - cy) / rh)
        edge = 1 + 0.18 * np.sin(3 * ang + ph) + 0.1 * np.sin(5 * ang + 2 * ph)
        fl = rock & (rr < edge)
        arr[fl] = arr[fl] * 0.4 + np.array(ink["rock_orange"], np.float32) * 0.6
    # black water streaks hanging from the rim and from the overhang line (tapering, slightly wavy)
    rng = np.random.default_rng(17)
    dk = np.array(ink["rock_dark"], np.float32)
    for fx in np.linspace(-1.0, 1.15, 11) + rng.uniform(-0.03, 0.03, 11):   # 11 streaks (far band: silhouettes)
        y0 = rng.choice([0.0, 0.0, 0.34]) + rng.uniform(0, 0.03)
        ln = rng.uniform(0.25, 0.65)
        w = rng.uniform(0.006, 0.014)
        ph = rng.uniform(0, 6.3)
        cx = fx + 0.006 * np.sin((v - y0) * 9 + ph) + 0.03 * (v - y0)
        tt = np.clip((v - y0) / ln, 0, 1)
        half = w * (1 - tt) ** 0.7
        cov = np.clip((half - np.abs(u - cx)) * hc + 0.5, 0, 1) * ((v >= y0) & (tt < 1))
        cov = (cov * rock)[..., None] * 0.38
        arr[:] = arr * (1 - cov) + dk * cov
    # the Mirror Wall gallery: a bright orange-pink band a third of the way up the cliff, rising to the right
    mw_y = 0.72 - 0.06 * (u + 0.7) / 1.5 + 0.008 * np.sin(u * 7.0)
    mw_t = 0.05 - 0.015 * (u + 0.72) / 1.6
    band = rock & (u > -0.72) & (u < 0.86) & (v > mw_y) & (v < mw_y + mw_t) & ~((u > 0.05) & (u < 0.1))
    arr[band] = ink["mirror"]
    arr[rock & (u > -0.72) & (u < 0.86) & (v >= mw_y + mw_t) & (v < mw_y + mw_t + 0.016)] = ink["mirror_shade"]
    img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
    img = paint_route(img, sx, sy, hc, ink)
    # summit fringe: small trees on the flat top (domes)
    d = _Draw(img)
    rng = np.random.default_rng(3)
    for fx in np.concatenate([rng.uniform(-0.9, -0.6, 3), rng.uniform(-0.35, 0.05, 3), rng.uniform(0.3, 0.55, 2),
                              rng.uniform(0.75, 0.92, 3)]):
        top = min(y for x, y in [(sx + fx * hc, sy + hc * np.interp(fx, [p[0] for p in ROCK[7:15]],
                                                                    [p[1] for p in ROCK[7:15]]))])
        r = hc * rng.uniform(0.018, 0.05)
        d.chord([sx + fx * hc - r * 1.2, top - r * 1.4, sx + fx * hc + r * 1.2, top + r * 0.9], 180, 360,
                fill=ink["top_tree"])
    return img


def paint_route(img, sx, sy, hc, ink):
    """The climb, painted short and readable: the gallery walkway behind the Mirror Wall (a pale ledge line
    under the band), the stair up to it at its north end, the Lion Terrace at the prow's foot with the two
    plastered lion paws flanking the stair, and the iron stairway zigzagging up the north prow to the top."""
    d = _Draw(img)
    u = img.size[0] / 1280.0
    X = lambda uu: sx + uu * hc          # noqa: E731
    Y = lambda vv: sy + vv * hc          # noqa: E731
    pale = ink["path"] if ink.get("lamp") is None else P.mix(ink["rock_lit"], ink["rock_mid"], 0.5)
    pts = [(X(uu), Y(0.72 - 0.06 * (uu + 0.7) / 1.5 - 0.014))      # the gallery ledge just above the wall's coping
           for uu in np.linspace(-0.72, 0.86, 9)]
    d.line(pts, fill=pale, width=int(2.4 * u))
    tx0, tx1, ty = X(-1.02), X(-0.70), Y(0.84)
    d.polygon([(tx0, ty), (tx1, ty - 0.01 * hc), (tx1, ty + 0.035 * hc), (tx0, ty + 0.04 * hc)], fill=ink["brick"])
    d.line([(tx0, ty), (tx1, ty - 0.01 * hc)], fill=ink["brick_top"], width=int(2 * u))
    for px in (X(-0.93), X(-0.80)):
        pw, ph = 0.055 * hc, 0.07 * hc
        d.polygon([(px - pw / 2, ty), (px + pw / 2, ty), (px + pw / 2, ty - ph * 0.6), (px + pw * 0.2, ty - ph),
                   (px - pw / 2, ty - ph * 0.8)], fill=ink["rock_lit"])
        for k in range(3):                                   # claws
            cx = px - pw / 2 + pw * (k + 0.5) / 3
            d.rectangle([cx - 0.9 * u, ty - 2.5 * u, cx + 0.9 * u, ty], fill=ink["rock_shade"])
    zz = [(-0.865, 0.84), (-0.865, 0.74), (-0.93, 0.66), (-0.89, 0.57), (-0.95, 0.47), (-0.91, 0.38),
          (-0.97, 0.29), (-0.93, 0.20), (-0.97, 0.12), (-0.90, 0.04)]     # tight switchbacks (not a bolt)
    d.line([(X(a), Y(b)) for a, b in zz], fill=pale, width=int(2.2 * u))
    d.line([pts[0], (X(-0.76), Y(0.80)), (X(-0.865), Y(0.84))], fill=pale, width=int(2.2 * u))
    return img


def paint_skirt(img, sc, ink, ss):
    """The boulder garden's canopy skirt: billowed domes over the rock's foot, two inks, plus the flat forest."""
    W, H = img.size
    sx, sy = sc.summit_x * W, sc.summit_y * H
    hc = HC * H
    d = _Draw(img)
    rng = np.random.default_rng(8)
    foot = sy + 0.86 * hc
    # back row: highest at the rock, falling to the sides (a low skirt barely wider than the rock)
    for row, (lift, col_i, lobe) in enumerate([(0.0, 0, 0.11), (0.06, 1, 0.09)]):
        pts = []
        x = -0.05 * W
        while x < 1.05 * W:
            uu = (x - sx) / hc
            prof = np.interp(uu, [-2.6, -1.3, -0.9, 1.1, 1.6, 2.8], [1.55, 1.12, 0.96, 0.92, 1.18, 1.6])
            base = sy + (prof + lift) * hc
            w = lobe * hc * rng.uniform(0.6, 1.4)
            a = 0.05 * hc * rng.uniform(0.6, 1.0)
            for i in range(9):
                t = i / 8
                pts.append((x + w * t, base - a * math.sin(math.pi * t) ** 0.7))
            x += w * rng.uniform(0.7, 0.95)
        poly = pts + [(1.05 * W, H), (-0.05 * W, H)]
        d.polygon(poly, fill=ink["skirt"][col_i])
        # lit crescents on the sun side of each dome top (a thin upper-right highlight)
        if row == 0:
            continue
    # lit domes scattered in the front row (sun from the upper right)
    crowns = []
    for _ in range(12):
        uu = rng.uniform(-2.2, 2.4)
        prof = np.interp(uu, [-2.6, -1.3, -0.9, 1.1, 1.6, 2.8], [1.55, 1.12, 0.96, 0.92, 1.18, 1.6])
        crowns.append((sy + (prof + rng.uniform(0.12, 0.3)) * hc, sx + uu * hc, hc * rng.uniform(0.06, 0.1)))
    for cy, cx, r in sorted(crowns):                    # far (higher) crowns first
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.9], fill=ink["skirt"][1])
        d.chord([cx - r * 0.7, cy - r * 0.8, cx + r * 0.95, cy + r * 0.3], 190, 350, fill=ink["skirt"][2])
    _ = foot
    return img


def garden_geom(sc, W, H):
    """Ground-plane geometry: the horizon row and the vanishing point of the garden axis (at the rock)."""
    hy = sc.hy * H / sc.H if sc.H else sc.hy
    vx = sc.summit_x * W - 0.10 * HC * H
    return hy, vx


def paint_garden(img, sc, ink, ss, night=False):
    """Lawns, the laterite axis, sunken brick pools (water flat, reflecting the sky) in one-point perspective."""
    W, H = img.size
    d = _Draw(img)
    hy, vx = garden_geom(sc, W, H)
    g0 = sc.summit_y * H + 1.42 * HC * H         # where the garden lawns meet the tree line
    # lawn
    d.rectangle([0, g0, W, H], fill=ink["lawn"][0])
    # mown stripes: alternate lawn tones in perspective bands
    rows = [g0 + (H - g0) * ((i / 9) ** 1.8) for i in range(10)]
    for i in range(0, 9, 2):
        d.rectangle([0, rows[i], W, rows[i + 1]], fill=ink["lawn"][1])

    def ground_x(x_at_bottom, y):
        t = (y - g0) / (H - g0)
        return vx + (x_at_bottom - vx) * (0.03 + 0.97 * t)

    # pools: sunken rectangles left and right of the axis (bottom-edge x positions, y fractions of the ground)
    for xb0, xb1, t0, t1 in [(-0.9, 0.33, 0.12, 0.40), (0.82, 2.0, 0.12, 0.40), (-0.3, 0.36, 0.02, 0.07),
                             (0.80, 1.4, 0.02, 0.07)]:
        y0 = g0 + (H - g0) * t0
        y1 = g0 + (H - g0) * t1
        quad = [(ground_x(xb0 * W, y0), y0), (ground_x(xb1 * W, y0), y0),
                (ground_x(xb1 * W, y1), y1), (ground_x(xb0 * W, y1), y1)]
        rim = max(2.0, 0.012 * (y1 - g0))
        # brick rim (top, lit) then the sunken inner wall (dark) then the water
        d.polygon([(quad[0][0] - rim, quad[0][1] - rim * 0.6), (quad[1][0] + rim, quad[1][1] - rim * 0.6),
                   (quad[2][0] + rim * 1.6, quad[2][1] + rim), (quad[3][0] - rim * 1.6, quad[3][1] + rim)],
                  fill=ink["brick_top"])
        d.polygon(quad, fill=ink["brick_dark"])
        wall = (y1 - y0) * 0.22
        inner = [(quad[0][0] + rim * 0.5, quad[0][1] + wall * 0.25), (quad[1][0] - rim * 0.5, quad[1][1] + wall * 0.25),
                 (quad[2][0] - rim, quad[2][1] - rim * 0.2), (quad[3][0] + rim, quad[3][1] - rim * 0.2)]
        d.polygon(inner, fill=ink["water"])
        # far inner wall face (lit brick, the steps down into the pool) as a band under the far rim
        d.polygon([quad[0], quad[1], inner[1], inner[0]], fill=ink["brick"])
        # a sky-pale strip of mirror on the far half of the water
        my = inner[0][1] + (inner[3][1] - inner[0][1]) * 0.35
        d.polygon([inner[0], inner[1], (ground_x(xb1 * W, my) - rim, my), (ground_x(xb0 * W, my) + rim, my)],
                  fill=ink["water_far"])
    # the laterite path on the axis, ~7 m wide, to the tree line
    pw = 0.16 * W
    d.polygon([(vx - 0.006 * W, g0), (vx + 0.006 * W, g0), (vx + pw, H), (vx - pw, H)], fill=ink["path"])
    d.polygon([(vx - 0.006 * W, g0), (vx - 0.004 * W, g0), (vx - pw * 0.9, H), (vx - pw, H)], fill=ink["path_edge"])
    return img, g0


def tree_rain(d, x, base, h, ink, rng, flip=1):
    """Rain tree: tall bare trunk forking into a broad umbrella crown of flat domes (light top, dark belly)."""
    tw = h * 0.05
    d.polygon([(x - tw, base), (x + tw, base), (x + tw * 0.6, base - h * 0.55), (x - tw * 0.6, base - h * 0.55)],
              fill=ink["trunk"])
    for s in (-1, 1):
        d.polygon([(x - tw * 0.4, base - h * 0.5), (x + tw * 0.4, base - h * 0.5),
                   (x + s * h * 0.32 + tw * 0.3, base - h * 0.78), (x + s * h * 0.32 - tw * 0.3, base - h * 0.80)],
                  fill=ink["trunk"])
    cw = h * 0.62
    cy = base - h * 0.78
    d.chord([x - cw * 0.98, cy - cw * 0.30, x + cw * 0.98, cy + cw * 0.22], 0, 180, fill=ink["garden_tree"][0])
    for i in range(7):
        q = (i - 3) / 3
        ox = q * cw * 0.78 + rng.uniform(-0.05, 0.05) * cw
        r = cw * rng.uniform(0.26, 0.34) * (1 - 0.25 * abs(q))
        oy = cy - cw * 0.22 * (1 - q * q) - r * 0.1
        d.ellipse([x + ox - r, oy - r, x + ox + r, oy + r * 0.8], fill=ink["garden_tree"][1])
    for i in range(4):
        q = (i - 1.5) / 1.5
        ox = q * cw * 0.55 + rng.uniform(-0.04, 0.04) * cw + flip * cw * 0.1
        r = cw * rng.uniform(0.15, 0.2)
        oy = cy - cw * 0.26 * (1 - q * q) - r * 0.4
        d.pieslice([x + ox - r, oy - r, x + ox + r, oy + r], 195, 320, fill=ink["garden_tree"][2])


def tree_mango(d, x, base, h, ink, rng):
    """Mango: short trunk, dense dark rounded dome, lit cap on the sun side."""
    tw = h * 0.06
    d.rectangle([x - tw, base - h * 0.35, x + tw, base], fill=ink["trunk"])
    r = h * 0.42
    cy = base - h * 0.58
    d.ellipse([x - r, cy - r, x + r, cy + r * 0.9], fill=ink["garden_tree"][0])
    d.pieslice([x - r * 0.8, cy - r * 0.95, x + r * 0.95, cy + r * 0.4], 210, 350, fill=ink["garden_tree"][1])


def palm(d, x, base, h, ink, rng, lean=0.08):
    """Coconut palm: curved slim trunk, a star of drooping fronds."""
    pts = []
    for i in range(11):
        t = i / 10
        pts.append((x + lean * h * t * t, base - h * t))
    w = h * 0.018
    d.polygon([(p[0] - w * (1.3 - 0.5 * i / 10), p[1]) for i, p in enumerate(pts)] +
              [(p[0] + w * (1.3 - 0.5 * i / 10), p[1]) for i, p in reversed(list(enumerate(pts)))],
              fill=ink["trunk"])
    cx, cy = pts[-1]
    for k, ang in enumerate([-175, -155, -132, -110, -88, -66, -44, -22, 0, 18, 196]):
        a = math.radians(ang + rng.uniform(-6, 6))
        L = h * rng.uniform(0.24, 0.32)
        droop = 0.45 * abs(math.cos(a))
        ex, ey = cx + L * math.cos(a), cy + L * math.sin(a) * 0.5 + L * droop
        mx, my = cx + L * 0.55 * math.cos(a), cy + L * 0.55 * math.sin(a) * 0.5 - L * 0.04
        nx, ny = -(ey - cy), (ex - cx)
        nn = math.hypot(nx, ny) or 1
        fw = h * 0.022
        col = ink["palm"][k % 2]
        d.polygon([(cx, cy), (mx + nx / nn * fw, my + ny / nn * fw), (ex, ey), (mx - nx / nn * fw * 0.3,
                                                                                my - ny / nn * fw * 0.3)], fill=col)


def frangipani(d, x, base, h, ink, rng):
    """Frangipani: a squat forked grey trunk, candelabra branches, leaf rosettes with white flowers at the tips."""
    tips = []

    def branch(x0, y0, ang, L, w, depth):
        x1, y1 = x0 + L * math.cos(ang), y0 - L * math.sin(ang)
        d.polygon([(x0 - w, y0), (x0 + w, y0), (x1 + w * 0.7, y1), (x1 - w * 0.7, y1)], fill=ink["trunk"])
        if depth == 0:
            tips.append((x1, y1))
            return
        for da in (-0.45, 0.4):
            branch(x1, y1, ang + da + rng.uniform(-0.15, 0.15), L * 0.72, w * 0.7, depth - 1)
    branch(x, base, math.pi / 2, h * 0.38, h * 0.045, 3)
    for tx, ty in tips:
        r = h * 0.09
        d.ellipse([tx - r, ty - r * 0.7, tx + r, ty + r * 0.6], fill=ink["palm"][0])
        d.pieslice([tx - r * 0.8, ty - r * 0.8, tx + r * 0.8, ty + r * 0.3], 200, 340, fill=ink["palm"][1])
        for k in range(3):
            a = k * 2.1 + rng.uniform(0, 1)
            px, py = tx + r * 0.45 * math.cos(a), ty - r * 0.35 + r * 0.25 * math.sin(a)
            fr = h * 0.018
            d.ellipse([px - fr, py - fr, px + fr, py + fr], fill=ink["frangi"])
            d.ellipse([px - fr * 0.4, py - fr * 0.4, px + fr * 0.4, py + fr * 0.4], fill=ink["frangi_eye"])


def stupa(d, x, base, h, ink):
    """A small white dagoba: square base terraces, a bell dome, a square harmika and a gold spire."""
    w = h * 0.9
    d.rectangle([x - w * 0.62, base - h * 0.10, x + w * 0.62, base], fill=ink["stupa_shade"])
    d.rectangle([x - w * 0.55, base - h * 0.16, x + w * 0.55, base - h * 0.09], fill=ink["stupa"])
    d.chord([x - w * 0.48, base - h * 0.7, x + w * 0.48, base - h * 0.02], 180, 360, fill=ink["stupa"])
    d.rectangle([x - w * 0.48, base - h * 0.37, x + w * 0.48, base - h * 0.15], fill=ink["stupa"])
    d.chord([x - w * 0.48, base - h * 0.7, x - w * 0.05, base - h * 0.02], 180, 270, fill=ink["stupa_shade"])
    d.rectangle([x - w * 0.09, base - h * 0.78, x + w * 0.09, base - h * 0.66], fill=ink["stupa"])
    d.polygon([(x - w * 0.05, base - h * 0.78), (x + w * 0.05, base - h * 0.78), (x, base - h)],
              fill=ink["stupa_gold"])


def person(d, x, base, h, col, ink):
    d.polygon([(x - h * 0.16, base - h * 0.62), (x + h * 0.16, base - h * 0.62), (x + h * 0.2, base - h * 0.08),
               (x - h * 0.2, base - h * 0.08)], fill=col)
    d.rectangle([x - h * 0.1, base - h * 0.08, x + h * 0.1, base], fill=ink["skin"])
    d.ellipse([x - h * 0.11, base - h * 0.86, x + h * 0.11, base - h * 0.64], fill=ink["skin"])


def macaque(d, x, base, h, ink, face=1):
    """A toque macaque sitting on a pool rim: folded legs, an arm to the rim, pale face under its parted
    'toque' cap, an ear, the long tail hanging over the rim."""
    dark = tuple(int(c * 0.72) for c in ink["monkey"])
    d.ellipse([x - h * 0.30, base - h * 0.30, x + h * 0.26, base + h * 0.02], fill=dark)
    _macaque0(d, x, base, h, ink, face)
    d.line([(x + face * h * 0.18, base - h * 0.50), (x + face * h * 0.32, base - h * 0.22), (x + face * h * 0.30, base)],
           fill=dark, width=max(2, int(h * 0.09)))
    hx, hy = x + face * h * 0.2, base - h * 0.85
    d.ellipse([hx - face * h * 0.2 - h * 0.05, hy - h * 0.08, hx - face * h * 0.2 + h * 0.05, hy + h * 0.02], fill=dark)
    d.chord([hx - h * 0.18, hy - h * 0.22, hx + h * 0.18, hy + h * 0.06], 180, 360, fill=dark)


def _macaque0(d, x, base, h, ink, face=1):
    d.polygon([(x - face * h * 0.35, base), (x + face * h * 0.3, base), (x + face * h * 0.28, base - h * 0.45),
               (x + face * h * 0.05, base - h * 0.78), (x - face * h * 0.3, base - h * 0.55)], fill=ink["monkey"])
    hx, hy = x + face * h * 0.2, base - h * 0.85
    d.ellipse([hx - h * 0.17, hy - h * 0.17, hx + h * 0.17, hy + h * 0.17], fill=ink["monkey"])
    d.ellipse([hx + face * h * 0.02 - h * 0.09, hy - h * 0.05, hx + face * h * 0.02 + h * 0.09, hy + h * 0.13],
              fill=(min(255, ink["monkey"][0] + 60), min(255, ink["monkey"][1] + 40), min(255, ink["monkey"][2] + 40)))
    d.line([(x - face * h * 0.3, base - h * 0.05), (x - face * h * 0.5, base + h * 0.25),
            (x - face * h * 0.45, base + h * 0.6), (x - face * h * 0.3, base + h * 0.7)], fill=ink["monkey"],
           width=max(2, int(h * 0.08)))


def egret_standing(d, x, base, h, ink, face=1):
    d.line([(x, base), (x, base - h * 0.4)], fill=ink["beak"], width=max(1, int(h * 0.05)))
    d.ellipse([x - h * 0.28, base - h * 0.72, x + h * 0.22, base - h * 0.38], fill=ink["egret"])
    d.line([(x + face * h * 0.12, base - h * 0.6), (x + face * h * 0.2, base - h * 0.95)], fill=ink["egret"],
           width=max(1, int(h * 0.08)))
    d.polygon([(x + face * h * 0.2, base - h * 0.98), (x + face * h * 0.42, base - h * 0.93),
               (x + face * h * 0.2, base - h * 0.9)], fill=ink["beak"])


# ---------------------------------------------------------------- motion layers (each drawn by its own function)
MOTION = {
    "clouds": dict(kind="drift", period_s=240, path="x +W over the period, wraps", fn="layer_clouds"),
    "pool_glints": dict(kind="shimmer", period_s=4, path="glint dashes flicker in place", fn="layer_glints"),
    "egrets": dict(kind="fly", period_s=30, path="left to right across the skirt, gentle sine", fn="layer_egrets"),
    "lamps": dict(kind="twinkle", period_s=3, path="night lamps' glow pulses 90-100%", fn="layer_lamps"),
}


def layer_clouds(img, sc, ink, phase=0.0):
    """Fair-weather cumulus to the right of the rock (title sky at upper left kept calm): scalloped lobes."""
    W, H = img.size
    d = _Draw(img)
    rng = np.random.default_rng(21)
    for cx, cy, cw in [(0.30, 0.40, 0.10)]:
        cx = ((cx + phase) % 1.2) * W
        base = cy * H
        x = cx - cw * W / 2
        while x < cx + cw * W / 2:
            q = max(0.0, 1 - abs((x - cx) / (cw * W / 2)))
            r = cw * W * rng.uniform(0.08, 0.16) * (0.4 + q ** 0.35)
            d.ellipse([x - r, base - r * 1.4, x + r, base + r * 0.2], fill=ink["cloud"][0])
            x += r * rng.uniform(0.7, 1.1)
        d.rectangle([cx - cw * W / 2, base - 2, cx + cw * W / 2, base + 0.006 * H], fill=ink["cloud"][1])
    return img


def layer_glints(img, sc, ink, g0, phase=0.0, target=None):
    W, H = img.size
    arr = np.asarray(img)
    wat = np.all(np.abs(arr.astype(int) - np.array(ink["water"])) < 3, axis=2)
    d = _Draw(target if target is not None else img)
    rng = np.random.default_rng(31 + int(phase * 10))
    ys, xs = np.nonzero(wat)
    if len(ys) == 0:
        return img
    for i in rng.choice(len(ys), size=min(26, len(ys)), replace=False):
        y, x = ys[i], xs[i]
        L = (y - g0) / (H - g0) * 0.03 * W + 4
        if wat[y, min(W - 1, int(x + L))]:
            d.rectangle([x, y, x + L, y + max(1, H // 500)], fill=ink["glint"])
    return img


def layer_egrets(img, sc, ink, phase=0.0):
    W, H = img.size
    d = _Draw(img)
    sx, sy = sc.summit_x * W, sc.summit_y * H
    for i, (fx, fy) in enumerate([(0.12, 1.05), (0.17, 1.00), (0.22, 1.08)]):
        x = sx + (fx + phase - 1.1) * W * 0.6 + 0.0
        x = sx - 0.70 * W * 0.5 + fx * W
        y = sy + fy * HC * H
        s = 0.010 * W
        d.polygon([(x - s, y - s * 0.4 * (1 + i % 2)), (x, y), (x + s, y - s * 0.4 * (2 - i % 2)), (x, y + s * 0.2)],
                  fill=ink["egret"])
    return img


def layer_lamps(img, sc, ink, lamps):
    if not ink.get("lamp"):
        return img
    W, H = img.size
    arr = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    for x, y, r in lamps:
        x0, x1, y0, y1 = int(max(0, x - 6 * r)), int(min(W, x + 6 * r)), int(max(0, y - 6 * r)), int(min(H, y + 6 * r))
        dd = np.hypot(xx[y0:y1, x0:x1] - x, yy[y0:y1, x0:x1] - y) / (5 * r)
        k = np.clip(1 - dd, 0, 1)[..., None] ** 2 * 0.55
        arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - k) + np.array(ink["lamp_glow"]) * k * 0 + \
            np.array(ink["lamp"]) * k * 0.6 + arr[y0:y1, x0:x1] * k * 0.4
    img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
    return img


def layer_lamp_heads(lay, ink, lamps):
    """Motion: the lamp heads (twinkle); posts and glow stay in the still."""
    d = _Draw(lay)
    for x, y, r in lamps:
        d.ellipse([x - r, y - r, x + r, y + r], fill=ink["lamp"])


def lamp_posts(img, ink, lamps):
    d = _Draw(img)
    for x, y, r in lamps:
        post = (y + 2.2 * r) + 9 * r
        d.rectangle([x - 0.3 * r, y, x + 0.3 * r, post], fill=ink["trunk"])
    return img


def clear_smear(img, sc, lab, ss, style):
    """The 30 m DEM turns the rock into a broad forested hill: give every land pixel above the far forest
    horizon back to the sky (one smooth gradient from the new skyline), then the rock is painted as planes."""
    W, H = img.size
    y_far = sc.summit_y * H + FAR_Y * HC * H
    rows = np.arange(H)[:, None]
    lab2 = lab.copy()
    lab2[(lab < T.SKY0) & (rows < y_far)] = T.SKY0
    sky = T.sky_gradient(sc, style, lab2, ss)
    old = T.sky_gradient(sc, style, lab, ss)
    arr = np.asarray(img).astype(np.float32)
    # the whole sky moves to the new gradient (a delta keeps the stars and moon drawn on it), so no seam shows
    # where the old hill was
    was_sky = lab >= T.SKY0
    arr[was_sky] += (sky - old)[was_sky]
    m = (lab < T.SKY0) & (rows < y_far)
    arr[m] = T.dither(sky, seed=3, amp=1.0)[m]
    return Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")


def paint_far_forest(img, sc, ink, ss):
    """The flat dry-zone forest to the horizon: one hazy band with a softly billowed top, a nearer darker band."""
    W, H = img.size
    sy, hc = sc.summit_y * H, HC * H
    d = _Draw(img)
    rng = np.random.default_rng(12)
    for lift, col, lobe, amp in [(FAR_Y, ink["far_forest"][0], 0.025, 0.006),
                                 (FAR_Y + 0.12, ink["far_forest"][1], 0.04, 0.012)]:
        pts = []
        x = -0.02 * W
        base = sy + lift * hc
        while x < 1.02 * W:
            w = lobe * W * rng.uniform(0.6, 1.4)
            a = amp * H * rng.uniform(0.4, 1.0)
            for i in range(7):
                t = i / 6
                pts.append((x + w * t, base - a * math.sin(math.pi * t) ** 0.8))
            x += w * rng.uniform(0.75, 0.95)
        d.polygon(pts + [(1.02 * W, H), (-0.02 * W, H)], fill=col)
    return img


# ---------------------------------------------------------------- the scene
def extras(style, mo=None):
    ink = style["ink"]
    night = bool(style.get("stars"))
    mo = mo or motion.Motion("sigiriya", "x")

    def f(img, sc, lab, ss):
        W, H = img.size
        img = clear_smear(img, sc, lab, ss, style)
        if not night:
            img = _mark(mo, "clouds", img, lambda lay: layer_clouds(lay, sc, ink),
                        dict(kind="drift", period_s=240, path=dict(dx=0.08)), "sky")
        img = paint_far_forest(img, sc, ink, ss)
        img = paint_rock(img, sc, ink, ss)
        img = paint_skirt(img, sc, ink, ss)
        sc.paint_base = np.asarray(img).copy()                     # the repainted rock and skirt are land (trail mask)
        img, g0 = paint_garden(img, sc, ink, ss, night)
        d = _Draw(img)
        rng = np.random.default_rng(5)
        sx = sc.summit_x * W
        # garden tree line at the lawn's far edge: mixed rain trees, mangoes, palms (not a row of lollipops)
        line = [(0.03, "rain", 0.13), (0.12, "mango", 0.07), (0.17, "palm", 0.12), (0.25, "mango", 0.06),
                (0.31, "rain", 0.10), (0.385, "stupa", 0.05), (0.43, "mango", 0.05), (0.75, "mango", 0.06),
                (0.80, "rain", 0.11), (0.87, "palm", 0.14), (0.91, "mango", 0.07), (0.97, "rain", 0.12)]
        for fx, kind, hh in line:
            x, base, h = fx * W, g0 + 0.004 * H, hh * H
            if kind == "rain":
                tree_rain(d, x, base, h, ink, rng)
            elif kind == "mango":
                tree_mango(d, x, base, h, ink, rng)
            elif kind == "palm":
                palm(d, x, base, h, ink, rng, lean=rng.uniform(-0.1, 0.1))
            else:
                stupa(d, x, base, h, ink)
        # visitors on the path, a macaque on a pool rim, egrets on the lawn
        _, vx = garden_geom(sc, W, H)
        for i, (t, off) in enumerate([(0.18, -0.25), (0.26, 0.35), (0.55, -0.1)]):
            y = g0 + (H - g0) * t
            h = 0.004 * H + (y - g0) * 0.09
            person(d, vx + off * (y - g0) * 0.5, y, h, ink["people"][i % 4], ink)
        my = g0 + (H - g0) * 0.10
        macaque(d, 0.46 * W, my + 0.004 * H, 0.042 * H, ink, face=1)
        for ex, et in [(0.80, 0.62), (0.835, 0.70), (0.22, 0.66)]:
            y = g0 + (H - g0) * et
            egret_standing(d, ex * W, y, 0.035 * H, ink, face=1 if ex < 0.5 else -1)
        # framing: a big rain tree at the right edge, a palm and frangipani at the left foot
        palm(d, 0.965 * W, H * 1.01, 0.56 * H, ink, np.random.default_rng(4), lean=-0.10)
        palm(d, 0.915 * W, H * 1.01, 0.44 * H, ink, np.random.default_rng(6), lean=-0.16)
        frangipani(d, 0.06 * W, H * 1.01, 0.30 * H, ink, np.random.default_rng(2))
        for fx, fy in []:
            cx, cy = fx * W, fy * H
            for k in range(7):
                a = k / 7 * 6.28
                px, py = cx + 0.02 * H * math.cos(a), cy - 0.04 * H + 0.012 * H * math.sin(a)
                d.ellipse([px - 0.009 * H, py - 0.009 * H, px + 0.009 * H, py + 0.009 * H], fill=ink["palm"][0])
            for k in range(5):
                a = k / 5 * 6.28 + 0.4
                px, py = cx + 0.016 * H * math.cos(a), cy - 0.045 * H + 0.01 * H * math.sin(a)
                d.ellipse([px - 0.005 * H, py - 0.005 * H, px + 0.005 * H, py + 0.005 * H], fill=ink["frangi"])
                d.ellipse([px - 0.0018 * H, py - 0.0018 * H, px + 0.0018 * H, py + 0.0018 * H],
                          fill=ink["frangi_eye"])
        img = _mark(mo, "pool-glints", img, lambda lay: layer_glints(img, sc, ink, g0, target=lay),
                    dict(kind="glint", period_s=4), "water")
        # day: egrets crossing; night: flying foxes (fruit bats) leaving the rock, dark on the indigo sky
        img = _mark(mo, "flying-foxes" if night else "egrets", img,
                    lambda lay: layer_egrets(lay, sc, dict(ink, egret=(14, 12, 30)) if night else ink),
                    dict(kind="cross", period_s=30, path=dict(dx=0.6, dy=-0.02)), "hero")
        if night:
            lamps = []
            for t in (0.05, 0.16, 0.36, 0.7):
                y = g0 + (H - g0) * t
                for s in (-1, 1):
                    lamps.append((vx + s * (0.012 * W + 0.16 * W * t * 1.05), y - (0.01 + 0.05 * t) * H,
                                  0.0025 * H + 0.006 * H * t))
            img = layer_lamps(img, sc, ink, lamps)
            img = lamp_posts(img, ink, lamps)
            img = _mark(mo, "lamps", img, lambda lay: layer_lamp_heads(lay, ink, lamps),
                        dict(kind="twinkle", period_s=3), "foreground")
        _ = sx
        return img
    return f


def main():
    t0 = time.time()
    sc = T.Scene("sigiriya", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                 summit_y=FRAME["summit_y"], dmax_km=30, d0=0.3)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in (("h12.00", DAY), ("h21.00", NIGHT)):
            mo = motion.Motion("sigiriya", hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/sigiriya-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "dawn" in which:
        if sc.W != 2560:
            sc.cast(2560, 1640)
        mo = motion.Motion("sigiriya", "h06.00")
        T.render(sc, DAWN, LAND, (1280, 820), 2, f"{T.OUT}/sigiriya-h06.00-app.png", extras(DAWN, mo))
        mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/sigiriya.png", extras(DAY))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
