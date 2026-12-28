"""Kilimanjaro (Kibo) from Moshi as a screen-printed park poster.

Telephoto framing (fov 26 deg, as ref-1 / ref-6), vertical exaggeration 1.1x.
Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python kilimanjaro.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=2900, forest_slope=40, grass_slope=2.0, grass_below=1300,
    grass_above=(2900, 4300, 30),                  # heath and moorland above the forest
    snow=dict(line=5150, amp=160, wavelength_m=900, slope_lo=26, slope_max=46, slope_m_per_deg=25, seed=9),
    haze_km=[6.0, 16.0, 26.0], mode=9,
    grass_rock_below=4000,     # cycle 18: no stray purple rock blotches on the low moorland (far left)
)

SKY_EDGES = [1.0, 2.6, 4.6, 6.8, 9.0, 11.2, 13.4]

DAY = dict(
    sun_az=165, sun_alt=68, tone_edges=[0.75, 0.93],
    sky_edges=SKY_EDGES,
    sky=[(246, 230, 196), (238, 228, 204), (216, 224, 216), (188, 214, 222), (160, 198, 220),
         (134, 180, 214), (112, 162, 206), (94, 144, 196)],
    haze=(168, 184, 204), haze_amt=[0.0, 0.25, 0.44, 0.55], snow_haze=0.15,
    pal=dict(snow=[(186, 198, 224), (236, 240, 246), (254, 252, 246)],
             rock=[(92, 82, 104), (128, 104, 112), (166, 134, 124)],
             forest=[(30, 58, 52), (42, 74, 58), (64, 96, 64)],
             # cycle 13 (auditor: "muddy khaki slopes clash"; ref-1: hazy blue-green at distance): cooler moorland
             grass=[(92, 108, 96), (118, 132, 112), (146, 156, 124)]),
    cloud=[(252, 248, 238), (222, 226, 232)],
    bank=(28, 40, 34), tree=(20, 28, 24), field=[(176, 158, 96), (110, 112, 72), (78, 86, 60)],
)

NIGHT = dict(
    sun_az=160, sun_alt=35, tone_edges=[0.62, 0.9], moon_light=True,     # moon-side face lit
    sky_edges=SKY_EDGES,
    sky=[(92, 86, 140), (78, 74, 130), (64, 62, 118), (52, 50, 104), (42, 42, 90), (34, 34, 78),
         (26, 28, 66), (20, 22, 56)],
    haze=(80, 78, 132), haze_amt=[0.0, 0.16, 0.32, 0.42], snow_haze=0.2,
    pal=dict(snow=[(124, 132, 188), (178, 184, 224), (228, 232, 250)],
             rock=[(36, 32, 68), (50, 44, 84), (66, 58, 104)],
             forest=[(18, 24, 48), (24, 32, 58), (32, 42, 70)],
             grass=[(30, 32, 60), (38, 40, 70), (48, 50, 82)]),
    cloud=[(120, 120, 172), (92, 92, 148)],
    stars=True, star=(250, 246, 226),
    moon=(352.5, 13.0, 11.0), moon_xy=(0.885, 0.15), moon_col=(248, 242, 216), moon_halo=(60, 58, 112),
    bank=(14, 16, 36), tree=(10, 12, 28), field=[(44, 44, 80), (30, 32, 60), (24, 26, 50)],
    lights=dict(clusters=0, after=True, seed=9,
                groups=[(0.27, 0.878, 8, 0.03), (0.60, 0.868, 6, 0.025), (0.655, 0.884, 4, 0.014)],
                colour=(255, 206, 130), glow=(48, 48, 86)),          # farm villages on the plain
)

NIGHT = T.moonlit(NIGHT, cloud=[(150, 152, 206), (108, 110, 172)])  # cycle 4: house moonlit palette; clouds
# stay below the moonlit snow in value so Kibo is the lightest thing
# cycle 15 (lead c14: "the belt reads as flat lavender strips"): a wider value step inside the belt, moonlit
# crescents on the billow tops a little under Kibo's lit snow, the body a deep shaded indigo, so the lobes read
# as round volumes lit from the moon's side rather than a flat lavender band
NIGHT = dict(NIGHT, cloud=[(178, 180, 228), (66, 68, 128)])

DAWN = dict(
    sun_az=100, sun_alt=7, tone_edges=[0.3, 0.6], shadow_below=4600,
    sky_edges=SKY_EDGES,
    sky=[(252, 214, 160), (250, 198, 150), (240, 182, 150), (218, 168, 160), (186, 156, 172),
         (150, 142, 176), (120, 126, 172), (96, 110, 164)],
    haze=(200, 160, 170), haze_amt=[0.0, 0.22, 0.4, 0.5], snow_haze=0.15,
    pal=dict(snow=[(162, 150, 198), (246, 204, 196), (255, 234, 214)],
             rock=[(78, 60, 96), (146, 88, 100), (196, 118, 108)],
             forest=[(34, 36, 62), (46, 46, 70), (66, 62, 80)],
             grass=[(70, 58, 82), (100, 80, 92), (134, 104, 100)]),
    cloud=[(252, 226, 206), (220, 180, 186)],
    bank=(40, 30, 48), tree=(26, 20, 36), field=[(132, 92, 98), (86, 62, 80), (66, 48, 68)],
)

# cycle 18: the montane forest as the dark middle band, then two nearer foothills stepping LIGHTER and warmer
# toward the sunlit savanna (forest -> scrub -> plain), framed by the dark near bank
# ridge geometry: (crest y frac at centre, wave amp, phase, crown seed, tilt across the frame): a spur falling
# to the right, then a lower savanna foothill rising to the right, so the steps cross instead of stacking
RIDGE_GEO = [(0.712, 0.010, 0.6, 71, 0.02, (0.46, 0.86)), (0.786, 0.008, 2.4, 83, -0.03, (0.56, 0.14))]
DAY["mid"] = dict(forest=(58, 92, 82), ridges=[(84, 106, 78), (120, 116, 74)],
                  rims=[(80, 112, 98), (104, 124, 88), (146, 136, 86)], rim_th=0.008)
# night: the masses stay dark; only a moon-side (right) lit step under each crest, plus a moonlit plain
NIGHT["mid"] = dict(forest=(44, 46, 94), ridges=[(30, 31, 72), (22, 22, 54)],
                    rims=[(44, 46, 94), (60, 62, 120), (50, 52, 104)], rim_th=0.018, rim_from=0.2, rim_min=0.0)
# (forest rim = its own ink: a lit forest crest right under the belt's shaded body merged with the cloud)
NIGHT["field"] = [(56, 58, 106), (34, 36, 72), (20, 22, 50)]
DAY["lanes"] = NIGHT["lanes"] = DAWN["lanes"] = 0.35     # cycle 18: shadow lenses on the plain (mix toward field[1])
DAY["village"] = ((222, 210, 182), (150, 86, 62))
DAWN["village"] = ((206, 156, 146), (108, 62, 72))
DAWN["mid"] = dict(forest=(70, 60, 88), ridges=[(56, 46, 72), (42, 34, 58)],
                   rims=[(128, 92, 108), (108, 78, 96), (88, 64, 82)], rim_th=0.014, rim_side=1,
                   rim_from=0.2, rim_min=0.0)   # sun az 100: east = right


def acacia(dr, x, base, s, col):
    """Umbrella thorn: thin forked trunk and a flat, wide, layered crown."""
    th = s * 0.06
    top = base - s * 0.62
    dr.polygon([(x - th, base), (x + th, base), (x + th * 0.6, top), (x - th * 0.6, top)], fill=col)
    for dx in (-0.22, 0.26):
        dr.line([(x, base - s * 0.35), (x + dx * s, top - s * 0.02)], fill=col, width=max(1, int(th * 1.1)))
    w = s * 0.75
    dr.ellipse([x - w, top - s * 0.14, x + w, top + s * 0.06], fill=col)
    dr.ellipse([x - w * 0.7, top - s * 0.24, x + w * 0.6, top - s * 0.04], fill=col)


BELT = dict(gaps=((0.27, 0.02), (0.83, 0.015)), taper=0.05, wander=0.3, thin=0.75,
            seat=0.22,   # seat: share of the bank hidden by the nearer ridge (cycle 10-11: 0.5, only bright tops showed)
            # cycle 13 (auditor: "a row of white loaves sitting on the forest ridge"; ref-1): the belt lies on the
            # mountain's own flank at the forest's upper edge, in front of the slope, with the dark forest slope
            # showing BELOW it; no nearer ridge (feet False); a ragged underside; one long band with two breaks
            # (cycle 12: four gaps, thin 0.8, taper 0.04)
            alt=(2900.0, 3500.0), dist=22000.0, feet=False, rag=0.18, lift_cap=0.5, smooth=0.01, envelope=0.4, body=0.3)
FRAME = dict(fov=26.0, summit_x=0.52)    # cycle 13: the east shoulder descends inside the frame (was 22 / 0.60)


def _crowns(xs, W, H, seed, gap, amp):
    """Seeded crown tips along a crest: cosine bumps of uneven width/height, always overlapping (crisp edge)."""
    r = np.random.default_rng(seed)
    out = np.zeros_like(xs)
    x = -W * 0.01
    while x < W * 1.01:
        w = W * gap * r.uniform(0.6, 1.5)
        h = H * amp * r.uniform(0.35, 1.0)
        u = np.clip((xs - x) / w, -1, 1)
        out = np.maximum(out, np.where(np.abs(xs - x) < w, h * np.cos(u * math.pi / 2) ** 1.5, 0))
        x += w * r.uniform(0.7, 1.1)
    return out


def _smooth(a, k):
    k = max(3, int(k) | 1)
    ker = np.hanning(k + 2)[1:-1]
    ker /= ker.sum()
    return np.convolve(np.pad(a, k, mode="edge"), ker, mode="same")[k:-k]


def midground(img, mp, base, band):
    """Cycle 18 (goals: "the middle ground under the belt is a big flat pale-green slab"): the montane forest as a
    darker band with a crisp seeded crown edge just under the belt, then two nearer forested ridges in value steps
    down to the plain (ref-1, ref-6: dark forest belt on the lower flank, ridges falling to the farmland). Each
    mass can carry a lit step under its crest (`rims`), thicker on the light's side (`rim_side` +1 = right)."""
    W, H = img.size
    xs = np.arange(W, dtype=np.float64)
    arr = np.asarray(img).astype(np.float32)
    rows = np.arange(H, dtype=np.float64)[:, None]
    floor = np.full(W, H * 0.9)

    def cover(y0, y1):
        return np.clip(np.minimum(rows + 1, y1[None, :]) - np.maximum(rows, y0[None, :]), 0, 1)[..., None]

    def paint(y0, y1, col):
        nonlocal arr
        c = cover(y0, y1)
        arr = arr * (1 - c) + np.array(col, np.float32) * c

    side = mp.get("rim_side", 1)
    sx = (xs / W) if side > 0 else (1 - xs / W)
    crests = []
    # forest: upper edge follows the belt's underside (smoothed), a little below it, crowns on top
    f0 = _smooth(base, W * 0.06) + band * mp.get("forest_drop", 0.18)
    f0 = f0 - _crowns(xs, W, H, 61, 0.0045, 0.006)
    crests.append(f0)
    for i, (yf, amp, ph, seed, tilt, fall) in enumerate(mp.get("ridge_geo", RIDGE_GEO)):
        c = H * yf + H * tilt * (xs / W - 0.5) + H * amp * (np.sin(xs / W * 3.1 + ph)
                                                             + 0.45 * np.sin(xs / W * 8.3 + ph * 1.7))
        if fall:                                     # the spur ends: its crest dives below the plain
            a, b = fall
            t = np.clip((xs / W - a) / (b - a), 0, 1)
            c = c + H * 0.2 * t * t * (3 - 2 * t)
        crests.append(c - _crowns(xs, W, H, seed, 0.004 + 0.0015 * i, 0.005 + 0.002 * i))
    cols = [mp["forest"]] + list(mp["ridges"])
    rims = mp.get("rims")
    for i, (c, col) in enumerate(zip(crests, cols)):
        paint(c, floor, col)
        if rims:
            g = np.clip((sx - mp.get("rim_from", 0.0)) / (1 - mp.get("rim_from", 0.0)), 0, 1)
            th = H * mp.get("rim_th", 0.014) * (mp.get("rim_min", 0.25) + 0.9 * g ** 1.3) * (1.0 + 0.3 * i)
            # lit step under the crest: follows the crest's own crowns, lower edge a smooth slow line
            lo = _smooth(c, W * 0.02) + th
            paint(c, np.maximum(lo, c), rims[i])
    return Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")


def extras(style, cloud_seed=4):
    def f(img, sc, lab, ss):
        W, H = img.size
        dr = ImageDraw.Draw(img)
        # cloud belt at its real altitude (about 2,700-3,700 m) on the forest band, ~20 km out
        from geo import elevation_angle
        y_lo = sc.hy - float(elevation_angle(BELT["alt"][0], BELT["dist"], sc.h0)) * sc.ppy
        y_hi = sc.hy - float(elevation_angle(BELT["alt"][1], BELT["dist"], sc.h0)) * sc.ppy
        rng = np.random.default_rng(cloud_seed)
        band = y_lo - y_hi
        shade, light = style["cloud"][1], style["cloud"][0]
        # an IRREGULAR belt: clusters of puffs of very different sizes, gaps of open forest between them,
        # the belt's centre wandering up and down; each cluster is one flat-bottomed shaded mass with
        # lit tops (shaded underside first, lit tops offset upward), as in ref-1 / ref-6
        clusters = []
        x = -0.08 * W
        while x < W * 1.08:
            cw = W * rng.choice([rng.uniform(0.05, 0.09), rng.uniform(0.12, 0.22), rng.uniform(0.25, 0.34)],
                                p=None)
            yc = y_hi + band * (0.45 + 0.35 * math.sin(x / W * 4.3 + 0.7) + rng.uniform(-0.12, 0.12))
            clusters.append((x, x + cw, yc, band * rng.uniform(0.55, 1.15)))
            x += cw + W * rng.choice([0.0, 0.0, rng.uniform(0.03, 0.09)])
        if style.get("cloud_belt", True):
            # cycle 9 (blind reviews: "puff clouds in rows across slopes" lose): ONE continuous belt at the same
            # altitude: a smooth upper envelope of cosine lobes of very different widths, thinning to nothing in
            # two gaps, a gently wandering flat underside, a lit top band over a shaded body (no ellipses)
            xs = np.arange(W, dtype=np.float64)
            billow = style.get("cloud_billow", True)
            top = np.zeros(W)
            lobes = []
            if billow:
                # cycle 11 (lead: "bank tops are bright even scallops, reads as cut paper"): billows of very
                # different sizes with small lobes riding on their shoulders; each lobe lit only in a sun-side
                # crescent (its circle shifted down-right), lower lobes shaded and lower in contrast
                brng = np.random.default_rng(cloud_seed + 100)
                lx = -0.05 * W
                while lx < 1.05 * W:
                    lw = W * brng.choice([brng.uniform(0.010, 0.017), brng.uniform(0.022, 0.034),
                                          brng.uniform(0.042, 0.066)])
                    lift = band * brng.uniform(0.0, 0.3)
                    hf = brng.uniform(0.5, 0.85)
                    if BELT.get("lift_cap"):                 # cycle 13: no narrow lobe stands on a tall lift (spikes)
                        lift = min(lift, BELT["lift_cap"] * lw * hf)
                    lobes.append((lx, lw, lift, hf))
                    for _ in range(int(brng.integers(0, 3))):
                        sw = lw * brng.uniform(0.25, 0.5)
                        su = brng.uniform(-0.65, 0.65)
                        sl = lift + lw * hf * math.sqrt(1 - su * su) * brng.uniform(0.6, 0.85)
                        lobes.append((lx + su * lw, sw, sl, brng.uniform(0.6, 0.9)))
                    lx += lw * brng.uniform(0.55, 0.9)       # < lw: lobes always overlap (no vertical cuts)
                cap = band * 0.9
                top2 = np.zeros(W)                           # lit crescent's lower edge (shifted circles)
                top3 = np.zeros(W)                           # half-lit rim below it
                prom = np.zeros(W)
                for cx, lw, lift, hf in lobes:
                    r = lw * hf
                    q = np.clip(1 - ((xs - cx) / lw) ** 2, 0, 1)   # lift tapers too: no vertical step at the edge
                    t = np.where(np.abs(xs - cx) < lw, lift * q ** 0.35 + r * np.sqrt(q), 0)
                    win = t > top
                    prom = np.where(win, np.clip((lift + r) / cap, 0, 1), prom)
                    top = np.maximum(top, t)
                    for arr_s, dx, dy in ((top2, 0.22, 0.42), (top3, 0.3, 0.7)):
                        u2 = (xs - cx - dx * lw) / lw
                        q2 = np.clip(1 - u2 * u2, 0, 1)
                        t2 = np.where(np.abs(u2) < 1, lift * q2 ** 0.35 + r * np.sqrt(q2) - dy * r, 0)
                        np.maximum(arr_s, t2, out=arr_s)
                top = np.minimum(top, cap)
                if BELT.get("smooth"):                       # cycle 13: round the cusps where lobes meet (no spikes)
                    k = max(3, int(W * BELT["smooth"]) | 1)
                    ker = np.hanning(k + 2)[1:-1]
                    ker /= ker.sum()
                    top = np.convolve(np.pad(top, k, mode="edge"), ker, mode="same")[k:-k]
                    top2 = np.convolve(np.pad(top2, k, mode="edge"), ker, mode="same")[k:-k]
                    top3 = np.convolve(np.pad(top3, k, mode="edge"), ker, mode="same")[k:-k]
                if BELT.get("envelope"):                     # cycle 13: long slow swell (thin stretches, taller
                    e = BELT["envelope"]                     # heaps) so the lumps are not an even wave
                    env = 0.5 + 0.5 * (0.6 * np.sin(xs / W * 5.3 + 0.9) + 0.4 * np.sin(xs / W * 12.7 + 2.6))
                    f_ = (1 - e) + e * env
                    top, top2, top3 = top * f_, top2 * f_, top3 * f_
                top2 = np.minimum(np.maximum(top2, 0), top)
                top3 = np.minimum(np.maximum(top3, 0), top2)
            else:
                lx = -0.05 * W
                while lx < 1.05 * W:
                    lw = W * rng.choice([rng.uniform(0.012, 0.02), rng.uniform(0.02, 0.032), rng.uniform(0.035, 0.05)])
                    u = np.clip((xs - lx) / lw, -1, 1)
                    lift = band * rng.uniform(0.0, 0.25)
                    top = np.maximum(top, np.where(np.abs(xs - lx) < lw, lift + lw * 0.8 * np.sqrt(1 - u * u), 0))
                    lx += lw * rng.uniform(0.6, 0.95)
                top = np.minimum(top, band * 0.9)
            thick = np.ones(W)
            # cycle 12 (lead: "the banks still read a little as white strips along the plain"): more, uneven gaps
            # so the belt breaks into banks of different lengths, and the banks sit at different heights on the
            # slope (a long slow wander), thinner; BELT holds the values (cycle 11: 2 gaps, wander 0, thin 0.8)
            for gx, gw in BELT["gaps"]:                   # gaps of open forest, bank ends taper into them
                t = np.clip((np.abs(xs / W - gx) - gw) / BELT["taper"], 0, 1)
                thick *= t * t * (3 - 2 * t)
            base = y_hi + band * (0.95 + 0.12 * np.sin(xs / W * 3.1 + 0.4)) - band * 0.12 * (1 - thick)
            base = base - band * BELT["wander"] * (0.5 + 0.5 * np.sin(xs / W * 7.4 + 2.2))
            if BELT.get("rag"):
                # ragged underside: wisps hanging a little below the body and short scoops up into it
                rr = np.random.default_rng(cloud_seed + 7)
                rag = np.zeros(W)
                for _ in range(26):
                    c, w_, a = rr.uniform(0, W), W * rr.uniform(0.008, 0.035), band * BELT["rag"] * rr.uniform(0.0, 1.0)
                    rag += a * np.exp(-((xs - c) / w_) ** 2)
                base = base + rag * thick
            hgt = (band * BELT.get("body", 0.1) + top) * thick ** 0.6          # rounded tapering ends (no beaks, no loaf walls)
            if style.get("cloud_feet", True):
                hgt = hgt * BELT["thin"]                     # thinner belt (cycle 10: 0.8)
            ytop = base - hgt
            ylit = ytop + np.minimum(hgt * 0.55, band * 0.35)
            arr = np.asarray(img).astype(np.float32)
            rows = np.arange(H, dtype=np.float64)[:, None]

            def cover(y0, y1):                               # vertical anti-aliased coverage of [y0, y1)
                return np.clip(np.minimum(rows + 1, y1[None, :]) - np.maximum(rows, y0[None, :]), 0, 1)
            body = cover(ytop, base)[..., None]
            arr = arr * (1 - body) + np.array(shade, np.float32) * body
            if billow:
                s = hgt / np.maximum(band * BELT.get("body", 0.1) + top, 1e-6)
                sh = np.array(shade, np.float32)
                lc = sh[None, :] + (np.array(light, np.float32) - sh)[None, :] * (0.5 + 0.4 * prom)[:, None]
                mc = sh[None, :] + (lc - sh[None, :]) * 0.42
                mid = cover(ytop, ytop + (top - top3) * s)[..., None]
                arr = arr * (1 - mid) + mc[None, :, :] * mid
                lit = cover(ytop, ytop + (top - top2) * s)[..., None]
                arr = arr * (1 - lit) + lc[None, :, :] * lit
            else:
                lit = cover(ytop, ylit)[..., None]
                arr = arr * (1 - lit) + np.array(light, np.float32) * lit
            if style.get("cloud_feet", True) and BELT.get("feet", True):
                # cycle 10 (lead: "flat white loaves standing on the plain"): the belt sits IN the forest: a
                # nearer forested ridge (the far forest's colour, a step darker) hides the belt's lower half,
                # its crest wandering gently, so no flat underside stands on the land
                arr0 = np.asarray(img).astype(np.float32)
                yb = int(min(H - 1, np.median(base) + band * 0.35))
                ridge_col = np.median(arr0[yb:yb + max(2, int(band * 0.3))].reshape(-1, 3), axis=0) * 0.88
                crest = (base - hgt * BELT["seat"] + band * (0.08 * np.sin(xs / W * 9.0 + 1.3)
                                                         + 0.05 * np.sin(xs / W * 23.0 + 0.2)))
                ridge = cover(crest, np.full(W, H * 0.86))[..., None]
                arr = arr * (1 - ridge) + ridge_col[None, None, :] * ridge
            img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
            if style.get("mid"):
                img = midground(img, style["mid"], base, band)
            dr = ImageDraw.Draw(img)
            clusters = []
        for x0, x1, yc, hgt in clusters:
            n = max(2, int((x1 - x0) / (W * 0.035)))
            px = np.sort(rng.uniform(x0, x1, n))
            pw = [(x1 - x0) / n * rng.uniform(0.6, 1.5) for _ in range(n)]
            ph = [hgt * rng.uniform(0.45, 1.0) * (1.0 - 0.5 * abs((p - (x0 + x1) / 2) / max(1, x1 - x0)))
                  for p in px]
            base = yc + hgt * 0.35                       # flat-ish underside of the cluster
            dr.ellipse([x0, base - hgt * 0.42, x1, base + hgt * 0.1], fill=shade)
            for p, w, h in zip(px, pw, ph):
                dr.ellipse([p - w, base - h, p + w, base + hgt * 0.05], fill=shade)
            for p, w, h in zip(px, pw, ph):
                # lit tops: 2-3 rounder lobes of different sizes in the upper half (sun from above-left)
                for _ in range(int(rng.integers(2, 4))):
                    r = h * rng.uniform(0.28, 0.44)
                    cx = p + w * rng.uniform(-0.55, 0.35)
                    cy = base - h * rng.uniform(0.55, 0.7)
                    if cy + r > base - h * 0.18:
                        r = max(2.0, base - h * 0.18 - cy)
                    dr.ellipse([cx - r * 1.35, cy - r, cx + r * 1.35, cy + r], fill=light)
        # near ground in value steps: a sunlit farm/savanna band, a mid field band, then the dark bank
        if "field" in style:
            T.shore_bank(img, style["field"][0], 0.835, seed=31, tufts=False)
            if style.get("lanes"):
                # cycle 18 (goals: "the savanna plain is a flat ochre strip"): a few long thin lenses of a step
                # darker ochre lying flat on the plain (cloud shadows / bush lines, as on the Amboseli side)
                lc = tuple(int(a + (b - a) * style["lanes"]) for a, b in zip(style["field"][0], style["field"][1]))
                lr = np.random.default_rng(44)
                for cx, yc, ln in [(0.12, 0.851, 0.22), (0.47, 0.862, 0.3), (0.80, 0.848, 0.2), (0.62, 0.874, 0.16)]:
                    n = 48
                    u = np.linspace(-1, 1, n)
                    half = H * lr.uniform(0.0045, 0.0075) * np.cos(u * math.pi / 2) ** 0.8
                    xs_ = (cx + u * ln / 2) * W
                    yc_ = H * yc + H * 0.002 * np.sin(u * 3 + lr.uniform(0, 6))
                    pts = [(float(a), float(b - h * 0.6)) for a, b, h in zip(xs_, yc_, half)]
                    pts += [(float(a), float(b + h)) for a, b, h in zip(xs_[::-1], yc_[::-1], half[::-1])]
                    ImageDraw.Draw(img).polygon(pts, fill=lc)
            T.shore_bank(img, style["field"][1], 0.885, seed=17, tufts=False)
        if style.get("village"):
            # cycle 18: the night's village lights stand on the plain by day too: a few low lime-washed houses
            # with rust roofs at each light group, sized by their ground row like the acacias (tree ~7 m)
            wall, roof = style["village"]
            vr = np.random.default_rng(57)
            vd = ImageDraw.Draw(img)
            for fx, fy, n, rx in NIGHT["lights"]["groups"]:
                ppm = H * 0.40 * (fy - 0.815) / 7.0
                k = max(2, n // 2)
                hx = np.sort(fx * W + vr.uniform(-1, 1, k) * rx * 0.55 * W)
                # grown in: shade acacias of the row's own size behind and between the houses (field[2] ink)
                s_row = H * 0.40 * (fy - 0.815)
                x0, x1 = hx[0] - 0.6 * s_row, hx[-1] + 0.6 * s_row
                for cx in np.linspace(x0, x1, max(2, int((x1 - x0) / (1.1 * s_row)) + 1)):
                    acacia(vd, cx + vr.uniform(-0.15, 0.15) * s_row, fy * H - 0.4 * ppm,
                           s_row * vr.uniform(0.8, 1.05), style["field"][2])
                for j, x in enumerate(hx):
                    yb = fy * H + vr.uniform(-0.002, 0.002) * H
                    w_ = 5.0 * ppm * vr.uniform(0.8, 1.3) / 2
                    hw = 2.4 * ppm
                    hr = 1.1 * ppm
                    vd.rectangle([x - w_, yb - hw, x + w_, yb], fill=wall)
                    vd.polygon([(x - w_ * 1.12, yb - hw), (x - w_ * 0.55, yb - hw - hr), (x + w_ * 0.55, yb - hw - hr),
                                (x + w_ * 1.12, yb - hw)], fill=roof)
        T.shore_bank(img, style["bank"], 0.94, seed=12, tufts=False)
        rng = np.random.default_rng(21)
        for x, sz, yb in [(0.06, 0.16, 0.95), (0.15, 0.09, 0.945), (0.86, 0.2, 0.955), (0.95, 0.11, 0.95)]:
            acacia(dr, x * W, H * (yb + 0.004 * rng.random()), sz * H, style["tree"])
        # cycle 18 (goals: "a few acacia at one scale"): plain acacias sized by their ground row (one metre
        # scale: size grows linearly from the plain's far edge), instead of four unrelated sizes
        for x, yb in [(0.235, 0.858), (0.335, 0.893), (0.418, 0.884), (0.545, 0.869), (0.712, 0.897), (0.775, 0.874)]:
            col = style["field"][2] if "field" in style else style["tree"]
            acacia(dr, x * W, H * yb, H * 0.40 * (yb - 0.815), col)
        return img
    return f


# ---- evening cycle 1: the colours of the place + motifs. Amboseli side in the dry season: red-brown lava on
# Kibo, a deep green montane forest band, tawny-gold savanna; a Maasai boma (round mud huts inside a thorn ring),
# giraffes and elephants on the plain.
import motifs as M  # noqa: E402

DAY = dict(DAY,
           sky=[(252, 232, 192), (244, 230, 200), (220, 226, 214), (188, 214, 224), (156, 196, 224),
                (128, 176, 218), (104, 156, 208), (84, 136, 198)],
           haze=(176, 188, 196),
           pal=dict(DAY["pal"], rock=[(104, 72, 70), (150, 104, 88), (190, 146, 112)],
                    forest=[(26, 70, 48), (38, 92, 54), (62, 118, 62)],
                    grass=[(96, 122, 64), (134, 148, 76), (176, 170, 96)]),
           field=[(214, 172, 92), (160, 130, 66), (104, 94, 54)], bank=(56, 44, 30), tree=(40, 34, 26),
           village=((214, 168, 120), (120, 84, 56)),
           cult=dict(hut=(176, 120, 82), thatch=(120, 86, 56), door=(50, 34, 26), fence=(92, 74, 44),
                     giraffe=(212, 150, 70), spots=(132, 78, 40), ele=(112, 104, 102), ele_shade=(86, 80, 80)))
DAY["mid"] = dict(DAY["mid"], forest=(30, 84, 58), ridges=[(70, 112, 60), (150, 136, 74)],
                  rims=[(48, 104, 70), (96, 132, 70), (182, 160, 90)])
NIGHT = dict(NIGHT,
             pal=dict(NIGHT["pal"], rock=[(56, 34, 66), (82, 50, 90), (110, 72, 116)]),
             cult=dict(hut=(60, 46, 70), thatch=(38, 30, 54), door=(255, 196, 120), fence=(24, 22, 46),
                       giraffe=(66, 52, 84), spots=(40, 32, 60), ele=(44, 44, 76), ele_shade=(32, 32, 60)))
NIGHT["field"] = [(70, 62, 106), (44, 40, 78), (24, 22, 50)]
DAWN = dict(DAWN, field=[(176, 126, 94), (120, 88, 74), (84, 62, 60)],
            pal=dict(DAWN["pal"], forest=[(34, 50, 60), (46, 64, 66), (66, 80, 74)]),
            cult=dict(hut=(170, 110, 100), thatch=(110, 70, 76), door=(50, 30, 40), fence=(80, 56, 66),
                      giraffe=(190, 122, 92), spots=(110, 64, 62), ele=(96, 80, 98), ele_shade=(74, 60, 80)))

_base_extras = extras


def extras(style, cloud_seed=4):
    base = _base_extras(style, cloud_seed)

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        c = style["cult"]
        # elephants far out on the plain, giraffes nearer, the boma nearest (sizes by the plain's row rule)
        for x, fc in [(0.52, 1), (0.555, 1), (0.585, -1)]:
            M.elephant(img, x, 0.91, 0.034, c["ele"], c["ele_shade"], face=fc)
        M.giraffe(img, 0.75, 0.94, 0.13, c["giraffe"], c["spots"], face=-1)
        M.giraffe(img, 0.795, 0.935, 0.11, c["giraffe"], c["spots"], face=-1)
        M.thorn_fence(img, 0.27, 0.47, 0.948, 0.02, c["fence"], seed=3)
        for x, w in [(0.30, 0.045), (0.35, 0.05), (0.405, 0.046), (0.45, 0.04)]:
            M.round_hut(img, x, 0.944, w, c["hut"], c["thatch"], c["door"])
        M.thorn_fence(img, 0.26, 0.48, 0.958, 0.012, c["fence"], seed=5)
        return img
    return f


# ---- evening cycle 2 (lead fault: "the mid slope is a flat sage band and Kibo reads low and flat"): the moorland
# is printed in heath browns with less blue haze, the land between the forest and 3,700 m takes a darker olive-brown
# heath ink so heath and the pale alpine desert above it split along a true height line, and Kibo is drawn at 1.3x
# vertical exaggeration (was 1.1; stated, poster licence) so the summit dome has presence (variants in scratch ki2/).
EXAG = 1.3
DAY = dict(DAY, pal=dict(DAY["pal"], grass=[(112, 88, 62), (150, 118, 78), (188, 156, 100)]),
           haze=(196, 186, 170), haze_amt=[a * 0.7 for a in DAY["haze_amt"]], heath=((86, 82, 52), 0.45))
DAWN = dict(DAWN, heath=((70, 52, 58), 0.35))
_eve1_extras = extras


def extras(style, cloud_seed=4):
    base = _eve1_extras(style, cloud_seed)
    if "heath" not in style:
        return base
    col, amt = style["heath"]

    def f(img, sc, lab, ss):
        a = np.asarray(img).astype(np.float32)
        h = np.nan_to_num(sc.h, nan=-1)
        m = ((lab >= 1) & (lab < T.SKY0) & (lab != T.WATER_L) & ((lab - 1) // (3 * T.NH) == T.GRASS)
             & (h > 2600) & (h < 3700))
        a[m] = a[m] * (1 - amt) + np.array(col, np.float32) * amt
        return base(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB"), sc, lab, ss)
    return f


# ---- night 12-28 cycle 4 (style keeper): motion for the layered look / loop GIF without changing the still. The
# belt is painted straight into the image by the old extras, so it is marked by difference (tlib.motion.mark_diff:
# extras with and without the belt; back + layer == the still, byte-identical). hour=None keeps the old path.
_c3_extras = extras


def extras(style, cloud_seed=4, hour=None):
    full = _c3_extras(style, cloud_seed)
    if hour is None:
        return full
    nob = _c3_extras(dict(style, cloud_belt=False), cloud_seed)

    def f(img, sc, lab, ss):
        from tlib import motion
        a = full(img.copy(), sc, lab, ss)
        b = nob(img.copy(), sc, lab, ss)
        mo = motion.Motion("kilimanjaro", hour)
        return motion.mark_diff(mo, "cloud-belt", a, b, dict(kind="puff", period_s=7.2), depth="hero",
                                inks=style["cloud"])
    return f


def main():
    t0 = time.time()
    sc = T.Scene("kilimanjaro", fov=FRAME["fov"], exag=EXAG, summit_x=FRAME["summit_x"], summit_y=0.36, dmax_km=90,
                 d0=40.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/kilimanjaro-h12.00-app.png", extras(DAY, hour="h12.00"))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/kilimanjaro-h21.00-app.png", extras(NIGHT, hour="h21.00"))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.37
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/kilimanjaro.png", extras(DAWN))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
