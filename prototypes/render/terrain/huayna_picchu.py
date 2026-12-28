"""Huayna Picchu over Machu Picchu, from the Guardhouse terraces (Peru), as a terrain poster.

references/huayna-picchu/notes.md + _culture: the steep green sugarloaf horn with a pointed, slightly hooked
summit, a near-vertical grey granite east face, the small dark cone of Huchuy Picchu at its front-left foot; the
citadel's grey granite maze down the saddle with the bright green Main Plaza, terraces stepping down its sides;
roofless houses with steep gables and trapezoidal doors, a few re-thatched ichu roofs (the Guardhouse is the model);
llamas on the near terraces; cloud wisps in the Urubamba gorge; forested Vilcabamba ridges behind.

Built on the shared library (STYLE.md, tlib/) from _template.py. Scene-local code (library gaps, see
results-s4.json library_changes): `inca_house` (roofless granite house with gables / ichu-thatch hipped roof),
`terraces` (curved dry-stone terrace steps with kikuyu treads), `llama`.

Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \\
     --with scipy --with tifffile --with imagecodecs --with pyproj python huayna_picchu.py [app] [wall] [fast]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402,F401

PEAK = "huayna-picchu"
CULTURE = "andean"
SUN = "left"

# the data lifts the DEM (GLO-30 loses the horn) with a 120 m falloff, which makes a broad bell; the photos show a
# narrow horn, so this scene lifts with a tighter falloff (scene-local, the catalog is untouched)
T.PEAKS[PEAK] = dict(T.PEAKS[PEAK], lift_sigma=75.0)
FRAME = dict(fov=50.0, exag=0.9, summit_x=0.60, summit_y=0.2, dmax_km=5.5, d0=40.0)

LAND = dict(
    # cloud forest from the river (2,000 m) to the summit; bare granite only on the sheerest faces; mown kikuyu on
    # the terraces and plazas of the site (gentle slopes near the citadel)
    treeline=3000, forest_slope=66, grass_slope=14, grass_below=2520,
    snow=None,
    haze_km=[0.6, 2.0, 8.0], mode=9, min_area=900,
    forest_smooth=dict(k=0.02, thr=0.5),
    tone_smooth=dict(k=0.012, mats=[T.ROCK]),
    shade_clean=dict(area=0.004, elong=3.0, mats=[T.FOREST]),
)

MATS = dict(snow="snow", rock="rock_granite", forest="forest_tropical", grass="paddy")


def day_style(tod="noon"):
    return dict(
        # late-morning sun from the north-east (frame left-front): rakes the west ridge, the east wall in shade
        sun_az=60, sun_alt=58, tone_edges=[0.52, 0.83],
        sky_grad=[(232, 236, 226), (186, 212, 228), (120, 166, 212), (66, 112, 182)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(232, 236, 226)] * 8, haze=(168, 190, 206), haze_amt=[0.0, 0.12, 0.3, 0.46], snow_haze=0.2,
        pal=P.style_pal(tod, **MATS),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
        bank=P.RAMPS[tod]["forest_tropical"][0], tuft=P.RAMPS[tod]["paddy"][0], tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 20.0, 10.0), moon_xy=(0.86, 0.13)),
                  moon_light=False, tod="night")


# ---------------------------------------------------------------------------------------------------- scene inks
def inks(tod):
    """Scene ramps by name (dark, mid, light), hue-shifted; night moved toward the indigo house night."""
    if tod == "night":
        return dict(granite=[(40, 40, 82), (62, 62, 110), (96, 96, 146)], thatch=[(50, 42, 66), (72, 60, 80),
                    (100, 86, 100)], kikuyu=[(26, 34, 62), (34, 44, 74), (44, 56, 88)], wall_dark=(22, 22, 50),
                    llama=[(80, 80, 120), (120, 120, 160)], llama_dark=(40, 36, 60), opening=(16, 16, 36),
                    cloud=[(96, 98, 164), (134, 136, 200), (188, 190, 232)], bank=(12, 14, 34))
    return dict(granite=[(118, 116, 116), (158, 154, 148), (194, 190, 180)],
                thatch=[(150, 112, 62), (190, 150, 84), (222, 190, 120)],
                kikuyu=[(92, 132, 50), (120, 158, 60), (148, 178, 80)], wall_dark=(84, 80, 84),
                llama=[(232, 226, 212), (250, 246, 236)], llama_dark=(126, 88, 60), opening=(52, 46, 50),
                cloud=[(200, 210, 222), (232, 238, 242), (250, 250, 250)], bank=(30, 58, 36))


def _mix(a, b, t):
    return tuple(int(round(float(a[i]) * (1 - t) + float(b[i]) * t)) for i in range(3))


def repaint(img, sc, lab, ss, style):
    """Far ranges: forested ridges (the DEM's steep far slopes printed as grey rock blobs); the hero's granite
    face with broken ledges; the saddle's grass as curved terraces with dry-stone walls and the plaza lawn."""
    from scipy import ndimage as ndi
    from tlib import rock
    W, H = img.size
    tod = style.get("tod", "noon")
    ik = inks(tod)
    arr = np.asarray(img).copy()
    L = lab.astype(np.int32)
    terr = (L >= 1) & (L < T.WATER_L)
    li = L - 1
    mat = np.where(terr, li // (3 * T.NH), -1)
    tone = np.where(terr, (li // T.NH) % 3, 0)
    d = np.nan_to_num(sc.dist, nan=1e9)
    h = np.nan_to_num(sc.h, nan=0.0)
    hzi = np.clip(np.digitize(d, np.array(LAND["haze_km"]) * 1000.0), 0, T.NH - 1)
    ha = np.array(style["haze_amt"], np.float32)[hzi][..., None]
    hzc = np.array(style["haze"], np.float32)

    def ink(name, tv):
        p = np.array(style["pal"][name], np.float32)[np.clip(tv, 0, 2)]
        return np.clip(p * (1 - ha) + hzc * ha, 0, 255).astype(np.uint8)

    # far rock -> cloud forest, tone voted calm
    far_rock = terr & (mat == T.ROCK) & (d > 2200)
    kk = max(3, int(0.03 * W))
    votes = np.stack([ndi.uniform_filter(((tone == v) & far_rock).astype(np.float32), kk, mode="nearest")
                      for v in range(3)])
    ft = np.argmax(votes, axis=0)
    fi = ink("forest", ft)
    arr[far_rock] = fi[far_rock]
    # hero granite: broken ledges on the east wall
    hero_rock = terr & (mat == T.ROCK) & (d <= 2200) & ((d >= 900) | (h >= 2480))
    # c2: the DEM's granite blob is repainted as cloud forest here; the granite is drawn afterwards as straight-
    # edged slabs and cliff bands anchored on the summit pixel (granite_face), ref-1
    arr[hero_rock] = ink("forest", np.minimum(tone, 1))[hero_rock]
    # the saddle: terraces (contour treads 3 m high) and the plaza (flattest lawn), dry-stone walls at each step
    lowrow = (np.arange(H) > 0.655 * H)[:, None]
    up_g = terr & (mat == T.GRASS) & ((h >= 2480) | (d >= 900) | ~lowrow)   # grass on the horn -> cloud forest
    arr[up_g] = ink("forest", tone)[up_g]
    near = terr & ((mat == T.GRASS) | (mat == T.ROCK)) & (h < 2480) & (d < 900) & lowrow
    flat = near & (np.nan_to_num(sc.slope, nan=90) < 7)
    flat = ndi.binary_opening(flat, iterations=int(3 * ss))
    lb, nb = ndi.label(flat)
    plaza = np.zeros_like(flat)
    if nb:
        sz = ndi.sum(flat, lb, range(1, nb + 1))
        plaza = lb == (1 + int(np.argmax(sz)))
    terr_m = near & ~plaza
    # c2: broad stepped terraces: 5 m steps; each step edge = a lit granite riser band ~4 px (at 1x) below the
    # tread's lip and a dark seam under it; kikuyu treads, all crisp contour bands
    row = np.floor(h / 5.0).astype(np.int64)
    edge = np.zeros((H, W), bool)
    edge[1:] = row[1:] != row[:-1]
    rz = max(3, int(4 * ss))
    riser = ndi.binary_dilation(edge, structure=np.r_[np.zeros(rz, bool), np.ones(rz + 1, bool)][:, None])
    seam = ndi.binary_dilation(edge, structure=np.r_[np.zeros(rz + 2, bool), np.ones(rz + 3, bool)][:, None])
    seam &= ~riser
    kj = ik["kikuyu"]
    tread = np.where((tone < 1)[..., None], np.array(kj[0], np.uint8), np.array(kj[1], np.uint8))
    arr[terr_m] = tread[terr_m]
    arr[terr_m & riser] = np.array(ik["granite"][1] if tod != "night" else ik["granite"][1], np.uint8)
    arr[terr_m & seam] = np.array(ik["wall_dark"], np.uint8)
    arr[plaza] = np.array(kj[2], np.uint8)
    horn = terr & (d <= 2200) & (h >= 2400)
    if horn.any():
        arr = granite_face(arr, horn, style, tod)
    out = Image.fromarray(arr)
    sc.paint_base = np.asarray(out).copy()       # trail exporter: the repaint is land, not a motif
    return out, near, plaza


def granite_face(arr, horn, style, tod):
    """c2 (lead: 'grey blob with green slots, no hooked summit'): the horn's granite as sheer straight-edged slabs
    anchored on the summit pixel (ref-1: a lit west slab, a mid central slab, the shaded east wall falling to the
    right, a lower apron slab), crossed by vegetated ledges that slope down to the right, each ledge with a lit
    cliff-band rim under it; the hooked summit as a small forested beak leaning right. Clipped to the horn."""
    H, W = horn.shape
    rows = np.nonzero(horn.any(axis=1))[0]
    sy = int(rows[0])
    sx = float(np.nonzero(horn[sy])[0].mean())
    pal = style["pal"]
    rk, fo = pal["rock"], pal["forest"]

    def P(pts):
        return [(sx + a * W, sy + b * H) for a, b in pts]

    im = Image.new("RGB", (W, H))
    m = Image.new("L", (W, H), 0)
    dr, dm = ImageDraw.Draw(im), ImageDraw.Draw(m)
    slabs = [
        ([(-0.004, 0.04), (0.03, 0.06), (0.036, 0.25), (0.006, 0.31), (-0.03, 0.22)], rk[1]),
        ([(0.05, 0.08), (0.085, 0.14), (0.108, 0.36), (0.07, 0.40), (0.058, 0.26)], rk[0]),
        ([(0.11, 0.2), (0.145, 0.3), (0.2, 0.55), (0.16, 0.53), (0.126, 0.38)], rk[0]),
        ([(0.012, 0.36), (0.05, 0.44), (0.06, 0.5), (0.024, 0.49), (-0.012, 0.42)], rk[1]),
    ]
    for pts, c in slabs:
        dr.polygon(P(pts), fill=tuple(c))
        dm.polygon(P(pts), fill=255)
    # vegetated ledges: few, irregular, partial; thin crisp bands sloping down to the right, tapered; a lit rim
    for y0, th, x0, x1, sl in ((0.13, 0.012, -0.02, 0.1, 0.035), (0.21, 0.016, 0.0, 0.16, 0.06),
                               (0.33, 0.014, 0.04, 0.2, 0.07), (0.45, 0.012, -0.02, 0.08, 0.03)):
        rim = [(x0 + 0.01, y0 + 0.003), (x1, y0 + sl + 0.003), (x1, y0 + sl + 0.003 + 0.004),
               (x0 + 0.02, y0 + 0.003 + 0.003)]
        dr.polygon(P([(a, b + th) for a, b in rim]), fill=tuple(rk[2] if tod != "night" else rk[1]))
        led = [(x0, y0), (x1, y0 + sl - th * 0.3), (x1 - 0.01, y0 + sl + th), (x0 + 0.03, y0 + th)]
        dr.polygon(P(led), fill=tuple(fo[0]))
    # the gullies between slabs stay forest (the mask's gaps); the summit hook: a forested beak leaning right
    a = np.asarray(im)
    mm = (np.asarray(m) > 0) & horn
    arr[mm] = a[mm]
    hook = Image.new("L", (W, H), 0)
    hd = ImageDraw.Draw(hook)
    hp = P([(-0.016, 0.03), (-0.006, -0.008), (0.006, -0.02), (0.018, -0.016), (0.012, -0.004), (0.014, 0.03)])
    hd.polygon(hp, fill=255)
    hm = np.asarray(hook) > 0
    arr[hm] = np.array(fo[0], np.uint8)
    lit = Image.new("L", (W, H), 0)
    ImageDraw.Draw(lit).polygon(P([(-0.016, 0.03), (-0.006, -0.008), (0.006, -0.02), (0.0, 0.03)]), fill=255)
    arr[np.asarray(lit) > 0] = np.array(fo[1], np.uint8)
    return arr


def inca_house(dr, x, base, w, ik, rng, sun="left", thatch=False):
    """A roofless Inca house: the long granite front wall (lit, toward the sun) with the dark inside of the far
    wall showing over its top, and the shaded end wall as a steep gable (pentagon) at the far end; some
    re-thatched with a tall hipped ichu roof (deeper than the walls); a trapezoidal door."""
    g = ik["granite"]
    wh = w * 0.38
    rw = w * 0.3                       # end wall seen obliquely
    gh = w * 0.34
    if not thatch:
        # end wall gable (shade) first, then the far wall's inside, then the front wall
        dr.polygon([(x + w, base), (x + w, base - wh), (x + w + rw * 0.5, base - wh - gh - rw * 0.15),
                    (x + w + rw, base - wh - rw * 0.3), (x + w + rw, base - rw * 0.3)], fill=g[0])
        dr.polygon([(x + rw * 0.3, base - wh - rw * 0.3), (x + w + rw * 0.2, base - wh - rw * 0.3),
                    (x + w, base - wh), (x, base - wh)], fill=ik["wall_dark"])
        dr.rectangle([x, base - wh, x + w, base], fill=g[1])
        dr.rectangle([x, base - wh, x + w, base - wh + max(2, w * 0.04)], fill=g[2])
    else:
        th = ik["thatch"]
        dr.polygon([(x + w, base), (x + w, base - wh), (x + w + rw, base - wh - rw * 0.3), (x + w + rw, base - rw * 0.3)],
                   fill=g[0])
        dr.rectangle([x, base - wh, x + w, base], fill=g[1])
        rh = w * 0.62
        ey = base - wh + w * 0.04
        dr.polygon([(x - w * 0.06, ey), (x + w + rw + w * 0.04, ey - rw * 0.3), (x + w * 0.78, ey - rh),
                    (x + w * 0.3, ey - rh)], fill=th[1])
        dr.polygon([(x + w * 0.7, ey - rh), (x + w * 0.78, ey - rh), (x + w + rw + w * 0.04, ey - rw * 0.3),
                    (x + w * 0.92, ey)], fill=th[0])
    if w > 9:
        dw = w * 0.13
        dx = x + w * rng.uniform(0.25, 0.6)
        dr.polygon([(dx, base), (dx + dw, base), (dx + dw * 0.8, base - wh * 0.72), (dx + dw * 0.2, base - wh * 0.72)],
                   fill=ik["opening"])


def _old_inca_house(dr, x, base, w, ik, rng, sun="left", thatch=False):
    """A roofless Inca house: granite walls (lit face toward the sun, shade return), steep gable ends standing up
    at both ends, a trapezoidal door; some re-thatched with a tall hipped ichu roof (deeper than the walls)."""
    g = ik["granite"]
    wh = w * 0.42
    ret = w * 0.16 * (1 if sun == "left" else -1)
    dr.rectangle([x, base - wh, x + w, base], fill=g[1])
    dr.polygon([(x + w, base), (x + w, base - wh), (x + w + abs(ret), base - wh - abs(ret) * 0.5),
                (x + w + abs(ret), base - abs(ret) * 0.3)], fill=g[0])
    if thatch:
        th = ik["thatch"]
        rh = w * 0.7
        dr.polygon([(x - w * 0.08, base - wh + w * 0.05), (x + w + abs(ret) + w * 0.08, base - wh + w * 0.05),
                    (x + w * 0.72, base - wh - rh), (x + w * 0.28, base - wh - rh)], fill=th[1])
        dr.polygon([(x + w * 0.62, base - wh - rh), (x + w * 0.72, base - wh - rh),
                    (x + w + abs(ret) + w * 0.08, base - wh + w * 0.05), (x + w * 0.86, base - wh + w * 0.05)],
                   fill=th[0])
        dr.polygon([(x + w * 0.28, base - wh - rh), (x + w * 0.5, base - wh - rh),
                    (x + w * 0.2, base - wh + w * 0.05), (x - w * 0.08, base - wh + w * 0.05)], fill=th[2])
    else:
        # the inside of the far wall (shade) shows over the near wall's top: roofless
        dr.rectangle([x + w * 0.06, base - wh - w * 0.07, x + w * 0.94, base - wh], fill=ik["wall_dark"])
        gh = w * 0.42
        for gx in (x, x + w * 0.78):
            dr.polygon([(gx, base - wh), (gx + w * 0.22, base - wh), (gx + w * 0.11, base - wh - gh)], fill=g[2])
    if w > 9:
        dw = w * 0.16
        dx = x + w * rng.uniform(0.3, 0.6)
        dr.polygon([(dx, base), (dx + dw, base), (dx + dw * 0.82, base - wh * 0.7), (dx + dw * 0.18, base - wh * 0.7)],
                   fill=ik["opening"])


def llama(dr, x, base, h, ik, face=1):
    """A llama: woolly body, long upright neck, banana ears, thin legs (white with a brown saddle patch)."""
    c, cl = ik["llama"][0], ik["llama"][1]
    bw, bh = h * 0.62, h * 0.3
    by = base - h * 0.42
    lw = max(2, h * 0.06)
    for lx in (-0.25, -0.12, 0.18, 0.3):
        dr.rectangle([x + face * lx * bw - lw / 2, by, x + face * lx * bw + lw / 2, base], fill=c)
    dr.ellipse([x - bw / 2, by - bh / 2, x + bw / 2, by + bh / 2], fill=c)
    dr.ellipse([x - bw * 0.3, by - bh / 2, x + bw * 0.35, by + bh * 0.1], fill=cl)
    dr.ellipse([x - bw * 0.15, by - bh * 0.35, x + bw * 0.1, by + bh * 0.25], fill=ik["llama_dark"])
    nx = x + face * bw * 0.36
    dr.polygon([(nx - face * h * 0.06, by), (nx + face * h * 0.06, by), (nx + face * h * 0.08, base - h * 0.95),
                (nx - face * h * 0.04, base - h * 0.95)], fill=c)
    hx0, hx1 = sorted((nx - face * h * 0.08, nx + face * h * 0.2))
    dr.ellipse([hx0, base - h * 1.0, hx1, base - h * 0.88], fill=cl)
    for e in (0.0, 0.06):
        ex = nx + face * h * e
        dr.polygon([(ex - h * 0.015, base - h * 0.98), (ex + h * 0.015, base - h * 0.98), (ex, base - h * 1.1)], fill=c)


def guardhouse(dr, x, base, w, ik):
    """The Guardhouse (Casa del Guardian): granite walls, a tall steep hipped ichu roof deeper than the walls,
    with a shaggy eave."""
    g, th = ik["granite"], ik["thatch"]
    wh = w * 0.3
    dr.rectangle([x, base - wh, x + w, base], fill=g[1])
    dr.rectangle([x + w * 0.78, base - wh, x + w, base], fill=g[0])
    dw = w * 0.11
    dx = x + w * 0.3
    dr.polygon([(dx, base), (dx + dw, base), (dx + dw * 0.8, base - wh * 0.8), (dx + dw * 0.2, base - wh * 0.8)],
               fill=ik["opening"])
    rh = w * 0.55
    ey = base - wh + w * 0.04
    dr.polygon([(x - w * 0.07, ey), (x + w * 1.07, ey), (x + w * 0.8, ey - rh), (x + w * 0.2, ey - rh)], fill=th[1])
    dr.polygon([(x + w * 0.66, ey - rh), (x + w * 0.8, ey - rh), (x + w * 1.07, ey), (x + w * 0.86, ey)], fill=th[0])
    dr.polygon([(x + w * 0.2, ey - rh), (x + w * 0.4, ey - rh), (x + w * 0.1, ey), (x - w * 0.07, ey)], fill=th[2])
    # shaggy eave: a row of small straw points under the roof edge
    n = 18
    for k in range(n):
        a = x - w * 0.07 + k * w * 1.14 / n
        dr.polygon([(a, ey - 1), (a + w * 1.14 / n, ey - 1), (a + w * 0.57 / n, ey + w * 0.035)], fill=th[0])


def extras(style, mo):
    tod = style.get("tod", "noon")

    def f(img, sc, lab, ss):
        W, H = img.size
        ik = inks(tod)
        img, near, plaza = repaint(img, sc, lab, ss, style)
        dr = ImageDraw.Draw(img)
        # Huchuy (Una) Picchu: the small dark forested cone at the horn's front-left foot (refs 1, 2, 6); the
        # DEM smooths it into the saddle, so it is painted (lit side toward the sun, a few granite knuckles)
        pal = style["pal"]
        cx_, top_, base_, hw_ = 0.455 * W, 0.53 * H, 0.70 * H, 0.08 * W
        # c2 (lead: 'a plain dome'): a pointed, slightly lopsided cone (summit left of centre, steeper on the
        # sun side), the lit west flank split from the shaded east flank along a straight ridge, two granite
        # knuckle slabs on the shade side and a lit ledge
        apex = (cx_ - 0.15 * hw_, top_)
        us = np.linspace(-1, 1, 41)
        prof = []
        for u in us:
            t = (u + 1) / 2
            ax = apex[0]
            xx = cx_ + u * hw_
            k = abs(xx - ax) / (hw_ * (0.85 if xx < ax else 1.15))
            prof.append((xx, top_ + (base_ - top_) * min(1.0, k ** 1.75)))
        dr.polygon(prof + [(cx_ + hw_, base_ + 0.02 * H), (cx_ - hw_, base_ + 0.02 * H)], fill=pal["forest"][0])
        lit_side = [p for p in prof if p[0] <= apex[0]]
        dr.polygon(lit_side + [(apex[0] + 0.25 * hw_, base_), (cx_ - hw_, base_ + 0.02 * H)], fill=pal["forest"][1])
        # one long granite slab down the shade flank and a short one under the apex
        for kx, ky, kw, kl in ((0.22, 0.12, 0.1, 0.5), (0.05, 0.05, 0.07, 0.2)):
            gx, gy = apex[0] + kx * hw_, top_ + ky * (base_ - top_)
            dr.polygon([(gx, gy), (gx + kw * hw_, gy + 0.05 * (base_ - top_)),
                        (gx + (kw + kl * 0.35) * hw_, gy + kl * (base_ - top_)),
                        (gx + kl * 0.3 * hw_, gy + kl * 0.9 * (base_ - top_))], fill=pal["rock"][0])
        rng = np.random.default_rng(17)
        d = np.nan_to_num(sc.dist, nan=1e9)
        # (a) cloud wisps in the Urubamba gorge (left) and under the far ridges (right): moving -> own layer.
        # c1: tlib's belt drew flat loaves with a hairline foot at this size; thin lens wisps instead (scene-local)
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        cl = ik["cloud"]
        # c2 (lead: 'flat loaves'): long thin crisp strands: tapered lens polygons 0.2-0.34 W long and 0.5-1% H
        # thick, 2-3 per wisp offset along the gorge, the upper strand lit, the lower one in the cloud's shade
        for (cx, cy, cw, sd) in ((0.15, 0.635, 0.34, 3), (0.36, 0.595, 0.2, 4), (0.93, 0.47, 0.22, 5)):
            rw_ = np.random.default_rng(sd)
            for k, (dy, fl, th, col) in enumerate(((0.0, 1.0, 0.009, cl[1]), (-0.008, 0.7, 0.006, cl[2]),
                                                   (0.011, 0.55, 0.005, cl[0]))):
                ox = rw_.uniform(-0.05, 0.05) * cw
                L_ = cw * fl
                us = np.linspace(0, 1, 30)
                top = [((cx - L_ / 2 + ox + u * L_) * W, (cy + dy) * H - th * H * np.sin(np.pi * u) ** 0.7
                        - 0.004 * H * u) for u in us]
                bot = [((cx - L_ / 2 + ox + u * L_) * W, (cy + dy) * H + th * H * 0.35 * np.sin(np.pi * u) ** 0.7
                        - 0.004 * H * u) for u in us[::-1]]
                dl.polygon(top + bot, fill=col + (235,))
        img = mo.mark("gorge-wisps", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.04)), depth="hero")
        dr = ImageDraw.Draw(img)
        # (b) the citadel: houses on the saddle (one px/m scale from each house's distance, x1.5 poster licence)
        from scipy import ndimage as ndi
        pz = ndi.binary_dilation(plaza, iterations=max(2, int(0.012 * W)))
        ys, xs = np.nonzero(near & ~pz & (d > 220) & (d < 800))
        houses = []
        if len(ys):
            # c2 (lead: 'grid of identical boxes'): 5 clusters around the plaza (farthest-point seeds), houses
            # packed in staggered rows inside each cluster, open terraces between clusters
            ok = (xs > 0.44 * W) & (xs < 0.88 * W)
            ys, xs = ys[ok], xs[ok]
            # the Main Plaza: a broad level lawn at the citadel's middle (ref-1), a lit granite retaining wall
            # along its front edge; houses keep off it
            pcx, pcy = float(np.median(xs)), float(np.median(ys))
            pw, ph = 0.075 * W, 0.022 * H
            lawn = [(pcx - pw, pcy + ph * 0.2), (pcx - pw * 0.8, pcy - ph), (pcx + pw * 0.85, pcy - ph * 1.1),
                    (pcx + pw, pcy + ph * 0.1), (pcx + pw * 0.7, pcy + ph)]
            wall_ = [(pcx - pw, pcy + ph * 0.2), (pcx + pw * 0.7, pcy + ph), (pcx + pw * 0.7, pcy + ph * 1.7),
                     (pcx - pw, pcy + ph * 0.9)]
            dr.polygon(wall_, fill=ik["granite"][1])
            dr.polygon(lawn, fill=ik["kikuyu"][2])
            # c3 (lead: 'plaza a flat box'): the plaza steps down in three level lawns (ref-1: sunken middle
            # terrace), each with a lit granite riser on its front edge and a darker shade lawn band, plus the
            # lone huayruro tree; the outline wavers with the saddle
            for s, (fy, fx0, fx1) in enumerate(((-0.55, -0.72, 0.8), (0.0, -0.9, 0.9), (0.5, -0.85, 0.66))):
                yy = pcy + ph * fy
                xx0, xx1 = pcx + pw * fx0, pcx + pw * fx1
                dr.polygon([(xx0, yy), (xx1, yy - ph * 0.08), (xx1 - pw * 0.04, yy + ph * 0.22),
                            (xx0 + pw * 0.03, yy + ph * 0.3)], fill=ik["granite"][2] if tod != "night" else
                           ik["granite"][1])
                dr.polygon([(xx0 + pw * 0.03, yy + ph * 0.3), (xx1 - pw * 0.04, yy + ph * 0.22),
                            (xx1 - pw * 0.1, yy + ph * 0.42), (xx0 + pw * 0.08, yy + ph * 0.48)], fill=ik["kikuyu"][1])
            tx, ty = pcx + pw * 0.35, pcy - ph * 0.2
            dr.rectangle([tx - 1.5, ty - ph * 0.9, tx + 1.5, ty], fill=ik["granite"][0])
            dr.ellipse([tx - ph * 0.7, ty - ph * 1.6, tx + ph * 0.7, ty - ph * 0.6], fill=ik["kikuyu"][0])
            # the agricultural terraces stepping down the citadel's west flank (ref-1, left): broad treads with
            # lit granite risers, narrowing upward, each bowed with the slope; drawn top first
            kj = ik["kikuyu"]
            n_t = 7
            for i in range(n_t - 1, -1, -1):
                yb = 0.905 * H - i * 0.024 * H
                xl = 0.23 * W + i * 0.012 * W
                xr = 0.43 * W - i * 0.004 * W
                xs_ = np.linspace(xl, xr, 24)
                bow = [0.006 * H * np.sin(np.pi * (x - xl) / (xr - xl)) for x in xs_]
                top = [(x, yb - 0.024 * H + b) for x, b in zip(xs_, bow)]
                rtop = [(x, yb - 0.008 * H + b) for x, b in zip(xs_, bow)]
                bot = [(x, yb + b) for x, b in zip(xs_, bow)]
                dr.polygon(top + bot[::-1], fill=kj[1] if i % 2 else kj[2])
                dr.polygon(rtop + bot[::-1], fill=ik["granite"][1] if tod == "night" else ik["granite"][2])
                dr.polygon([(xr, yb - 0.024 * H), (xr + 0.006 * W, yb - 0.012 * H), (xr, yb)], fill=ik["granite"][0])
            keep = ~((np.abs(xs - pcx) < pw * 1.15) & (ys > pcy - ph * 1.3) & (ys < pcy + ph * 2.4))
            ys, xs = ys[keep], xs[keep]
            seeds = [(int(ys[len(ys) // 2]), int(xs[len(xs) // 2]))]
            for _ in range(4):
                dd = np.min([(ys - a) ** 2 + ((xs - b) * 0.5) ** 2 for a, b in seeds], axis=0)
                j = int(np.argmax(dd))
                seeds.append((int(ys[j]), int(xs[j])))
            rad = 0.06 * W
            near_seed = np.min([((ys - a) * 2.2) ** 2 + (xs - b) ** 2 for a, b in seeds], axis=0) < rad ** 2
            idx = np.nonzero(near_seed)[0]
            idx = rng.choice(idx, size=min(len(idx), 500), replace=False)
            for i in idx:
                y, x = int(ys[i]), int(xs[i])
                pxm = sc.ppx * 57.2958 / max(150.0, d[y, x]) * 1.15
                houses.append((y, x, 8.0 * pxm * rng.uniform(0.85, 1.2)))
        houses.sort()
        placed = []
        for y, x, w in houses:
            if len(placed) >= 34:
                break
            if any(abs(x - px_) < w * 1.0 and abs(y - py_) < w * 0.45 for py_, px_, _ in placed):
                continue
            placed.append((y, x, w))
        for y, x, w in sorted(placed):
            if rng.random() < 0.3:
                # c2: re-thatched houses from the kit's Inca preset (landed with the 05:00 style merge), in the
                # scene's granite/ichu inks; the roofless ruins stay scene-local (the kit has no roofless form)
                ki = dict(P.culture_inks("inca", tod), wall=list(ik["granite"]), roof=list(ik["thatch"]))
                kit.house(img, x, y, w * 1.1, "inca", ki, sun=SUN, night=(tod == "night"), lit=0.0, rng=rng,
                          flip=bool(rng.random() < 0.4))
                dr = ImageDraw.Draw(img)
            else:
                inca_house(dr, x - w / 2, y, w, ik, rng, SUN, thatch=False)
        # llamas grazing on the terraces (mid ground)
        tl = []
        if len(placed) > 4:
            for k in (1, 3):
                y, x, w = sorted(placed)[-k]
                tl.append((x + 1.6 * w, y + 0.2 * w, 0.9 * w))
        # (c) the near terraces' foot: a dark bank (calm foot) with the Guardhouse at the right edge and llamas
        img = T.shore_bank(img, ik["bank"], 0.94, seed=5, tufts=False)
        dr = ImageDraw.Draw(img)
        # c2 (lead: 'hut far too big'): the Guardhouse at the citadel's house scale (x1.6 for its nearer row)
        # c3 (lead: 'hut bottom right too big'): the Guardhouse at the nearest citadel house size, capped
        gw = min(0.045 * W, 1.05 * max([w for _, _, w in placed] or [0.03 * W]))
        guardhouse(dr, 0.9 * W, 0.945 * H, gw, ik)
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        for lx, ly, lh, fc in ((0.12, 0.93, 0.045, 1), (0.17, 0.925, 0.04, -1), (0.55, 0.935, 0.042, 1)):
            llama(dl, lx * W, ly * H, lh * H, ik, fc)
        for k, (x, y, h_) in enumerate(tl):
            llama(dl, x, y, h_, ik, 1 if k % 2 else -1)
        img = mo.mark("llamas", lay, img, dict(kind="sway", period_s=8, amplitude_px=2,
                                               note="grazing llamas: heads dip and rise"), depth="foreground")
        dr = ImageDraw.Draw(img)
        if tod != "night":
            lay = mo.layer(img)
            for bx, by, bs in ((0.80, 0.17, 9), (0.84, 0.145, 7)):     # condors over the gorge (in open sky)
                life.bird(lay, bx * W, by * H, bs * ss, (40, 40, 48))
            img = mo.mark("condors", lay, img, dict(kind="cross", period_s=30, path=[[0.7, 0.3], [1.05, 0.22]]),
                          depth="sky")
        else:
            lay = mo.layer(img)
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=3), depth="sky")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    if "fast" in which:
        out = os.environ.get("PROBE_OUT", T.OUT)
        sc.cast(1280, 820)
        for hour, st in (("noon", DAY), ("night", NIGHT)):
            T.render(sc, st, LAND, (1280, 820), 1, f"{out}/huayna-picchu-fast-{hour}.png",
                     extras(st, motion.Motion(PEAK, hour)))
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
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
