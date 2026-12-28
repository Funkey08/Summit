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
                kikuyu=[(104, 150, 52), (138, 178, 64), (172, 200, 92)], wall_dark=(84, 80, 84),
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
    # (c1: tlib ledges at period 16 read as scratches on this small face; the DEM tones carry the structure)
    # vegetated strips down the granite wall (ref-1: grey slabs between green fall-line strips), from a
    # vertically stretched smooth noise (cells ~2% W wide, ~9% H tall) so they run down the face, never stripes
    from scipy.ndimage import zoom as _zoom
    gr = np.random.default_rng(12).random((int(H / (0.16 * H)) + 3, int(W / (0.016 * W)) + 3))
    nz = _zoom(gr, (H / (gr.shape[0] - 2), W / (gr.shape[1] - 2)), order=3)[:H, :W]
    veg = hero_rock & (nz < 0.33)
    veg = ndi.binary_opening(veg, iterations=max(1, int(2 * ss)))
    fcol = np.array(style["pal"]["forest"][0], np.uint8)
    fcol1 = np.array(style["pal"]["forest"][1], np.uint8)
    arr[veg] = np.where((tone[veg] >= 2)[:, None], fcol1, fcol)
    # the lit grey run down the right edge reads as a pasted strip: one step down to the mid granite
    lit_r = hero_rock & (tone == 2) & ~veg
    arr[lit_r] = ink("rock", np.ones_like(tone))[lit_r]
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
    row = np.floor(h / 4.0).astype(np.int64)
    edge = np.zeros((H, W), bool)
    edge[1:] = row[1:] != row[:-1]
    edge = ndi.binary_dilation(edge, structure=np.ones((max(2, int(2.5 * ss)), 1), bool))
    kj = ik["kikuyu"]
    tread = np.where(((row % 2) == 0)[..., None], np.array(kj[1], np.uint8), np.array(kj[2], np.uint8))
    tread = np.where((tone < 1)[..., None], np.array(kj[0], np.uint8), tread)
    arr[terr_m] = tread[terr_m]
    wall = terr_m & edge
    arr[wall] = np.array(ik["granite"][1], np.uint8)
    arr[plaza] = np.array(kj[2], np.uint8)
    out = Image.fromarray(arr)
    sc.paint_base = np.asarray(out).copy()       # trail exporter: the repaint is land, not a motif
    return out, near, plaza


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
        cx_, top_, base_, hw_ = 0.455 * W, 0.535 * H, 0.70 * H, 0.08 * W
        us = np.linspace(-1, 1, 41)
        prof = [(cx_ + u * hw_, top_ + (base_ - top_) * (abs(u) ** 2.2)) for u in us]
        dr.polygon(prof + [(cx_ + hw_, base_ + 0.02 * H), (cx_ - hw_, base_ + 0.02 * H)], fill=pal["forest"][0])
        lit_side = [p for p, u in zip(prof, us) if u <= 0.1]
        dr.polygon(lit_side + [(cx_ - hw_ * 0.05, base_), (cx_ - hw_, base_ + 0.02 * H)], fill=pal["forest"][1])
        for kx, ky, kw in ():
            gx, gy = cx_ + kx * hw_, top_ + ky * (base_ - top_)
            dr.polygon([(gx - kw * W, gy + 0.03 * H), (gx, gy), (gx + kw * W * 0.7, gy + 0.03 * H)],
                       fill=pal["rock"][1])
        rng = np.random.default_rng(17)
        d = np.nan_to_num(sc.dist, nan=1e9)
        # (a) cloud wisps in the Urubamba gorge (left) and under the far ridges (right): moving -> own layer.
        # c1: tlib's belt drew flat loaves with a hairline foot at this size; thin lens wisps instead (scene-local)
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        cl = ik["cloud"]
        for (cx, cy, cw, chh, sd) in ((0.13, 0.64, 0.26, 0.022, 3), (0.30, 0.60, 0.12, 0.014, 4),
                                      (0.95, 0.47, 0.14, 0.014, 5)):
            rw_ = np.random.default_rng(sd)
            n = 9
            for k in range(n):
                u = k / (n - 1) - 0.5
                ex = (cx + u * cw) * W
                ew = cw * W * 0.16 * (1 - abs(u) * 0.9)
                eh = chh * H * (1 - abs(u) ** 1.5) * rw_.uniform(0.8, 1.2)
                dl.ellipse([ex - ew, cy * H - eh, ex + ew, cy * H + eh * 0.5], fill=cl[1] + (225,))
            for k in range(n - 2):
                u = (k + 1) / (n - 1) - 0.5
                ex = (cx + u * cw) * W - 0.01 * W
                ew = cw * W * 0.12 * (1 - abs(u))
                eh = chh * H * 0.6 * (1 - abs(u) ** 1.5)
                dl.ellipse([ex - ew, cy * H - eh * 1.3, ex + ew, cy * H - eh * 0.1], fill=cl[2] + (235,))
        img = mo.mark("gorge-wisps", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.04)), depth="hero")
        dr = ImageDraw.Draw(img)
        # (b) the citadel: houses on the saddle (one px/m scale from each house's distance, x1.5 poster licence)
        ys, xs = np.nonzero(near & ~plaza & (d > 220) & (d < 800))
        houses = []
        if len(ys):
            idx = rng.choice(len(ys), size=min(len(ys), 400), replace=False)
            for i in idx:
                y, x = int(ys[i]), int(xs[i])
                if not (0.25 * W < x < 0.9 * W):
                    continue
                pxm = sc.ppx * 57.2958 / max(150.0, d[y, x]) * 1.15
                houses.append((y, x, 8.0 * pxm))
        houses.sort()
        placed = []
        for y, x, w in houses:
            if len(placed) >= 38:
                break
            if any(abs(x - px_) < w * 1.05 and abs(y - py_) < w * 0.4 for py_, px_, _ in placed):
                continue
            placed.append((y, x, w))
        for y, x, w in sorted(placed):
            inca_house(dr, x - w / 2, y, w, ik, rng, SUN, thatch=rng.random() < 0.12)
        # (c) the near terraces' foot: a dark bank (calm foot) with the Guardhouse at the right edge and llamas
        img = T.shore_bank(img, ik["bank"], 0.94, seed=5, tufts=False)
        dr = ImageDraw.Draw(img)
        guardhouse(dr, 0.84 * W, 0.945 * H, 0.15 * W, ik)
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        for lx, ly, lh, fc in ((0.12, 0.93, 0.07, 1), (0.2, 0.915, 0.055, -1), (0.66, 0.935, 0.06, 1)):
            llama(dl, lx * W, ly * H, lh * H, ik, fc)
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
