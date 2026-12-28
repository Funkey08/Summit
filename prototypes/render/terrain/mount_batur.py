"""Mount Batur (Bali) from Trunyan across Lake Batur, on the tlib library (STYLE.md), built from _template.py.

references/mount-batur/notes.md + ref-1..6, references/_culture/notes.md (Bali): a low, broad double-summit cone
inside the Batur caldera, olive-brown scoria above, green casuarina below, old black lava at the left foot; the
long level caldera wall on both sides (Penelokan / Kintamani on the left rim); green-turquoise Lake Batur with
karamba fish rafts and jukung outrigger canoes; Toya Bungkah / Songan as a low band of red-tile and tin roofs on
the far shore; Trunyan's dark volcanic-sand shore in front with a Bali Aga temple (grey paras wall, candi bentar
split gate, a 7-tier meru with black ijuk thatch, an orange-tiled bale), Balinese houses on tiers among coconut
palms, bananas and frangipani. The climb is a pre-dawn hike to sunrise: h06.00 is the scene's dawn (first light
on the cone, mirror-calm lake, headlamps on the upper trail); h21.00 the night (rim lights string, village
lights, streaks on the lake; no trekkers at 21:00).

Composition licences: relief x1.45 and the eye 30 m up the Trunyan slope (Abang's foot) so the lake reads as a
lake, not a strip (sc.data_h0 keeps the data eye for trail_export).

Motion (tlib.motion): lake shimmer, glints (day/dawn), jukung canoes cross, a canoe bob, vent steam smoke on the
summit, village smoke, egrets cross (day), headlamps blink (dawn), window/rim-light streaks shimmer (night).

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python mount_batur.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from geo import elevation_angle, inverse  # noqa: E402
from tlib import forests, grain, life, motion, night, palettes as P, sky, water  # noqa: E402,F401

PEAK = "mount-batur"
SUN = "right"                  # September noon at 8 S: the sun high in the north, right of the WNW view
EYE_LIFT = 45.0
FRAME = dict(fov=36.0, exag=1.2, summit_x=0.60, summit_y=0.27, dmax_km=40, d0=60.0)

LAND = dict(
    treeline=1450, forest_slope=42, grass_slope=6, grass_below=1150,
    snow=dict(line=99999, amp=0, wavelength_m=1000, slope_lo=30, slope_max=52, slope_m_per_deg=24,
              sun_az=0, aspect_m=0, seed=11),
    haze_km=[3.0, 7.0, 14.0], lake_tol=1.5, lake_max_m=9000, mode=9, min_area=900,
    forest_smooth=dict(k=0.03, thr=0.5),
    tone_smooth=dict(k=0.08, mats=[T.FOREST, T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.006, lit_area=0.003),
    refl_k=0.45,
)
LAND_DAWN = dict(LAND, refl_k=0.9)          # mirror-calm only at dawn (notes)
LAND_NIGHT = dict(LAND, flat_tone={T.FOREST: 1, T.ROCK: 1, T.GRASS: 1})
# casuarina/pine below the treeline, olive-brown ash and scoria above (moor x volcanic), vegetable fields on flats
MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_pine", grass="paddy")


def cone_pal(tod):
    pal = P.style_pal(tod, **MATS)
    pal["rock"] = [P.mix(a, b, 0.5) for a, b in zip(P.RAMPS[tod]["moor"], P.RAMPS[tod]["rock_volcanic"])]
    # onion/chilli fields on the lava flats: a muted olive green, not paddy lime
    pal["grass"] = [P.mix(a, b, 0.45) for a, b in zip(P.RAMPS[tod]["paddy"], P.RAMPS[tod]["moor"])]
    return pal


def day_style(tod="noon"):
    return dict(
        sun_az=20, sun_alt=48, tone_edges=[0.55, 0.84],
        sky_grad=[(232, 234, 220), (182, 212, 230), (116, 166, 216), (70, 124, 200)], sky_stops=[0, 0.14, 0.5, 1],
        sky=[(232, 234, 220)] * 8, haze=(168, 194, 206), haze_amt=[0.0, 0.18, 0.34, 0.5], snow_haze=0.2,
        pal=cone_pal(tod),
        water=(58, 150, 150), water_mix=0.62, water_dark=0.95, ripple=(206, 236, 226), ripple_every=1e9,
        tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=70, moon=(0.0, 20.0, 10.0), moon_xy=(0.86, 0.13)),
                  moon_light=False, tod="night")
# dawn: the sun just up behind the viewer (az 88, behind right): rose first light on the cone, violet west sky
DAWN = dict(day_style("dawn"), sun_az=80, sun_alt=5, tone_edges=[0.35, 0.7],
            sky_grad=[(246, 206, 186), (226, 186, 196), (160, 150, 198), (92, 100, 168)], sky_stops=[0, 0.16, 0.5, 1],
            sky=[(246, 206, 186)] * 8, haze=(214, 178, 196), haze_amt=[0.03, 0.24, 0.4, 0.52],
            water=(150, 136, 184), water_mix=0.45, water_dark=0.95)
DAWN["pal"] = dict(DAWN["pal"], grass=[P.mix(c, (150, 120, 156), 0.4) for c in DAWN["pal"]["grass"]])

# Balinese building inks (noon; dawn/night derived): walls, roofs, stone
BALI = dict(
    plaster=[(178, 160, 140), (226, 212, 188), (244, 236, 218)],
    brick=[(132, 60, 44), (172, 84, 56), (204, 116, 80)],
    tile=[(120, 50, 38), (168, 74, 50), (200, 104, 68)],
    tin=[(110, 120, 128), (150, 160, 166), (190, 196, 198)],
    ijuk=[(26, 24, 26), (44, 40, 40), (70, 62, 58)],
    paras=[(84, 86, 86), (118, 118, 112), (150, 148, 138)],
    wood=[(70, 44, 32), (100, 64, 44), (128, 88, 60)],
    gold=(212, 170, 70), opening=(40, 30, 30),
)


def inks_for(tod):
    if tod == "noon":
        return BALI
    tint, t = ((40, 40, 92), 0.62) if tod == "night" else ((120, 90, 140), 0.28)
    out = {}
    for k, v in BALI.items():
        out[k] = [P.mix(c, tint, t) for c in v] if isinstance(v, list) else P.mix(v, tint, t)
    return out


def to_px(sc, az, d, h):
    x = sc.W / 2 + ((az - sc.az_c + 180) % 360 - 180) * sc.ppx
    y = sc.hy - float(elevation_angle(h, d, sc.h0)) * sc.ppy
    return x, y


def geo_px(sc, lat, lon):
    az, d = inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    h = float(sc.D(np.array([lat]), np.array([lon]))[0])
    return to_px(sc, float(az), float(d), h)


# ---- Balinese buildings in planes (lit face toward the sun, shade face away; dark eave band; grounded) ----
def bali_house(dr, x, base, w, ink, sun, nt, lit, rng, s, roof="tile", wall="plaster"):
    """One-storey Balinese house: low walls, a hip roof (two planes + dark eave band) that overhangs."""
    wl, wm, wh = ink[wall]
    rd, rm, rl = ink[roof]
    wh_ = w * 0.42
    eave = w * 0.10
    L = sun == "left"
    face = w * 0.62
    # walls: lit face (front) + shade side
    if L:
        dr.rectangle([x, base - wh_, x + face, base], fill=wh)
        dr.rectangle([x + face, base - wh_, x + w, base], fill=wl)
    else:
        dr.rectangle([x, base - wh_, x + w - face, base], fill=wl)
        dr.rectangle([x + w - face, base - wh_, x + w, base], fill=wh)
    # hip roof: front plane + side plane, ridge short
    top = base - wh_ - w * 0.40
    y0 = base - wh_
    rx0, rx1 = x - eave, x + w + eave
    ridge0, ridge1 = x + w * 0.30, x + w * 0.70
    dr.polygon([(rx0, y0), (rx1, y0), (ridge1, top), (ridge0, top)], fill=rm)
    if L:
        dr.polygon([(ridge1, top), (rx1, y0), (rx1 - w * 0.22, y0)], fill=rd)
    else:
        dr.polygon([(ridge0, top), (rx0, y0), (rx0 + w * 0.22, y0)], fill=rd)
    dr.rectangle([rx0, y0, rx1, y0 + max(2 * s, w * 0.05)], fill=rd)       # eave band
    rects = []
    if w >= 9 * s:                                                        # openings only at the grain
        dx = x + (w * 0.12 if not L else w * 0.1)
        dw = max(2 * s, w * 0.14)
        for k in range(2):
            wx = dx + k * w * 0.26 + (0 if L else w - face)
            r = (wx, base - wh_ * 0.75, wx + dw, base - wh_ * 0.25)
            if nt and rng.random() < lit:
                dr.rectangle(r, fill=night.WINDOW)
                rects.append(r)
            else:
                dr.rectangle(r, fill=ink["opening"])
    dr.rectangle([x - eave * 0.5, base, x + w + eave * 0.5, base + max(2 * s, w * 0.05)], fill=ink["paras"][0])
    return rects


def meru(dr, x, base, w, tiers, ink, sun, s):
    """A meru: brick plinth, a slim wooden body, `tiers` black ijuk thatch roofs shrinking upward, a finial."""
    bd, bm, bl = ink["brick"]
    td, tm, tl = ink["ijuk"]
    L = sun == "left"
    ph = w * 0.55
    dr.rectangle([x, base - ph, x + w, base], fill=bm)
    dr.rectangle([x + (w * 0.65 if L else 0), base - ph, x + (w if L else w * 0.35), base], fill=bd)
    dr.rectangle([x - w * 0.05, base - ph - 2 * s, x + w * 1.05, base - ph], fill=bl)
    y = base - ph
    body = w * 0.36
    cx = x + w / 2
    dr.rectangle([cx - body / 2, y - w * 0.28, cx + body / 2, y], fill=ink["wood"][0])
    y -= w * 0.28
    for k in range(tiers):
        rw = w * (1.25 - 0.12 * k)
        rh = w * 0.16
        dr.polygon([(cx - rw / 2, y), (cx + rw / 2, y), (cx + rw * 0.32, y - rh), (cx - rw * 0.32, y - rh)], fill=tm)
        if L:
            dr.polygon([(cx + rw * 0.05, y - rh), (cx + rw * 0.32, y - rh), (cx + rw / 2, y), (cx + rw * 0.12, y)],
                       fill=td)
        else:
            dr.polygon([(cx - rw * 0.05, y - rh), (cx - rw * 0.32, y - rh), (cx - rw / 2, y), (cx - rw * 0.12, y)],
                       fill=td)
        y -= rh
        if k < tiers - 1:                                        # the short post between two roofs
            dr.rectangle([cx - body * 0.3, y - w * 0.06, cx + body * 0.3, y], fill=ink["wood"][0])
            y -= w * 0.06
    dr.rectangle([cx - 1.5 * s, y - w * 0.22, cx + 1.5 * s, y], fill=ink["gold"])


def candi_bentar(dr, x, base, w, h, ink, sun, s):
    """Split gate: two mirrored stepped stone towers, their inner faces cut sheer, a gap between them."""
    pd, pm, pl = ink["paras"]
    bd, bm, bl = ink["brick"]
    half = w * 0.38
    gap = w - 2 * half
    for side in (0, 1):
        x0 = x if side == 0 else x + half + gap
        inner = x0 + half if side == 0 else x0
        outer = x0 if side == 0 else x0 + half
        steps = 5
        for k in range(steps):
            y1 = base - h * k / steps
            y0 = base - h * (k + 1) / steps
            inset = half * 0.14 * k
            a = min(outer + (inset if side == 0 else -inset), inner)
            b = max(outer + (inset if side == 0 else -inset), inner)
            col = bm
            dr.rectangle([a, y0, b, y1], fill=col)
            dr.rectangle([a - (2 * s if side == 0 else 0), y0, b + (0 if side == 0 else 2 * s), y0 + 3 * s],
                         fill=pl)                                   # paras cornice on each step
            # shade on the side away from the sun
            lit_left = sun == "left"
            sh_w = (b - a) * 0.3
            if lit_left:
                dr.rectangle([b - sh_w, y0 + 3 * s, b, y1], fill=bd)
            else:
                dr.rectangle([a, y0 + 3 * s, a + sh_w, y1], fill=bd)
        dr.rectangle([inner - 2 * s if side == 0 else inner, base - h * 1.08, inner + (0 if side == 0 else 2 * s),
                      base - h], fill=pl)


def bale(dr, x, base, w, ink, sun, s):
    """Open pavilion: four posts on a plinth, a steep orange-tile hip roof."""
    rd, rm, rl = ink["tile"]
    dr.rectangle([x, base - w * 0.12, x + w, base], fill=ink["paras"][1])
    for f in (0.08, 0.36, 0.64, 0.9):
        dr.rectangle([x + w * f - s, base - w * 0.42, x + w * f + s, base - w * 0.12], fill=ink["wood"][0])
    y0 = base - w * 0.42
    dr.polygon([(x - w * 0.12, y0), (x + w * 1.12, y0), (x + w * 0.7, y0 - w * 0.4), (x + w * 0.3, y0 - w * 0.4)],
               fill=rl if sun == "left" else rm)
    dr.polygon([(x + w * 0.5, y0 - w * 0.4), (x + w * 0.7, y0 - w * 0.4), (x + w * 1.12, y0), (x + w * 0.62, y0)],
               fill=rd)


def banana(dr, x, base, h, ramp, sun, s, rng):
    d, m, l = ramp
    dr.rectangle([x - 1.5 * s, base - h * 0.55, x + 1.5 * s, base], fill=d)
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.55 + rng.uniform(-0.1, 0.1)
        ln = h * rng.uniform(0.45, 0.6)
        ex, ey = x + math.cos(a) * ln, base - h * 0.55 + math.sin(a) * ln * 0.8
        dr.polygon([(x, base - h * 0.55), (ex, ey), (ex + 3 * s * (1 if k >= 2 else -1), ey + 4 * s)],
                   fill=l if (k >= 2) == (sun == "right") else m)


def frangipani(dr, x, base, h, ramp, sun, s, rng, flower=(246, 238, 214)):
    d, m, l = ramp
    dr.rectangle([x - 1.5 * s, base - h * 0.5, x + 1.5 * s, base], fill=(96, 80, 70))
    for k in range(4):
        cx = x + (k - 1.5) * h * 0.22
        cy = base - h * (0.62 + 0.12 * (k % 2))
        r = h * 0.2
        dr.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=m if k < 2 else l)
        dr.rectangle([cx - 1.5 * s, cy - r * 0.6, cx + 1.5 * s, cy - r * 0.6 + 3 * s], fill=flower)


def coconut(dr, x, base, h, ramp, sun, s, rng, trunk=(118, 96, 72)):
    """Coconut palm: a leaning, slightly curved trunk and 8 drooping fronds (lit toward the sun), a nut cluster."""
    d, m, l = ramp
    lean = rng.uniform(-0.12, 0.12) * h
    pts = [(x + lean * (t ** 1.6), base - h * t) for t in np.linspace(0, 1, 10)]
    for (a, b), (c, e) in zip(pts[:-1], pts[1:]):
        dr.line([(a, b), (c, e)], fill=trunk, width=int(max(3 * s, h * 0.035)))
    cx, cy = pts[-1]
    L = sun == "left"
    for k in range(8):
        ang = -math.pi + k * math.pi / 7 + rng.uniform(-0.12, 0.12)
        ln = h * rng.uniform(0.28, 0.36)
        col = l if ((math.cos(ang) < 0) == L) else (m if k % 2 else d)
        p0 = (cx, cy)
        p1 = (cx + math.cos(ang) * ln * 0.55, cy + math.sin(ang) * ln * 0.35 - h * 0.04)
        p2 = (cx + math.cos(ang) * ln, cy + h * 0.10 + abs(math.cos(ang)) * h * 0.05)
        wdt = h * 0.045
        dr.polygon([p0, (p1[0], p1[1] - wdt), p2, (p1[0], p1[1] + wdt * 0.4)], fill=col)
    dr.ellipse([cx - h * 0.03, cy - h * 0.005, cx + h * 0.03, cy + h * 0.04], fill=(96, 84, 40))


def jukung(ld, x, yw, L, nt, s, sail=False):
    """Balinese outrigger canoe: slim hull with upturned ends, two curved booms, a float on each side."""
    hull = (236, 236, 228, 255) if not nt else (70, 70, 110, 255)
    stripe = (40, 90, 170, 255) if not nt else (30, 40, 80, 255)
    dark = (40, 36, 40, 255) if not nt else (14, 14, 30, 255)
    h = L * 0.09
    ld.polygon([(x - L * 0.05, yw - h * 1.8), (x + L * 0.12, yw - h * 0.4), (x + L * 0.88, yw - h * 0.4),
                (x + L * 1.05, yw - h * 1.8), (x + L * 0.85, yw), (x + L * 0.15, yw)], fill=hull)
    ld.rectangle([x + L * 0.14, yw - h * 0.5, x + L * 0.86, yw - h * 0.2], fill=stripe)
    for f in (0.3, 0.7):
        ld.line([(x + L * f, yw - h * 0.5), (x + L * f + L * 0.04, yw - h * 1.6)], fill=dark, width=int(2 * s))
    ld.rectangle([x + L * 0.1, yw - h * 1.9, x + L * 0.9, yw - h * 1.6], fill=dark)       # far float (seen above)
    ld.rectangle([x, yw + h * 0.1, x + L, yw + h * 0.1 + 2 * s], fill=(30, 50, 56, 140))   # shadow row
    # fisherman
    px = x + L * 0.55
    ld.rectangle([px - 2 * s, yw - h * 0.4 - L * 0.12, px + 2 * s, yw - h * 0.4], fill=dark)
    ld.polygon([(px - 5 * s, yw - h * 0.4 - L * 0.12), (px + 5 * s, yw - h * 0.4 - L * 0.12),
                (px, yw - h * 0.4 - L * 0.17)], fill=(196, 170, 110, 255) if not nt else (60, 56, 80, 255))


def karamba(dr, x, yw, w, ink, s, nt):
    """Fish-farm raft: a bamboo frame on the water and a small hut."""
    bam = (176, 150, 96) if not nt else (52, 50, 80)
    dr.rectangle([x, yw - 2 * s, x + w, yw], fill=bam)
    hx = x + w * 0.6
    hw = max(5 * s, w * 0.22)
    dr.rectangle([hx, yw - hw * 0.7, hx + hw, yw - 2 * s], fill=ink["wood"][1])
    dr.polygon([(hx - hw * 0.2, yw - hw * 0.7), (hx + hw * 1.2, yw - hw * 0.7), (hx + hw * 0.5, yw - hw * 1.2)],
               fill=ink["tin"][1])


def ragged_treeline(img, sc, lab, s, tl=1450.0, seed=9):
    """The DEM treeline is a level contour across the cone; break it into casuarina tongues reaching up the
    gullies and ash tongues reaching down (per column: fill with the ink just below / above the edge)."""
    a = np.asarray(img).copy()
    H, W = lab.shape
    h = np.nan_to_num(sc.h, nan=-1)
    land = (lab < T.SKY0) & (lab != T.WATER_L)
    below = land & (h < tl)
    above = land & (h >= tl)
    edge = above[:-1] & below[1:]                      # rock pixel directly above a forest pixel
    rng = np.random.default_rng(seed)
    xs = np.arange(W)
    ph = rng.uniform(0, 6.28, 4)
    o = (5.0 * np.sin(xs / W * 37 + ph[0]) + 4.0 * np.sin(xs / W * 83 + ph[1]) +
         9.0 * np.maximum(0, np.sin(xs / W * 23 + ph[2])) ** 3 - 3.0 * np.maximum(0, np.sin(xs / W * 51 + ph[3])) ** 4)
    o = o * s
    for x in range(W):
        ys = np.nonzero(edge[:, x])[0]
        if not len(ys):
            continue
        y = int(ys[0])
        k = int(round(o[x]))
        if k > 0:                                      # forest tongue up
            src = a[min(H - 1, y + int(4 * s)), x]
            y0 = max(0, y - k)
            m = above[y0:y + 1, x]
            a[y0:y + 1, x][m] = src
        elif k < 0 and above[max(0, y - int(4 * s)), x]:   # ash tongue down (only below real rock)
            src = a[max(0, y - int(4 * s)), x]
            y1 = min(H, y + 1 - k)
            m = below[y + 1:y1, x]
            a[y + 1:y1, x][m] = src
    from PIL import Image
    return Image.fromarray(a)


def forest_gullies(img, sc, lab, s, sxy, tod, seed=21):
    """Break the cone's broad forest plane into stands: uneven radial lava/scrub gullies fanning down from the
    summit (tapered, wobbling, each its own length; sun-side half lighter) and darker stand patches from a smooth
    2-D noise (no 1-D stripes)."""
    a = np.asarray(img).astype(np.float32).copy()
    H, W = lab.shape
    h = np.nan_to_num(sc.h, nan=-1)
    dd = np.nan_to_num(sc.dist, nan=1e9)
    land = (lab < T.SKY0) & (lab != T.WATER_L)
    fz = land & (h < 1440) & (h > 1020) & (dd > 2500) & (dd < 9000)
    if not fz.any():
        return img
    ys, xs = np.nonzero(fz)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx, sy = sxy
    rng = np.random.default_rng(seed)
    dy = np.maximum(1.0, Y - sy)
    gul = np.zeros(Y.shape, np.int8)
    # uneven fan of gullies (screen slope dx/dy), wide and narrow, different reach
    for slope, w0, reach in ((-1.05, 5, 0.55), (-0.62, 4, 0.7), (-0.3, 6, 0.45), (0.18, 4, 0.62),
                             (0.5, 6, 0.4), (0.92, 4, 0.58)):
        ph = rng.uniform(0, 6.3)
        cx = sx + slope * dy + 9 * s * np.sin(dy / (37 * s) + ph) + 4 * s * np.sin(dy / (13 * s) + 2 * ph)
        span = (y1 - sy) * reach
        q = np.clip((Y - (sy + 0.0)) / max(1.0, span), 0, 1)
        w = w0 * s * (0.5 + 1.2 * q) * (1 - np.clip((q - 0.8) / 0.2, 0, 1))    # widen, then taper off at its end
        off = X - cx
        inside = (np.abs(off) < w) & (q < 1)
        gul[inside & (off >= 0)] = 1      # sun-side (right) half lit
        gul[inside & (off < 0)] = 2
    # darker stands: smooth 2-D value noise
    gy, gx = np.mgrid[0:(y1 - y0) // int(24 * s) + 3, 0:(x1 - x0) // int(24 * s) + 3]
    g = rng.random(gy.shape).astype(np.float32)
    from scipy.ndimage import zoom
    n = zoom(g, (24 * s, 24 * s), order=3)[: y1 - y0, : x1 - x0]
    sub = a[y0:y1, x0:x1]
    m = fz[y0:y1, x0:x1]
    nt = tod == "night"
    k_dark = 0.9 if nt else 0.8
    dark = m & (n > 0.62) & (gul == 0) & False      # camouflage blobs at app size: off (gullies alone)
    sub[dark] = sub[dark] * k_dark
    lit_ink = np.array((52, 54, 72) if nt else ((150, 132, 96) if tod != "dawn" else (176, 128, 104)), np.float32)
    sh_ink = np.array((36, 38, 58) if nt else ((112, 102, 78) if tod != "dawn" else (124, 92, 86)), np.float32)
    sub[m & (gul == 1)] = sub[m & (gul == 1)] * 0.35 + lit_ink * 0.65
    sub[m & (gul == 2)] = sub[m & (gul == 2)] * 0.35 + sh_ink * 0.65
    a[y0:y1, x0:x1] = sub
    from PIL import Image
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"
    dawn = tod == "dawn"
    rmp = P.RAMPS[tod]
    ink = inks_for(tod)

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        img = ragged_treeline(img, sc, lab, s)
        img = forest_gullies(img, sc, lab, s, to_px(sc, sc.az_s, sc.d_s, sc.summit_h), tod)
        rng = np.random.default_rng(7)
        # casuarina stands on the cone's lower flanks: groups of slender crowns along two contours (middle band)
        if True:
            hh_ = np.nan_to_num(sc.h, nan=-1)
            dd_ = np.nan_to_num(sc.dist, nan=1e9)
            landm = (lab < T.SKY0) & (lab != T.WATER_L)
            drs = ImageDraw.Draw(img)
            cr = P.RAMPS[tod]["forest_pine"] if not nt else [(12, 16, 40), (16, 20, 46), (22, 26, 54)]
            for k, cont in enumerate((1180.0, 1320.0, 1250.0)):
                ok = landm & (np.abs(hh_ - cont) < 4) & (dd_ > 3000) & (dd_ < 8000)
                ys_, xs_ = np.nonzero(ok)
                if not len(xs_):
                    continue
                order = np.argsort(xs_)
                xs_, ys_ = xs_[order], ys_[order]
                x = xs_[0] + rng.uniform(0, 120) * s
                while x < xs_[-1]:
                    n = int(rng.integers(10, 19))
                    for i in range(n):
                        j = np.searchsorted(xs_, x)
                        if j >= len(xs_):
                            break
                        mid = 1 - abs(i - (n - 1) / 2) / (n / 2)
                        th = (10 + 8 * mid) * rng.uniform(0.85, 1.15) * s * (1 - 0.15 * k)
                        forests.tree(drs, xs_[j], ys_[j] + 2 * s, th, "cypress", cr, sun=SUN, rng=rng, s=s)
                        x += th * 0.28
                    x += rng.uniform(140, 320) * s
        dr = ImageDraw.Draw(img)
        wat = lab == T.WATER_L
        has = wat.any(axis=0)
        top_w = np.full(W, H, float)
        top_w[has] = np.argmax(wat, axis=0)[has]
        far_shore = float(np.median(top_w[has])) if has.any() else H * 0.7
        d = np.nan_to_num(sc.dist, nan=1e9)
        lit_rects = []
        lights = []
        # --- (a) far shore: Toya Bungkah / Songan as a low band of red-tile and tin roofs among trees ------
        tree_r = rmp["forest_tropical"]
        for x in np.arange(int(0.30 * W), int(0.95 * W), int(6 * s)):
            y = top_w[x]
            if y >= H or y < far_shore - 40 * s:
                continue
            if rng.random() < 0.55:
                hw = rng.uniform(5, 7) * s
                roof = ink["tile"] if rng.random() < 0.6 else ink["tin"]
                dr.rectangle([x, y - hw * 0.45, x + hw, y], fill=ink["plaster"][1])
                dr.polygon([(x - s, y - hw * 0.45), (x + hw + s, y - hw * 0.45), (x + hw * 0.7, y - hw * 0.85),
                            (x + hw * 0.3, y - hw * 0.85)], fill=roof[1])
                if nt and rng.random() < 0.7:
                    dr.rectangle([x + hw * 0.3, y - hw * 0.35, x + hw * 0.3 + 2 * s, y - hw * 0.1], fill=night.WINDOW)
                    lights.append((x + hw * 0.4, y))
            elif rng.random() < 0.5:
                r = rng.uniform(3, 5) * s
                dr.ellipse([x - r, y - 2 * r, x + r, y], fill=tree_r[0])
        # --- (b) night: lights of Penelokan/Kintamani strung along the left caldera rim -------------------
        if nt:
            land = lab < T.SKY0
            sk = np.where(land.any(axis=0), np.argmax(land, axis=0), H)
            for x in range(int(0.02 * W), int(0.40 * W), int(5 * s)):
                y = sk[x]
                if y < H and d[min(H - 1, y + int(3 * s)), x] > 7000 and rng.random() < 0.6:
                    yy = y + rng.uniform(2, 6) * s
                    dr.rectangle([x - 1.2 * s, yy - 1.2 * s, x + 1.2 * s, yy + 1.2 * s], fill=night.WINDOW)
        # --- (c) lake life: karamba rafts (still) and jukung canoes (cross) --------------------------------
        bot = H * 0.84
        for (fx, fy, fw) in ((0.18, 0.18, 22), (0.24, 0.20, 18), (0.30, 0.17, 20), (0.78, 0.22, 20), (0.84, 0.25, 24)):
            yw = far_shore + (bot - far_shore) * fy
            karamba(dr, fx * W, yw, fw * s, ink, s, nt)
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        y1 = far_shore + (bot - far_shore) * 0.45
        jukung(ld, 0.40 * W, y1, 46 * s, nt, s)
        img = mo.mark("jukung-1", lay, img, dict(kind="cross", period_s=70, path=[[0.40, y1 / H], [0.62, y1 / H]]),
                      depth="water")
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        y2 = far_shore + (bot - far_shore) * 0.72
        jukung(ld, 0.66 * W, y2, 64 * s, nt, s)
        img = mo.mark("jukung-2", lay, img, dict(kind="bob", period_s=4, path=[[0.66, y2 / H], [0.66, y2 / H + 0.003]]),
                      depth="water")
        # --- (d) water: broken waterline, glints / streaks, shimmer lanes ----------------------------------
        lay = mo.layer(img)
        wr = rmp["water_lake"]
        water.waterline(lay, wat, wr[2], wr[0], seed=3, calm=0.5)
        ld = ImageDraw.Draw(lay)
        chop = tuple(int(c) for c in P.mix(wr[2], (255, 255, 255), 0.2)) + (230,)
        rch = np.random.default_rng(21)
        for lane in range(5):
            yy = 2 * int((far_shore + (bot - far_shore) * (lane + 0.6) / 5.5) / 2)
            for _ in range(int((4 if dawn else 7) + lane * 2)):
                xx = 2 * int(rch.uniform(0, W) / 2)
                ln = 2 * int(W * rch.uniform(0.01, 0.03) * (0.6 + lane * 0.15) / 2)
                if wat[min(H - 1, yy), min(W - 1, xx)]:
                    ld.rectangle([xx, yy, xx + ln - 1, yy + 2 * s - 1], fill=chop)
        img = mo.mark("lake-shimmer", lay, img, dict(kind="shimmer", period_s=3), depth="water")
        if not nt:
            lay = mo.layer(img)
            water.glints(lay, wat, 0.70 * W, (252, 250, 236) if not dawn else (255, 226, 200), n=18, spread=0.08,
                         seed=5, depth=(0.25, 1.0))
            img = mo.mark("glints", lay, img, dict(kind="glint", period_s=2), depth="water")
        dr = ImageDraw.Draw(img)
        # --- (e) vent steam on the summit crater (smoke) -----------------------------------------------------
        sx, sy = to_px(sc, sc.az_s, sc.d_s, sc.summit_h)
        lay = mo.layer(img)
        steam = (244, 244, 240) if tod == "noon" else ((250, 222, 214) if dawn else (120, 120, 170))
        life.smoke(lay, sx - 18 * s, sy + 6 * s, 46 * s, steam, seed=4)
        img = mo.mark("vent-steam", lay, img, dict(kind="smoke", period_s=8), depth="hero")
        dr = ImageDraw.Draw(img)
        # --- (f) dawn: headlamps of the sunrise trekkers on the upper trail (Sunrise Point -> summit) ---------
        if dawn:
            places = T.PEAKS[PEAK].get("places", {})
            a = places.get("sunrise", (-8.24072, 115.37967))
            pts = []
            for t in np.linspace(0.0, 1.0, 9):
                la = a[0] + (sc.cfg["lat"] - a[0]) * t
                lo = a[1] + (sc.cfg["lon"] - a[1]) * t
                x, y = geo_px(sc, la, lo)
                pts.append((x + rng.uniform(-2, 2) * s, y + 2 * s))
            lay = mo.layer(img)
            night.headlamps(lay, pts, colour=(255, 240, 200))
            img = mo.mark("headlamps", lay, img, dict(kind="blink", period_s=1.5), depth="hero")
            dr = ImageDraw.Draw(img)
        # --- (g) Trunyan's shore: dark volcanic sand bank, temple compound, houses on tiers, palms ----------
        ground = lambda x: H * 0.905 - 0.010 * H * math.sin(x / W * 5.0 + 0.6) - (H * 0.03 * max(0.0, (x / W - 0.62) / 0.38))  # noqa: E731,E501
        bank = rmp["moor"][0] if not nt else (16, 16, 36)
        sand = P.mix(rmp["rock_volcanic"][0], (20, 20, 24), 0.3) if not nt else (12, 12, 30)
        xs = np.arange(0, W + 4, 4)
        poly = [(float(x), ground(x)) for x in xs] + [(W, H), (0, H)]
        dr.polygon(poly, fill=sand)
        # a lit strip of sand at the waterline
        wl_col = rmp["rock_volcanic"][1] if not nt else (24, 24, 50)
        dr.polygon([(float(x), ground(x)) for x in xs] + [(float(x), ground(x) + 3 * s) for x in xs[::-1]], fill=wl_col)
        # trees behind the tiers: one dark stand of the slope's trees (Abang's foot), clamped near the bank
        fr = rmp["forest_tropical"]
        for x in np.arange(0.5 * W, W, 9 * s):
            h_ = rng.uniform(26, 40) * s
            forests.tree(dr, x, ground(x) - 16 * s, h_, "broadleaf", fr if not nt else [(14, 16, 40)] * 3, sun=SUN,
                         rng=rng, s=s)
        # temple compound (left of centre): grey paras wall, candi bentar, 7-tier meru, an orange bale
        tx0, tx1 = 0.10 * W, 0.40 * W
        # Trunyan's shore terrace behind the compound: a low vegetated bank so nothing stands on the water
        bk = fr[0] if not nt else (14, 16, 38)
        bpts = [(float(x), ground(x) - (30 + 8 * math.sin(x / W * 19)) * s) for x in np.arange(0, 0.56 * W, 4)]
        bpts += [(0.60 * W, ground(0.60 * W)), (0.0, ground(0.0))]
        dr.polygon(bpts, fill=bk)
        for x in np.arange(tx0 + 30 * s, tx1, 26 * s):                         # frangipani + trees behind the wall
            frangipani(dr, x, ground(x) - 8 * s, rng.uniform(22, 30) * s, fr if not nt else [(18, 20, 44)] * 3, SUN, s,
                       rng, flower=(246, 238, 214) if not nt else (90, 88, 130))
        meru(dr, 0.25 * W, ground(0.27 * W) - 10 * s, 42 * s, 7, ink, SUN, s)
        meru(dr, 0.34 * W, ground(0.35 * W) - 10 * s, 24 * s, 3, ink, SUN, s)
        bale(dr, 0.135 * W, ground(0.15 * W) - 8 * s, 46 * s, ink, SUN, s)
        # the wall
        wd, wm, wlit = ink["paras"]
        dr.polygon([(tx0, ground(tx0) - 16 * s), (tx1, ground(tx1) - 16 * s), (tx1, ground(tx1)), (tx0, ground(tx0))],
                   fill=wm)
        dr.polygon([(tx0, ground(tx0) - 19 * s), (tx1, ground(tx1) - 19 * s), (tx1, ground(tx1) - 16 * s),
                    (tx0, ground(tx0) - 16 * s)], fill=wlit)
        gx = 0.205 * W
        candi_bentar(dr, gx, ground(gx) + 1 * s, 66 * s, 74 * s, ink, SUN, s)
        # houses on two tiers to the right, among palms and bananas (lanes first, trees behind, houses)
        lane = rmp["lane"][0] if not nt else (24, 24, 48)
        dr.polygon([(0.52 * W, ground(0.52 * W) - 2 * s), (0.98 * W, ground(0.98 * W) - 26 * s),
                    (0.98 * W, ground(0.98 * W) - 23 * s), (0.52 * W, ground(0.52 * W))], fill=lane)
        houses = []
        for tier, (y_off, hw) in enumerate(((26, 34), (8, 40))):
            x = 0.53 * W + tier * 10 * s
            while x < 0.97 * W:
                w = hw * s * rng.uniform(0.85, 1.1)
                if rng.random() < 0.8:
                    houses.append((x, ground(x + w / 2) - y_off * s - tier * 0, w, tier))
                x += w + rng.uniform(8, 22) * s
        for (x, b, w, tier) in sorted(houses, key=lambda t: t[1]):
            if tier == 0:
                banana(dr, x - 4 * s, b - 4 * s, 26 * s, fr if not nt else [(16, 18, 42)] * 3, SUN, s, rng)
            lit_rects += bali_house(dr, x, b, w, ink, SUN, nt, 0.7, rng, s,
                                    roof="tile" if rng.random() < 0.7 else "tin",
                                    wall="plaster" if rng.random() < 0.6 else "brick")
        # coconut palms: tall at the right edge (near, cropped by the frame) and a few among the houses
        palm_r = fr if not nt else [(12, 14, 36), (16, 18, 42), (22, 24, 50)]
        for (fx, hh) in ((0.47, 120), (0.63, 160), (0.76, 140), (0.91, 210), (0.05, 150)):
            coconut(dr, fx * W, ground(fx * W) + 2 * s, hh * s, palm_r, SUN, s, rng,
                    trunk=(118, 96, 72) if tod == "noon" else ((110, 84, 82) if dawn else (20, 20, 44)))
        # offerings: women carrying offerings on their heads along the lane, a man at the jetty
        coats = [(214, 174, 60), (230, 230, 224), (180, 60, 60), (230, 230, 224)]
        for i, fx in enumerate((0.43, 0.45, 0.56, 0.24)):
            c = coats[i] if not nt else (24, 24, 46)
            yb = ground(fx * W) + 1 * s
            life.person(img, fx * W, yb, 13 * s, c, legs=(150, 40, 40) if not nt else (18, 18, 36))
            if i < 2 and not nt:
                dr.rectangle([fx * W - 4 * s, yb - 15.5 * s, fx * W + 4 * s, yb - 13 * s], fill=(230, 190, 70))
                dr.rectangle([fx * W - 2 * s, yb - 17.5 * s, fx * W + 2 * s, yb - 15.5 * s], fill=(220, 70, 60))
        # a jukung pulled up on the sand
        bl = mo.layer(img)
        jukung(ImageDraw.Draw(bl), 0.48 * W, ground(0.48 * W) + 4 * s, 52 * s, nt, s)
        img.paste(bl, (0, 0), bl)
        dr = ImageDraw.Draw(img)
        # --- (h) smoke from the village hearths ---------------------------------------------------------------
        if houses and not nt:
            lay = mo.layer(img)
            for (x, b, w, tier) in houses[1:4:2]:
                life.smoke(lay, x + w * 0.5, b - w * 0.8, 30 * s, (236, 236, 232), seed=int(x) % 97)
            img = mo.mark("village-smoke", lay, img, dict(kind="smoke", period_s=7), depth="foreground")
        # --- (i) night: glows, streaks on the lake under far-shore lights ------------------------------------
        if nt:
            lay = mo.layer(img)
            water.streaks(lay, wat, lights[::3], night.WINDOW, length=0.35)
            img = mo.mark("shore-light-streaks", lay, img, dict(kind="shimmer", period_s=4), depth="water")
        # --- (j) egrets / swifts over the lake (day, dawn), out of the title box --------------------------
        if not nt:
            lay = mo.layer(img)
            for (bx, by, sp) in ((0.76, 0.16, 0.018), (0.81, 0.2, 0.014), (0.72, 0.22, 0.012)):
                life.bird(lay, bx * W, by * H, sp * W, (60, 56, 60, 255) if tod == "noon" else (90, 70, 100, 255))
            img = mo.mark("birds", lay, img, dict(kind="cross", period_s=30, path=[[0.72, 0.16], [0.95, 0.22]]),
                          depth="sky")
        return img
    return f


def scene():
    T.PEAKS[PEAK]["eye_lift"] = EYE_LIFT
    sc = T.Scene(PEAK, **FRAME)
    sc.data_h0 = sc.h0 - EYE_LIFT                     # trail_export: the data route was cast from the data eye
    return sc


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY, LAND), ("h21.00", NIGHT, LAND_NIGHT), ("h06.00", DAWN, LAND_DAWN)]
    if "app" in which or "noon" in which:
        sc.cast(2560, 1640)
        for hour, st, land in (shots[:1] if "noon" in which else shots):
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, land, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:                                   # wallpaper: the dawn (sunrise is the point of this climb)
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND_DAWN, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png",
                 extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
