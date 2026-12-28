"""Half Dome from Glacier Point (2,200 m), detailed pixel art in the board style.

Native canvas 320x205, one indexed palette per time of day, scaled x4 nearest-neighbour to 1280x820.
The view (refs in overnight-runs/summit/references/half-dome, framed after ref-1 and ref-5, the photo
framing the standing decisions allow): Half Dome at 4 km, its sheared north-west face seen almost edge-on
as a dark sheer plane with long black water streaks, the broad rounded granite cap and the convex shoulder
falling east; below it the massif's pale slabs, ledges and conifer patches; Clouds Rest's long pale ridge
behind on the left and the High Sierra with summer snow patches on the right; the deep shaded gulf of Tenaya
Canyon with its conifer-and-oak floor; the north wall of the canyon on the left; and in front the Glacier
Point overlook: exfoliation slabs, sandy gravel, manzanita and huckleberry-oak mats, the brown railing, a
Jeffrey pine framing the left edge and a red fir spire on the right. No water shows in this frame (Mirror
Lake and the falls lie outside it, notes.md). Summer cumulus builds over the High Sierra on the right.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/set/half-dome.py --out <dir> [--loop]
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,  # noqa: E402
                    cloud_sprite, blit, save_still, save_gif, seam_diff, check_png, draw_birds, despeckle,
                    mark, export_scene)

PEAK = 'half-dome'
FRAME_MS, NF = 90, 64

PAL = {
    'noon': dict(
        sky=['#2a52a4', '#3561b1', '#4471bc', '#5884c6', '#729ace', '#93b3da'],
        sun='#fffbea',
        cloud=['#ffffff', '#e6ebf2', '#c4cedc', '#a3b0c4'],
        far=['#d4dcea', '#b6c3d9', '#9aaac6'], fsnow='#f3f6fb',
        cr=['#b7bfcd', '#a1abbe', '#8b97ad', '#76839b'],
        gran=['#f4f1ea', '#dcd9d2', '#bdbcb8', '#9a9ba0', '#767a86', '#555b6c'],
        streak=['#454a5a', '#33384a'],
        con=['#5f7b52', '#465f45', '#324a3a', '#22362e'],
        oak=['#8c9a56', '#6e7c45'],
        manz=['#86a24c', '#63803c', '#45602f'], stem='#7a3c2c',
        bark=['#a26a4c', '#6c4434', '#bd8a68'],
        rail=['#7a4c34', '#523224'],
        sand=['#d6c6a8', '#b4a283'],
        bird='#2a2c36', star='#ffffff', star2='#ffffff',
    ),
    'night': dict(
        sky=['#03061a', '#060b25', '#0a1131', '#0f183c', '#152048', '#1d2a55'],
        sun='#f3efd9',
        cloud=['#5f6c93', '#4d597e', '#3d4769', '#2f3755'],
        far=['#3a4670', '#323d63', '#2a3456'], fsnow='#7b88b4',
        cr=['#56628c', '#48537a', '#3c4669', '#313a5a'],
        gran=['#8e99c0', '#7480a8', '#5e6a92', '#4b557e', '#3a4368', '#2b3252'],
        streak=['#272e4c', '#1d2340'],
        con=['#24304a', '#1d2740', '#161e33', '#101727'],
        oak=['#2c3850', '#243046'],
        manz=['#2f3b52', '#253047', '#1c253a'], stem='#2a2230',
        bark=['#3c3346', '#2a2434', '#4a4258'],
        rail=['#2e2836', '#201c28'],
        sand=['#4a4f6c', '#3c405a'],
        bird='#8a96bc', star='#fff8e6', star2='#9aa6c8',
    ),
}
HOURS = {'noon': '12.00', 'dusk': '19.00', 'night': '21.00'}
# alpenglow (notes: "the face catches orange light at sunset, the classic photo"): the low sun stands behind
# the viewer in the WSW, so the NW face is lit apricot while Tenaya Canyon below has fallen into shadow; the
# eastern sky over the High Sierra shows the pink Belt of Venus
PAL['dusk'] = dict(
    sky=['#2b4590', '#3a559d', '#5068a8', '#7a7fb3', '#b493b3', '#e0a9a8'],
    sun='#fff1d6',
    cloud=['#ffe2cf', '#f4bfae', '#c99aa6', '#8f7f9e'],
    far=['#e8b9a8', '#c79aa0', '#9a7f96'], fsnow='#ffdcc8',
    cr=['#e3a98f', '#c48d86', '#9c7680', '#7a6276'],
    gran=['#ffe0bf', '#f2bf98', '#d79a7c', '#9c7a80', '#6e5f74', '#4d4660'],
    streak=['#5a4352', '#40323f'],
    con=['#5d6a45', '#465238', '#323d30', '#222b26'],
    oak=['#7e7a45', '#62603a'],
    manz=['#6f7f3e', '#546233', '#3d4729'], stem='#6a3226',
    bark=['#c0643a', '#7c3f2a', '#dc8a5c'],
    rail=['#6a3e2c', '#46281e'],
    sand=['#c9a68a', '#a5866e'],
    bird='#2a2430', star='#ffffff', star2='#ffffff',
)


def vnoise2(seed, n=128):
    """2-D value noise (smoothstep), vectorised: f(X, Y) arrays -> 0..1."""
    p = rng(seed).random((n, n))

    def f(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        tx, ty = x - xi, y - yi
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = p[yi % n, xi % n], p[yi % n, (xi + 1) % n]
        c, d = p[(yi + 1) % n, xi % n], p[(yi + 1) % n, (xi + 1) % n]
        return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
    return f


def prof(pts, seed=None, jag=0.0, step=4.0):
    xs = np.arange(W) + 0.5
    px, py = zip(*pts)
    y = np.interp(xs, px, py)
    if seed is not None:
        r = rng(seed)
        knots = np.arange(-step, W + 2 * step, step)
        knots = np.sort(knots + r.random(len(knots)) * step * 0.6)
        y = y + np.interp(xs, knots, (r.random(len(knots)) - 0.5) * 2 * jag)
    return y


# ---------------------------------------------------------------- geometry (native px; traced from ref-1)
YY, XX = np.mgrid[0:H, 0:W]
XC, YC = XX + 0.5, YY + 0.5
DCX, DCY, DRX, DRY = 216.0, 78.0, 46.0, 48.0          # the dome cap: an ellipse, cut by the face on the left
SUMMIT = (209, 28)


def face_x(y):
    """The sheared NW face in profile: a straight, steep cut (ref-1, ref-5)."""
    return 190.5 - (y - 35) * 0.2


# c7 (lead-review-c6: the cap's back was a near-perfect circle, a ball): re-traced from ref-1/ref-5 as a
# flattened, asymmetric helmet: highest just behind the sheared lip, a long gently falling crown, then a
# steeper convex fall to the east into the shoulder
CAP_PTS = [(184, 34), (190, 29.5), (196, 27.5), (204, 27), (212, 28.4), (222, 31.4), (232, 35.4), (242, 40.4),
           (249, 46), (253.5, 52.5), (256.5, 60), (259, 69), (261.5, 79)]


def cap_top(x):
    cx, cy = zip(*CAP_PTS)
    return np.interp(x, cx, cy, left=999, right=999)


SIERRA_L = prof([(0, 76), (22, 73), (44, 75), (60, 71), (80, 72)], 31, 1.0, 5)
SIERRA_R = prof([(230, 72), (248, 66), (262, 62), (274, 65), (288, 58), (300, 61), (312, 57), (320, 59)], 32, 1.2, 4)
CLOUDS_REST = prof([(40, 84), (70, 78), (95, 72), (120, 64), (140, 55), (158, 47), (170, 43), (178, 44),
                    (188, 50), (200, 60)], 33, 0.7, 4)
NWALL = prof([(0, 80), (14, 77), (28, 80), (42, 83), (54, 90), (64, 101), (72, 116), (80, 134), (88, 150),
              (94, 162), (100, 178), (104, 205)], 34, 2.4, 3)
# c7 (lead-review-c6: the left slab was very large and led the frame): the west buttress falls steeper and
# shorter from the face's foot into Tenaya Canyon, so the dome leads
MASSIF_L = [(184, 70), (179, 77), (172, 84), (164, 90), (156, 97), (149, 105), (143, 115), (138, 128),
            (134, 143), (131, 160), (128, 205)]
# c7: the Tenaya Canyon gap between the dome's foot and Glacier Point: a shaded forest band
CANYON = prof([(100, 168), (124, 163), (150, 158), (176, 156), (204, 158), (232, 159), (262, 155), (292, 149),
               (320, 145)], 38, 2.2, 4)
SHOULDER = [(261, 79), (270, 82), (280, 86), (291, 91), (303, 97), (314, 102), (320, 104)]
GULF = prof([(50, 112), (70, 104), (88, 99), (104, 97), (120, 98), (140, 101), (160, 100), (184, 96)], 37, 1.5, 4)
VFLOOR = prof([(40, 205), (70, 184), (86, 170), (96, 166), (106, 172), (118, 186), (134, 192), (152, 195), (168, 205)], 35, 1.2, 3)
APRON = prof([(140, 205), (160, 196), (182, 190), (205, 187), (232, 185), (262, 183), (290, 182),
              (320, 181)], 36, 0.8, 5)


def massif_top():
    """Skyline of the hero massif: left buttress, face, cap, shoulder."""
    top = np.full(W, 999.0)
    xs = np.arange(W) + 0.5
    lx, ly = zip(*MASSIF_L[::-1])                          # x ascending
    left = np.interp(xs, lx, ly) + (vnoise(97)(xs * 0.35) - 0.5) * 3.0   # a broken buttress edge, not a ruler
    m = (xs >= min(lx)) & (xs < 184)
    top[m] = left[m]
    cap = cap_top(xs)
    m2 = (xs >= 184) & (xs <= 261)
    top[m2] = np.where(xs[m2] >= face_x(cap[m2]), cap[m2], 999)
    # between the buttress and the face foot the skyline climbs straight up the face
    for x in range(184, 200):
        if top[x] > 200:
            # the face edge: from its foot (184, 70) to where it meets the cap
            y_on_face = 35 + (190.5 - (x + 0.5)) / 0.2
            top[x] = min(70, y_on_face)
    sx, sy = zip(*SHOULDER)
    m3 = xs > 261
    top[m3] = np.interp(xs[m3], sx, sy)
    return top


TOP = massif_top()


# ---------------------------------------------------------------- painters
def drop_small(mask, min_px):
    """Remove 4-connected components smaller than min_px (stray crown blobs)."""
    lab = np.zeros(mask.shape, dtype=np.int32)
    out = mask.copy()
    hh, ww = mask.shape
    cur = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        cur += 1
        stack, comp = [(y0, x0)], []
        lab[y0, x0] = cur
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < hh and 0 <= xx < ww and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    stack.append((yy, xx))
        if len(comp) < min_px:
            for y, x in comp:
                out[y, x] = False
    return out


def fill(img, mask, colours):
    img[mask] = colours[mask] if isinstance(colours, np.ndarray) else colours


def paint_far(P, img):
    far, fsnow = P.ramp('far'), P('fsnow')
    n = vnoise2(41)
    for ridge, sd in ((SIERRA_L, 0), (SIERRA_R, 7)):
        m = YC >= ridge[XX]
        d = YC - ridge[XX]
        c = np.where(d < 1.0, far[0], far[1])
        # summer snow patches: a few flat flecks in the high gullies (ref-1, ref-4), never single pixels
        sn = (n(XC * 0.35 + sd * 20, YC * 0.5) > 0.66) & (d > 1) & (d < 7)
        sn = drop_small(sn, 6)                       # c4: no white speckle (style-review-c3)
        c = np.where(sn, fsnow, c)
        c = np.where((d > 6) & (n(XC * 0.2 + 50, YC * 0.3) > 0.45), far[2], c)
        img[m] = c[m]


def forest_patch(P, mask, lit, seed):
    """Colour a forest patch as massed crowns: a lit crown edge on top, a body, a shaded foot, a few darker
    crown gaps of 2+ px. Flat value shapes, no per-pixel noise."""
    con = P.ramp('con')
    above = np.zeros_like(mask)
    above[1:] = mask[:-1]
    below = np.zeros_like(mask)
    below[:-1] = mask[1:]
    gap = vnoise2(seed)(XC * 0.45, YC * 0.6) > 0.68
    body = np.where(lit, con[1], con[2])
    c = np.where(gap, np.where(lit, con[2], con[3]), body)
    crowns = vnoise2(seed + 7)(XC * 0.6, YC * 0.75) > 0.6               # lit crown tops inside the mass
    c = np.where(crowns & ~gap, np.where(lit, con[0], con[1]), c)
    tips = vnoise(seed + 1)(XC * 1.7) > 0.45                      # crown tips: the top edge is serrated
    c = np.where(~above & lit & tips, con[0], c)                  # a few lit tips, not a rim
    c = np.where(~below & (vnoise(seed + 2)(XC * 1.3) > 0.5), con[3], c)   # a broken shaded foot, not a ruled hem
    return c


def paint_clouds_rest(P, img):
    """Clouds Rest: a long pale granite ridge in haze, slabs dipping down to the left, forest at its foot."""
    cr = P.ramp('cr')
    n, n2 = vnoise2(51), vnoise2(52)
    m = YC >= CLOUDS_REST[XX]
    d = YC - CLOUDS_REST[XX]
    slab = n((XC + YC * 1.6) * 0.06, YC * 0.07)              # broad sheets along the ridge's dip
    c = np.where(slab > 0.55, cr[0], np.where(slab > 0.3, cr[1], cr[2]))
    c = np.where(d < 1, cr[0], c)
    # its north face drops into Tenaya Canyon: darker below a ragged line, forest patches at the foot
    c = np.where((d > 14 + n2(XC * 0.2, 5.0) * 8) & (n2(XC * 0.08, YC * 0.1) > 0.4), cr[2], c)
    c = np.where((d > 26) & (n2(XC * 0.1 + 9, YC * 0.14) > 0.45), cr[3], c)
    img[m] = c[m]


def paint_gulf(P, img):
    """The far side of Tenaya Canyon below Clouds Rest, deep in shade (ref-1 middle): shaded granite walls
    falling into the canyon, conifers thickening toward the floor."""
    g = P.ramp('gran')
    n, n2 = vnoise2(66), vnoise2(67)
    m = YC >= GULF[XX]
    d = YC - GULF[XX]
    c = np.where(n(XC * 0.03 + YC * 0.02, YC * 0.04) > 0.5, g[4], g[5])
    c = np.where(d < 1, g[3], c)
    # forest fills the canyon's lower walls as one stand with a ragged crown edge, reaching up two gullies
    edge = 13 + (vnoise(69)(XC * 0.25) - 0.5) * 6 - np.clip(1 - np.abs(XC - 98) / 7, 0, 1) * 9 \
        - np.clip(1 - np.abs(XC - 150) / 6, 0, 1) * 8
    tr = (d > edge) & m
    tr = drop_small(tr, 30)
    c = np.where(tr, forest_patch(P, tr, np.zeros_like(tr), 68), c)
    img[m] = c[m]


def paint_nwall(P, img, night):
    """North wall of Tenaya Canyon (Washington Column side): pale cliffs lit by the noon sun, long streaks,
    conifers on the lower ledges and the talus (ref-1 left)."""
    g = P.ramp('gran')
    n, n2, n3 = vnoise2(61), vnoise2(62), vnoise2(63)
    v1 = vnoise(64)
    m = YC >= NWALL[XX]
    d = YC - NWALL[XX]
    # cliff faces in two broad lit values split by vertical buttress edges (Washington Column side faces the
    # noon sun), with three shaded gullies along the fall line; forest fills the gullies and the talus foot
    # c4: grey granite (ref-1 left), not a cream slab: a mid-grey body with broad lit facets slanting down to
    # the right, shaded facets and buttress sides, deeper shade toward the canyon floor
    fac = n((XC - YC * 0.35) * 0.14, YC * 0.06) * 0.75 + n3(XC * 0.05 + 30, YC * 0.03) * 0.25
    band = vnoise(66)(np.floor(XC / 3) * 0.33)
    q0, q1, q2 = np.quantile(fac[m & (XC < 104)], [0.22, 0.62, 0.9])     # value shares fixed by rank
    c = np.where(fac > q1, g[2], g[3])
    c = np.where(fac > q2, g[1], c)
    c = np.where((fac < q0) | ((band < 0.3) & (d > 6)), g[4], c)
    # dark lichen/water patches (ref-1 left: grey granite mottled darker)
    c = np.where((fac < q1) & (n3(XC * 0.16, YC * 0.09) > 0.64), g[4], c)
    c = np.where((d > 30) & (n2(XC * 0.07, YC * 0.06) > 0.5), g[4], c)
    c = np.where(d < 1.0, g[1], c)
    st = (v1(np.floor(XC / 2) * 0.8) > 0.84) & (d > 2) & (d < 8 + v1(XC * 0.13 + 7) * 34)
    c = np.where(st, np.where(c == g[1], g[3], g[4]), c)
    # c6 (lead-review-c5: far left grey cliff read as one flat slab, x 0-20 art all g[4]): broad slanted
    # buttress facets in three values with a dark crack along each facet's shaded side, only where it was flat
    f2 = vnoise2(71)((XC + YC * 0.45) * 0.11, YC * 0.04) * 0.8 + vnoise2(72)(XC * 0.3, YC * 0.12) * 0.2
    lw_ = m & (XC < 30) & (d > 3)
    lc = np.where(f2 > 0.48, g[3], g[4])
    lc = np.where(f2 > 0.66, g[2], lc)
    crk = (f2 < 0.48) & (np.roll(f2, -2, axis=1) >= 0.48)              # shade side of a lit facet: a crack
    lc = np.where(crk, g[5], lc)
    c = np.where(lw_ & (c == g[4]), lc, c)
    gully = np.zeros((H, W), bool)
    for gx, k, w in ((22, 0.05, 2.5), (50, 0.12, 3.0), (78, 0.08, 2.0)):
        cx_ = gx + (YC - 80) * k + (vnoise(67)(YC * 0.2 + gx) - 0.5) * 3
        gully |= (np.abs(XC - cx_) < w + d * 0.03) & (d > 3)
    c = np.where(gully, g[5], c)
    foot = 40 + vnoise(68)(XC * 0.08) * 22 - np.clip(XC - 60, 0, 60) * 0.25 - np.clip(XC - 64, 0, 44) * 1.25   # c7: no rock fang into the forest
    tr = (d > foot) | (gully & (d > foot - 14 + vnoise(69)(XC * 0.4) * 6)) | (XC > 84 + (vnoise(70)(YC * 0.3) - 0.5) * 4)   # c7: forested toe
    # two benches stepping the cliffs (ref-1 left: forested ledges between cliff bands), each with a stand on
    # top and a shaded cliff step below, broken where gullies cut them
    # c4: the bench belts read as vines on bare rock (lead-review-c3): only the rock steps remain, forest
    # grows on the talus foot and up the gullies' lower ends
    for i, (by0, slope, x0, x1) in enumerate(((20, 0.10, 4, 70), (34, -0.06, 16, 92))):
        ly = NWALL[XX] + by0 + (XC - x0) * slope + (vnoise(140 + i)(XC * 0.07) - 0.5) * 5
        span = (XC > x0 + vnoise(150 + i)(YC * 0.1) * 6) & (XC < x1)
        c = np.where(span & (YC >= ly + 0.5) & (YC < ly + 3.5) & m & ~gully, g[3], c)
    tr &= m
    tr = drop_small(tr, 30)
    c = np.where(tr, forest_patch(P, tr, np.zeros_like(tr), 65), c)
    img[m] = c[m]


def face_in(y):
    """Inner edge of the dark face plane: narrow under the summit lip, widening downward (ref-1, ref-5)."""
    return face_x(y) + 9.0 + (y - 30) * 0.42                          # ~1/4-1/3 of the dome's width (ref-5)


def paint_massif(P, img, dusk=False):
    """Half Dome: the dark sheer face with long black streaks, the pale lit cap, and the lower massif's
    slabs, shaded NW buttress and conifer patches on the ledges. Returns (layer, mask)."""
    g, st, oak = P.ramp('gran'), P.ramp('streak'), P.ramp('oak')
    n1, n2, n3, n4 = vnoise2(71), vnoise2(72), vnoise2(73), vnoise2(74)
    v1, v2, v3 = vnoise(75), vnoise(76), vnoise(77)
    m = YC >= TOP[XX]
    d = YC - TOP[XX]
    out = np.full((H, W), -1, dtype=np.int16)

    # --- lower massif in three value planes (ref-1, ref-5): the shaded west buttress continuing the face's
    # shadow down to the canyon (one dark plane), the lit south-west wall (one pale plane with a few broad
    # sheets), and the forested bench below the dome's foot (dark crowns). No small-scale blotches.
    shade_line = 211 - (YC - 84) * 0.45 + (vnoise(96)(YC * 0.12) - 0.5) * 4   # continues the face's shadow
    lit = XC > shade_line
    # long exfoliation sheets slanting down-right: a 1-D profile across the sheets, gently broken along them
    slab = vnoise(98)((YC - (XC - 200) * 0.32) * 0.11) * 0.8 + n1(XC * 0.03, YC * 0.03) * 0.2
    # c5 (lead-review-c4: "the big lit slab is plain"): the lit wall as exfoliation sheets of uneven width
    # (4-12 px), each in one of two lit tones, with a broken 1-2 px shaded step under each sheet's lip
    # (ref-1, ref-5: overlapping shells along the dip), not broad soft bands
    sw = (YC - (XC - 200) * 0.32) + (n1(XC * 0.035 + 7, YC * 0.035) - 0.5) * 3.5
    rs = rng(301)
    sedges = [-120.0]
    while sedges[-1] < 330:
        sedges.append(sedges[-1] + 6 + rs.random() * 10)
    sedges = np.array(sedges)
    stone = rs.random(len(sedges))
    slip = rs.random(len(sedges))
    ki = np.clip(np.searchsorted(sedges, sw, side='right') - 1, 0, len(sedges) - 2)
    swid = sedges[ki + 1] - sedges[ki]
    sfu = (sw - sedges[ki]) / swid
    sheet_c = np.where(stone[ki] > 0.45, g[1], g[2])
    lip = (sfu > 1 - 2.0 / swid) & (slip[ki] > 0.4) & \
        (vnoise(302)(XC * 0.07 + ki * 3.7) > 0.38)                     # broken step: sheets end and merge
    sheet_c = np.where(lip, g[3], sheet_c)
    c = np.where(lit, sheet_c, g[4])
    c = np.where(lit & (slab < 0.22) & (n2(XC * 0.06, YC * 0.06) > 0.55), g[3], c)   # a few shaded recesses
    # the shaded buttress: its lower part sinks one more step into the canyon's shadow (ref-1 lower left)
    deep = ~lit & (YC > 128 + (XC - 120) * 0.35 + (vnoise(97)(XC * 0.15) - 0.5) * 10)
    c = np.where(deep, g[5], c)
    # c5: the shaded buttress is not one flat plane: a few steep rib edges parallel to the face's shadow line
    # (ref-1), 2 px, broken, one step darker (one step lighter where the buttress is already deep)
    bu = XC + (YC - 84) * 0.45 + (n1(XC * 0.04 + 50, YC * 0.04) - 0.5) * 5
    rb = rng(303)
    bedges = [60.0]
    while bedges[-1] < 330:
        bedges.append(bedges[-1] + 14 + rb.random() * 16)
    bedges = np.array(bedges)
    bi = np.clip(np.searchsorted(bedges, bu, side='right') - 1, 0, len(bedges) - 2)
    bf = bu - bedges[bi]
    bkeep = rb.random(len(bedges)) > 0.35
    rib = ~lit & (bf < 2) & bkeep[bi] & (vnoise(304)(YC * 0.035 + bi * 5.1) > 0.3) & (XC < shade_line - 3)
    c = np.where(rib, np.where(deep, g[4], g[5]), c)
    # c6 (buttress read as one flat plane): a few facets catch reflected light from the lit wall: one step
    # lighter on their left part, upper buttress only, so the shade reads as broad tilted planes
    bwid = bedges[bi + 1] - bedges[bi]
    refl = rng(305).random(len(bedges)) > 0.55
    facet = ~lit & ~deep & ~rib & refl[bi] & (bf > 2) & (bf < bwid * (0.4 + 0.15 * n1(XC * 0.05, YC * 0.05))) & \
        (XC < shade_line - 14) & (YC > 92) & (c == g[4])                # keep the dark margin under the face
    c = np.where(facet, g[3], c)
    # c5: the sheets continue round into the shadow: a few of their lips as dark steps on the upper buttress
    c = np.where(~lit & ~deep & lip & (stone[ki] > 0.5) & (XC < shade_line - 4), g[5], c)
    # streaks/gullies down the walls along the fall line: 2 px wide, varied length, sparse (never across a lip)
    sx = v1(np.floor(XC / 2) * 0.64) > np.where(XC > shade_line, 0.66, 0.8)
    top_s = 74 + v3(XC * 0.11) * 50
    s_len = 14 + v2(XC * 0.21) * 46
    ws = sx & (YC > top_s) & (YC < top_s + s_len)
    ws &= np.cumsum(lit & lip & (YC > top_s), axis=0) == 0              # c5: a streak ends at the next sheet lip
    c = np.where(ws, np.where(lit, g[3], np.where(deep, g[4], g[5])), c)
    # forest as coherent stands: (a) the bench under the dome's foot and the gentle shoulder, one dark mass
    # with a ragged lower edge (ref-5's dark band right of the dome); (b) stands running down a few gullies;
    # (c) two long ledge belts slanting with the sheets. Small leftovers are removed.
    # c4 (lead-review-c3): no strips on bare granite, no gully drips. Forest grows where the ground is gentle
    # (ref-1 right): (a) the whole south-east shoulder below the dome is one forested slope whose LOWER edge
    # runs down-right (the slope widens toward the frame edge), with granite outcrops breaking through it as
    # broad lit slabs; (b) the talus foot of the shaded buttress at the canyon floor (ref-1 lower middle).
    rag = (vnoise(86)(XC * 0.5) - 0.5) * 8 + (vnoise(87)(XC * 1.3) - 0.5) * 3
    shoulder_lo = 100 + np.clip(XC - 214, 0, 200) ** 1.25 * 0.62 + rag + (vnoise(89)(XC * 0.07) - 0.5) * 24 \
        + (vnoise(186)(XC * 0.16) - 0.5) * 14          # c7: bays and spurs, never one straight diagonal edge
    trees = (XC > 212 + (vnoise(85)(YC * 0.2) - 0.5) * 4) & (YC < shoulder_lo) & (d > np.where(XC > 261, 0, 2))
    # outcrops: granite steps showing through the stand along the sheets' dip (ref-1: grey ribs and slab
    # steps in the forest), angular, never round pills
    # c7 (findings-c6: outcrops read as grey ribbons with ruled top edges laid across the forest): separate
    # blocky granite outcrops on the shoulder, each a squat block wider at its foot, its top stepped in 2-3 px
    # treads, its sides slanting out (ref-1 right: grey slab steps standing out of the trees)
    outcrop = np.zeros((H, W), bool)
    vo = vnoise(99)
    # irregular slab exposures (2-D noise, x on 2 px) with a stepped top, varied in size, no repeated shape
    on_ = vnoise2(197)((np.floor(XC / 2) * 2 + 0.45 * YC) * 0.08, (YC - 0.45 * np.floor(XC / 2) * 2) * 0.16) + (vnoise2(198)(XC * 0.25, YC * 0.3) - 0.5) * 0.12
    outcrop |= (on_ > 0.72) & (XC > 268)
    for bx, by, bw, bh in ():
        top_b = by - bh / 2 + np.floor(vo(np.floor(XC / 3) * 0.9 + bx) * 3) - 1
        bot_b = by + bh / 2 + (vo(XC * 0.4 + by) - 0.5) * 2
        hw_ = bw / 2 + np.clip(YC - top_b, 0, None) * 0.35
        outcrop |= (YC >= top_b) & (YC <= bot_b) & (np.abs(XC - bx - (YC - by) * 0.15) <= hw_)
    outcrop &= (YC < shoulder_lo - 4) & (d > 6) & (XC > 226)
    outcrop = drop_small(outcrop, 20)
    trees &= ~outcrop
    talus_top = 170 - np.clip(XC - 100, 0, 120) * 0.12 + rag * 0.8 + (vnoise(84)(XC * 0.09) - 0.5) * 8
    trees |= (YC > talus_top) & (XC < shade_line + 6)
    trees &= m & (YC < 196)
    trees = drop_small(trees, 30)
    fc = forest_patch(P, trees, lit, 78)
    oaks = drop_small(trees & (n4(XC * 0.1 + 40, YC * 0.1) > 0.8) & (YC > 140) & lit & (XC < 200), 25)   # c5
    fc = np.where(oaks, np.where(np.roll(trees, 1, 0), oak[1], oak[0]), fc)
    c = np.where(trees, fc, c)
    # outcrop shading: grey granite showing through the stand (ref-1), never brighter than the lit wall:
    # a lit top, a grey body, a shaded foot (sun from the upper left)
    ob = outcrop & ~trees & m
    ab1, ab2, bl1, bl2 = (np.zeros_like(ob) for _ in range(4))
    ab1[1:] = ob[:-1]
    ab2[2:] = ob[:-2]
    bl1[:-1] = ob[1:]
    bl2[:-2] = ob[2:]
    # c6 (outcrops read as flat grey boxes): the body splits into a lit and a shaded facet along a slanting
    # joint, so every outcrop reads as a tilted granite step, not a flat card
    fac_o = vnoise2(98)((XC - YC * 0.9) * 0.1, YC * 0.06) > 0.5
    oc_c = np.where(fac_o, g[3], g[4])
    oc_c = np.where(~ab1 | ~ab2, g[2], oc_c)
    oc_c = np.where(~bl1 | ~bl2, np.where(fac_o, g[4], g[5]), oc_c)
    c = np.where(ob, oc_c, c)
    up = np.zeros_like(trees)
    up[:-1] = trees[1:]
    tip = up & ~trees & (vnoise(88)(XC * 1.9) > 0.5) & (d > 2)          # spire tips above each patch
    c = np.where(tip, np.where(lit, P('con', 1), P('con', 2)), c)
    # c4: the shoulder skyline is the forest's own crown edge, broken by a few 2-row lit granite knobs
    c = np.where((d < 2) & (XC > 261) & (vnoise(93)(XC * 0.25) > 0.62), g[1], c)
    c = np.where((d < 1) & (XC < 184), g[3], c)

    # --- the dome
    base = 84 + vnoise(79)(XC * 0.18) * 6
    dome = m & (YC < base) & (XC >= face_x(YC) - 0.5) & (XC < 262)
    face = dome & (XC < face_in(YC))
    capd = YC - cap_top(XC)
    # cap: one calm lit granite, brightest on the sunlit crown, turning grey on the right flank
    capc = np.full((H, W), g[1], dtype=np.int16)
    # c7: the sunlit crown ends on a slanting, slightly wavy line (no vertical seam where it met x = DCX + 8)
    capc = np.where((capd < 7 + (DCX - XC) * 0.15) & (XC < 228 - capd * 1.4 + (vnoise(187)(YC * 0.4) - 0.5) * 3), g[0], capc)
    flank = XC > 233 + (YC - 30) * 0.32 + (vnoise(80)(YC * 0.3) - 0.5) * 3      # c7: the east flank turns away
    capc = np.where(flank, g[2], capc)
    # one exfoliation shell edge: c5 an arc concentric with the cap (was horizontal ruled blocks), broken,
    # 2 px, plus a short inner arc (ref-1/ref-5: the shells curve with the dome)
    # c7: the shells follow the re-traced cap outline (Euclidean distance in from the cap curve), not a circle
    ox = np.arange(186.0, 263.0, 0.5)
    oy = cap_top(ox)
    dist = np.full((H, W), 99.0)
    ys, xs_ = np.nonzero(dome & (YC < 90))
    dd = np.sqrt((xs_[:, None] + 0.5 - ox[None]) ** 2 + (ys[:, None] + 0.5 - oy[None]) ** 2).min(axis=1)
    dist[ys, xs_] = dd
    ang = np.arctan2(YC - 78, XC - 216)
    arc1 = (np.abs(dist - 6.5 - (vnoise(81)(ang * 5) - 0.5) * 1.6) < 1.0) & (vnoise(85)(ang * 9) > 0.18)
    arc2 = (np.abs(dist - 13) < 1.0) & (ang > -1.2) & (ang < -0.45)
    sheet = arc1 & (XC > 224) & (YC < base - 6)                  # c7: one shell edge (two read as scratches)
    capc = np.where(sheet, g[3], capc)
    capc = np.where((YC > base - 5) & (vnoise(82)(XC * 0.4) > 0.4), g[2], capc)   # the cap's foot
    # faint water streaks down the cap's front (ref-5), 1-2 px, sparse, of varied length
    cst = (vnoise(89)(np.floor(XC / 2) * 1.1) > 0.8) & (capd > 5) & (capd < 8 + vnoise(90)(XC * 0.3) * 26) & ~flank
    capc = np.where(cst, g[2], capc)
    # face: two broad shaded values in vertical bands, long black water streaks from the rim
    fu = XC - face_x(YC)
    facec = np.where(v1(fu * 0.22 + 40) > 0.45, g[5], g[4])
    if dusk:                                                           # alpenglow: the low sun lights the face
        facec = np.where(v1(fu * 0.22 + 40) > 0.45, g[1], g[2])
    sk = v2(fu * 0.55 + 13)
    sl = 8 + v3(fu * 0.35 + 4) * 52
    fstreak = (sk > 0.62) & (YC - 32 < sl)
    facec = np.where(fstreak, np.where(sk > 0.8, st[1], st[0]), facec)
    facec = np.where(fu < 1.0, g[3], facec)                            # the sheared edge
    c = np.where(dome, capc, c)
    c = np.where(face, facec, c)
    # trees on the ledge round the dome's foot (ref-1 the dark band where cap meets the shoulder)
    footband = m & (YC >= base - 1) & (YC < base + 4 + vnoise(83)(XC * 0.3) * 4) & (XC > face_in(YC)) & \
        (n2(XC * 0.3, YC * 0.3) > 0.35)
    c = np.where(footband, forest_patch(P, footband, lit, 84), c)
    out[m] = c[m]
    return out, m


def paint_canyon(P, img):
    """c7 (lead-review-c6: the lit slab ran straight into the overlook): Tenaya Canyon's shaded depths between
    the dome's foot and Glacier Point, 1,000 m below us (ref-1: the dark forested slot under the massif).
    The slab's last rows fall into shadow, then one stand of conifers in shade with a ragged crown edge."""
    g, con = P.ramp('gran'), P.ramp('con')
    top = CANYON[XX]
    zone = XC > 96
    sh = zone & (YC >= top - 5 - vnoise(171)(XC * 0.2) * 3) & (YC < top)
    src = img.copy()
    lut = {g[i]: g[min(5, i + 2)] for i in range(6)}
    for a, b in lut.items():
        img[sh & (src == a)] = b
    tips = (vnoise(172)(XC * 0.9) - 0.5) * 3 + np.where(vnoise(173)(XC * 0.35) > 0.7, -3, 0)
    # forest climbing the slab's gullies in tapered tongues (ref-1: trees run up the cracks), so the edge
    # against the rock is never a ruled line
    for gx, gh, hw in ((150, 9, 4), (171, 6, 3), (199, 12, 4.5), (222, 8, 3.5), (241, 14, 5), (258, 7, 3)):
        tips = tips - np.clip(1.6 * (1 - np.abs(XC - gx - (top - YC) * 0.25) / hw), 0, 1) * gh
    m = zone & (YC >= top + tips)
    m = drop_small(m, 30)
    c = forest_patch(P, m, np.zeros_like(m), 174)
    # deeper shade toward the canyon floor: the crowns keep their texture, one value darker (no flat blobs)
    deep = (YC > top + 8 + vnoise(175)(XC * 0.15) * 5)
    sh1 = {con[0]: con[1], con[1]: con[2], con[2]: con[3]}
    c2 = c.copy()
    for a, b in sh1.items():
        c2[c == a] = b
    c = np.where(deep, c2, c)
    img[m] = c[m]


def paint_valley(P, img):
    """Tenaya Canyon floor deep in shade: conifer crowns with a few oaks, darker in its depths."""
    con, oak = P.ramp('con'), P.ramp('oak')
    n, n2 = vnoise2(81), vnoise2(82)
    m = YC >= VFLOOR[XX]
    c = forest_patch(P, m, np.zeros_like(m), 85)
    oakm = drop_small((n2(XC * 0.12, YC * 0.12) > 0.87) & (YC > VFLOOR[XX] + 3) & m, 25) & False   # c5: off
    c = np.where(oakm, oak[1], c)                                       # (slivers read as olive scratches)
    img[m] = c[m]


def paint_foreground(P, img, night):
    """Glacier Point: exfoliation slabs, sandy gravel, manzanita mats, railing; trees drawn separately."""
    g, sand, manz = P.ramp('gran'), P.ramp('sand'), P.ramp('manz')
    n, n2, n3 = vnoise2(91), vnoise2(92), vnoise2(93)
    m = YC >= APRON[XX]
    d = YC - APRON[XX]
    # rounded slabs: big elliptical sheets, lit tops, darker foot rows (ref-2, ref-3)
    r = rng(94)
    c = np.where(n(XC * 0.1, YC * 0.2) > 0.5, sand[0], sand[1])
    slabs = [(150 + r.random() * 175, 188 + r.random() * 22, 10 + r.random() * 22, 3 + r.random() * 5)
             for _ in range(11)]
    slabs.sort(key=lambda s: s[1])
    for sx, sy, rx, ry in slabs:
        e = ((XC - sx) / rx) ** 2 + ((YC - sy) / ry) ** 2
        inside = (e < 1) & (YC < sy + ry * 0.5)
        top = YC < sy - ry * 0.35
        foot = YC > sy + ry * 0.15
        cc = np.where(top, g[1], np.where(foot, g[3], g[2]))
        c = np.where(inside, cc, c)
    c = np.where(d < 1, g[1], c)
    # c7 (findings-c6: mats were flat-topped green blocks of one construction): manzanita / huckleberry-oak
    # shrubs as clusters of rounded domes of different width and height (cosine profile, ragged by a little
    # noise), lit on the upper left, shaded on the lower right, dark red stems showing at the foot in places
    mats = [(166, 199, 12, 6), (214, 193, 9, 4), (250, 191, 7, 4), (300, 202, 18, 7), (186, 205, 10, 5)]
    rm = rng(97)
    hn = vnoise(98)
    for mx, my, rx, ry in mats:
        domes = []
        nd = 2 + int(rm.random() * 2) + (rx > 14)
        for j in range(nd):
            dx_ = mx - rx * 0.7 + rx * 1.4 * (j + 0.5) / nd + (rm.random() - 0.5) * rx * 0.3
            domes.append((dx_, rx / nd * (1.0 + rm.random() * 0.6), ry * (0.6 + rm.random() * 0.5)))
        domes.sort(key=lambda q: q[2])
        for dx_, w_, h_ in domes:
            for x in range(int(dx_ - w_), int(dx_ + w_) + 1):
                if not 0 <= x < W:
                    continue
                u = (x + 0.5 - dx_) / w_
                if abs(u) > 1:
                    continue
                hh = int(round(h_ * math.cos(u * math.pi / 2) ** 0.7 + (hn(x * 0.8 + dx_) - 0.5) * 1.4))
                if hh < 1:
                    continue
                yb = int(my)
                for k in range(hh + 1):
                    y = yb - k
                    if not 0 <= y < H:
                        continue
                    if k == 0:
                        col = P('stem') if (abs(u) < 0.5 and (x % 4 == 1)) else manz[2]
                    elif k >= hh - 1 and u < 0.3:
                        col = manz[0]
                    elif u > 0.4 or k <= 1:
                        col = manz[2]
                    else:
                        col = manz[1]
                    c[y, x] = col
    img[m] = c[m]
    # the left foreground: a granite knob under the Jeffrey pine, with mats (ref-5)
    knob = prof([(0, 176), (14, 172), (30, 174), (46, 182), (58, 193), (66, 205)], 95, 0.8, 4)
    mk = YC >= knob[XX]
    dk = YC - knob[XX]
    # c5 (lead-review-c4: "the near grey boulder is bland"): an exfoliating granite knob, lit from the upper
    # left: a pale crown, one sheet lip curving round it, a shaded right flank, a crack, pine-needle duff
    # under the pine and a manzanita mat seated on the crest (ref-5)
    kc = np.where(XC < 22 + (YC - 172) * 0.9, g[4], g[5])                       # lit left / shaded right
    kc = np.where(XC > 34 + (YC - 180) * 0.5, g[5], kc)                          # flank turning from the sun
    # c6 (lead-review-c5 'flat slab', far left 0-380 x 560-1000 full frame): the lit sheet above the lip one
    # value lighter, a second, lower lip, and soft 2-D weathering patches on the lit face
    lipd = 9 + (n3(XC * 0.12, 3.0) - 0.5) * 3                                     # one sheet lip round the knob
    lit_side = XC < 22 + (YC - 172) * 0.9
    kc = np.where(lit_side & (dk < lipd) & (XC < 34), g[3], kc)
    wpatch = vnoise2(96)(np.floor(XC / 2) * 0.16, YC * 0.13) > 0.64
    kc = np.where(lit_side & wpatch & (dk > 3), np.where(kc == g[3], g[4], g[5]), kc)
    kc = np.where((dk < 5 + n3(XC * 0.2, 1.0) * 2) & (XC < 40), g[2], kc)       # pale crown
    kc = np.where((dk < 5 + n3(XC * 0.2, 1.0) * 2) & (XC >= 40), g[4], kc)
    lip2 = lipd + 14 + (n3(XC * 0.1, 6.0) - 0.5) * 4
    kc = np.where((dk >= lip2) & (dk < lip2 + 2) & (XC > 2) & (XC < 30), g[5], kc)
    kc = np.where((dk >= lip2 + 2) & (dk < lip2 + 5) & (XC < 18), g[3], kc)
    kc = np.where((dk >= lipd) & (dk < lipd + 2) & (XC > 6), g[5], kc)
    kc = np.where((dk >= lipd + 2) & (dk < lipd + 6) & (XC < 26), g[4], kc)      # the sheet below, lit again
    crack = (np.abs(XC - (26 + (YC - 178) * 0.35)) < 1.0) & (dk > lipd + 2) & (dk < lipd + 14)
    kc = np.where(crack, g[5], kc)
    kc = np.where((dk < 2) & (XC > 6) & (XC < 26) & (n2(XC * 0.5, 4.0) > 0.35), sand[1], kc)   # needle duff
    kc = np.where(dk < 1, np.where(XC < 40, g[3], g[4]), kc)
    img[mk] = kc[mk]


def paint_railing(P, img):
    """The brown steel railing along the overlook's lip (ref-2): posts every 13 px, two rails, ~1 m.
    c7 (findings-c6: 1-px rails stepping with the ground, posts ending in mid-air): two 2-row rails that run
    level along a smoothed lip, 2-px posts set into the platform (their feet one row into the gravel)."""
    rail = P.ramp('rail')
    x0, x1 = 196, 318
    ap = np.convolve(np.pad(APRON, 8, mode='edge'), np.ones(17) / 17, mode='same')[8:-8]
    for x in range(x0, x1 + 1):
        base = int(round(ap[x])) - 1
        for y in (base - 6, base - 5):
            img[y, x] = rail[0]
        for y in (base - 3, base - 2):
            img[y, x] = rail[1]
        if (x - x0) % 13 in (0, 1):
            foot = max(base + 1, int(round(APRON[x])))
            for y in range(base - 6, foot + 1):
                img[y, x] = rail[0] if (x - x0) % 13 == 0 and y < base - 4 else rail[1]


def conifer_tufts(img, P, cx, base, h, r, kind):
    """Jeffrey pine (open, irregular crown of needle tufts on a straight orange trunk) or red fir (narrow
    regular spire, short horizontal branches)."""
    con, bark = P.ramp('con'), P.ramp('bark')
    if kind == 'jeffrey':
        trunk_top = base - h + 6
        plate_len = [5, 8, 6, 9, 4, 7, 6]
        bounds, yy, pi = [], trunk_top, 0
        while yy < H:                                           # irregular bark plates (ref-5: cinnamon plates)
            bounds.append((yy, yy + plate_len[pi % 7], pi))
            yy += plate_len[pi % 7] + 1
            pi += 1
        for y in range(trunk_top, H):                           # trunk tapering 3 -> 5 px
            k = (y - trunk_top) / (H - trunk_top)
            half = 1 if k < 0.35 else 2
            plate = next((p for a, b, p in bounds if a <= y < b), None)
            plate_r = next((p for a, b, p in bounds if a <= y + 3 + (y // 11) % 3 < b), None)   # c6: staggered
            for dx in range(-half, half + 1):
                x = cx + dx
                if 0 <= x < W and 0 <= y < H:
                    # c6: the right-hand plates are offset from the left ones, so fissures step like a jigsaw
                    # instead of ruling the trunk with evenly spaced horizontal ticks (a ladder)
                    pl = plate_r if (half == 2 and dx >= 0) else plate
                    shade = dx >= half - (1 if half == 2 else 0) and dx > 0
                    if shade or pl is None:                     # shaded side, and the 2-px fissure between plates
                        col = bark[1] if shade or dx in (-1, 0) else bark[0]
                    else:
                        hl = (half == 2 and dx in (-2, -1) and pl % 3 != 1) or (half == 1 and dx == -1 and
                                                                              pl % 3 == 0)
                        col = bark[2] if hl else bark[0]
                    img[y, x] = col
        # crown: open, irregular masses of needle tufts on upswept branches over the upper 60 %, with sky
        # showing between the masses (ref-5's pine on the left, ref-3)
        tufts = []
        for i in range(54):                                     # c7: a fuller crown (findings-c6)
            t = (i + r.random() * 0.8) / 54
            ty = base - h + 3 + t * h * 0.6
            side = -1 if r.random() < 0.5 else 1
            reach = (1 + math.sin(min(1.0, t * 1.3) * math.pi * 0.85) * 15) * (0.35 + r.random() * 0.75)
            tufts.append((cx + side * reach, ty, 3.5 + r.random() * 4.0, 2.2 + r.random() * 1.8, side))
        for tx, ty, rx, ry, side in tufts:                      # branches first, upswept toward the tuft
            for x in range(int(min(cx, tx)), int(max(cx, tx)) + 1):
                f = abs(x - cx) / max(1.0, abs(tx - cx))
                yb = int(round(ty + 2 - f * 2))
                if 0 <= x < W and 0 <= yb < H:
                    img[yb, x] = bark[1]
        for tx, ty, rx, ry, side in tufts:                      # c5: each tuft a ragged cluster of needle bunches
            subs = [(tx + (r.random() - 0.5) * rx * 1.4, ty + (r.random() - 0.6) * ry * 1.0,
                     1.6 + r.random() * 1.5, 1.3 + r.random() * 1.0) for _ in range(3 + int(r.random() * 3))]
            for qx, qy, qrx, qry in sorted(subs, key=lambda q: q[1]):
                for y in range(int(qy - qry) - 1, int(qy + qry) + 2):
                    for x in range(int(qx - qrx) - 1, int(qx + qrx) + 2):
                        nx, ny = (x + 0.5 - qx) / qrx, (y + 0.5 - qy) / qry
                        if 0 <= x < W and 0 <= y < H and nx * nx + ny * ny <= 1:
                            img[y, x] = con[1] if ny < -0.3 and nx < 0.4 else con[2] if ny < 0.45 else con[3]
        for y in range(base - h - 1, base - h + 4):              # the leader
            for x in range(cx - 1, cx + 2):
                if 0 <= y < H and not (y == base - h - 1 and x != cx):
                    img[y, x] = con[1] if x <= cx else con[2]
    else:                                                       # red fir spire
        for y in range(base - h, base + 1):
            img[y, cx] = bark[1]
        # c5: tiers of short drooping branches (uneven 3-5 px), each tier widest at its drooping tips and
        # lit on its upper-left; a dark row under each tier's inner half; serrated, not a flat triangle
        tiers, y, rr = [], base - h + 3, r
        while y < base - 2:
            p = 3 + int(rr.random() * 3)
            tiers.append((y, min(base - 2, y + p)))
            y += p
        for k in range(2, h - 2):
            yy = base - h + k
            img[yy, cx] = con[1]
        for t0, t1 in tiers:
            for yy in range(t0, t1):
                f = (yy - t0) / max(1, t1 - t0 - 1)                     # 0 at tier top, 1 at its tips
                frac = (yy - (base - h)) / h
                half = int(round(frac * h * 0.2 * (0.45 + 0.55 * f) + 0.5 + (rr.random() < 0.35)))
                for dx in range(-half, half + 1):
                    # c6 (red firs blended into the forest): near trees as dark silhouettes (con[3]) against the
                    # lighter far stands, tier tops one step lighter on the sunlit left (2 px, no specks)
                    if dx < 0:
                        col = con[2] if (yy == t0 and -half < dx <= -half + 2) else con[3]
                    else:
                        col = con[3]
                    if yy == t1 - 1 and 0 <= dx < half - 1:
                        col = con[3]                                    # shadow under the tier
                    img[yy, cx + dx] = col
        for yy in range(base - h - 1, base - h + 3):                    # leader (c6: part of the silhouette)
            img[yy, cx] = con[3]
        img[base - h + 2, cx - 1] = con[2]
        img[base - h + 2, cx + 1] = con[3]


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'gran', 'cr'}, {'con', 'oak'}])
        img = np.zeros((H, W), dtype=np.int16)
        paint_sky(P, img, 98, calm=70)                          # band seams at y 75 and 96: none in the title rows
        self.skyset = set(P.ramp('sky'))
        if night:
            # c7 (findings-c6: the same crescent sprite in every night scene): a first-quarter-plus moon, the lit
            # side toward the set sun in the west (left), a crisp flat disc cut by its own shadow ellipse
            mr, mcx, mcy = 5.2, 276, 21
            for y in range(int(mcy - mr) - 1, int(mcy + mr) + 2):
                for x in range(int(mcx - mr) - 1, int(mcx + mr) + 2):
                    if math.hypot(x + 0.5 - mcx, y + 0.5 - mcy) <= mr and \
                            ((x + 0.5 - mcx - mr * 0.55) / (mr * 0.75)) ** 2 + ((y + 0.5 - mcy) / mr) ** 2 > 1:
                        img[y, x] = P('sun')
        self.moon_disc = (np.hypot(XC - 276, YC - 21) <= 6.0) if night else None
        self.sky = img.copy()
        land = img.copy()
        paint_far(P, land)
        r = rng(19)
        # summer cumulus building over the High Sierra behind the shoulder (notes: low on the right)
        self.cloud = (cloud_sprite(P, r, 46, 21), 268, 43)   # c7: taller, heaped; its base hidden by the ridge
        self.cloud2 = (cloud_sprite(P, r, 26, 9), 236, 58)
        self.land_far = land.copy()
        paint_clouds_rest(P, land)
        paint_gulf(P, land)
        paint_nwall(P, land, night)
        hero, hm = paint_massif(P, land, dusk=tod == 'dusk')
        land[hm] = hero[hm]
        self.hero_mask = hm
        paint_canyon(P, land)
        paint_valley(P, land)
        if tod == 'dusk':
            # sunset: the canyon and the lower massif lie in the shadow of the Glacier Point rim; the
            # shadow line climbs the walls, leaving the dome, the shoulder and Clouds Rest's crest in glow
            g, crr, con = P.ramp('gran'), P.ramp('cr'), P.ramp('con')
            lut = {g[i]: g[min(5, i + 2)] for i in range(6)}
            lut.update({crr[i]: crr[min(3, i + 2)] for i in range(4)})
            lut.update({con[i]: con[min(3, i + 1)] for i in range(4)})
            shadow = YC > 104 + vnoise(91)(XC * 0.06) * 10 + np.clip(XC - 200, 0, 120) * -0.05
            src = land.copy()
            for a, b in lut.items():
                land[(src == a) & shadow] = b
        paint_foreground(P, land, night)
        sky_px = land == self.sky
        despeckle(land, mask=~sky_px, passes=2)                 # noise-driven single pixels only
        paint_railing(P, land)
        conifer_tufts(land, P, 24, 186, 112, rng(7), 'jeffrey')
        conifer_tufts(land, P, 304, 186, 42, rng(8), 'fir')
        conifer_tufts(land, P, 290, 184, 24, rng(9), 'fir')
        self.land = land
        if night:
            # a designed night: the moon (low in the east, upper right) lights only the dome's cap and the
            # high crests; everything below sinks two steps into shadow, so the dome is the brightest land
            g, crr = P.ramp('gran'), P.ramp('cr')
            lut = {g[i]: g[min(5, i + 2)] for i in range(6)}
            lut.update({crr[i]: crr[min(3, i + 1)] for i in range(4)})
            capzone = (YC < 88) & (XC > 186) & (XC < 264)
            src = land.copy()
            # c7 (findings-c6: at night the west buttress merged with the canyon walls behind): the hero massif
            # below the cap sinks only one step, the land around it two, so the dome's buttress keeps its ribs
            # and stands a value above the far walls
            lut1 = {g[i]: g[min(5, i + 1)] for i in range(6)}
            herozone = self.hero_mask & ~capzone
            for a, b in lut1.items():
                land[(src == a) & herozone] = b
            for a, b in lut.items():
                land[(src == a) & ~capzone & ~herozone] = b
            # c7 (findings-c6: the night platform was nearly as light as the dome): the overlook in front lies
            # one more step down, so the moonlit cap stays the brightest land
            sand = P.ramp('sand')
            fg = (YC >= APRON[XX] - 8) | ((XC < 64) & (YC > 171 + np.clip(XC - 30, 0, 40) * 0.6))
            lut2 = {g[i]: g[min(5, i + 1)] for i in range(6)}
            lut2.update({sand[0]: sand[1], sand[1]: g[5]})
            src = land.copy()
            for a, b in lut2.items():
                land[(src == a) & fg] = b
        self.stars = star_field(63, 140, 70)                    # c7: own scatter (seed 5 is shared with Fuji/Hallasan)

    def frame(self, fi):
        P = self.P
        img = self.sky.copy()
        mark('sky', img)
        if self.night:
            draw_stars(P, img, self.stars, fi, NF, sky=self.skyset)
            img[self.moon_disc] = self.sky[self.moon_disc]          # c7: no star inside the moon's dark limb
        mark('stars', img)
        # clouds behind the hero and the High Sierra's far ridge? no: the cumulus stands over the far ridge
        land_mask = self.land != self.sky
        for spr, x, y in (self.cloud2, self.cloud):
            blit(img, spr, x, y)
        mark('clouds', img)
        far_mask = self.land_far != self.sky
        img[far_mask] = self.land_far[far_mask]
        img[land_mask] = self.land[land_mask]
        despeckle(img, mask=land_mask | far_mask, passes=2)   # land only: stars, moon and sky untouched
        mark('land', img)
        if not self.night:
            draw_birds(img, P('bird'), fi, NF, 112, flock=((0, 0), (-10, 4)), ymax=160)   # two ravens over the gulf
        mark('birds', img)
        return img


def main():
    out = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(out, exist_ok=True)
    stats = {}
    for tod in ('noon', 'dusk', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, out, PEAK, HOURS[tod])
        stats[tod] = dict(palette_entries=len(sc.P.cols), colours_in_frame=int(len(np.unique(f0))),
                          check=check_png(app, sc.P))
        if '--loop' in sys.argv and tod == 'noon':
            frames = [sc.frame(i) for i in range(NF)]
            stats[tod]['seam_diff_pixels'] = seam_diff(frames, sc.frame(NF))
            steps = [int((frames[i] != frames[(i + 1) % NF]).sum()) for i in range(NF)]
            stats[tod]['seam_step_changed_px'] = steps[-1]
            stats[tod]['max_ordinary_step_px'] = max(steps[:-1])
            save_gif(sc.P, frames, os.path.join(out, f'b-pixel-{PEAK}-loop.gif'), frame_ms=FRAME_MS)
    if '--export' in sys.argv:                                   # the app's layer folder (summit-pixel-layers/1)
        exp = sys.argv[sys.argv.index('--export') + 1]
        res = export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'dusk': 'dusk', 'night': 'night'}, exp, NF,
                           FRAME_MS, phases={'night': 'night', 'blue': 'night', 'dawn': 'noon', 'goldenAM': 'noon',
                                             'day': 'noon', 'goldenPM': 'dusk', 'dusk': 'dusk'},
                           check='--check' in sys.argv)
        stats['export'] = dict(dir=exp, differing_px=res)
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
