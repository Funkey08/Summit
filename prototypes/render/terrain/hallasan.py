"""Hallasan (1,947 m) from the rim of Sangumburi crater, eastern Jeju, as a terrain screen print in place colour.

references/hallasan/notes.md + ref-1..6, references/_culture/notes.md (Jeju lines):
- a SHIELD, never a cone: an immense low dome with long, nearly level shoulders and a short flat-topped summit dome
  (Baengnokdam's rim); December: the upper dome above ~1,400 m white with dark forest streaks (ref-1, ref-5);
- broad faces, not radial gullies (pitfall: a shield shaded by radial fall lines reads as a cone): the light
  is box-voted over a wide window so each flank is one or two broad planes; framing enlarges the whole view by one
  factor (fov), never stretches y (exag 1.0, the data already exaggerates);
- oreum cinder cones dotting the mid-slope tableland come from the DEM itself (real, seated on their ground);
- the tableland: straw pastures inside black basalt walls (batdam), dark Japanese-cedar windbreak blocks,
  a tangerine orchard, one low ranch shed with a blue tin roof and the Korean flag (taegukgi), Jeju horses;
- near: the crater rim with silver grass (Miscanthus) plumes, a dol hareubang (the hero landmark of the place),
  Japanese black pines; crows over the rim.
Motion (STYLE sec. 10): cloud_belt (drift), crows (cross), silver_grass (sway), flag (flutter), ranch_lights
(twinkle, night).

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs
     --with pyproj python hallasan.py [app] [wall] [probe]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, grain, kit, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "hallasan"
CULTURE = "korean"
SUN = "left"                    # December noon sun in the south: the view looks WSW, so the left (south) flank is lit

# one enlargement factor in x and y (fov), exaggeration 1.0: the shield keeps its true low angle
FRAME = dict(fov=11.0, exag=1.0, summit_x=0.645, summit_y=0.30, dmax_km=40, d0=3.0)   # c3: hero forward

LAND = dict(
    treeline=2100, forest_slope=60,
    grass_slope=7, grass_below=620, grass_rock_below=650,  # steeper tableland bits are pasture too, not rock;                # the tableland's pastures (straw in December)
    snow=dict(line=1550, amp=60, wavelength_m=1400, slope_lo=30, slope_max=55, slope_m_per_deg=10,
              sun_az=200, aspect_m=60, seed=7),
    haze_km=[6.0, 14.0, 26.0], lake_tol=1.0, lake_max_m=10, mode=9, min_area=900,
    forest_smooth=dict(k=0.03, thr=0.5),
    # broad faces: vote the light over a wide window on every material (no radial gully fan)
    tone_smooth=dict(k=0.06, mats=[T.SNOW, T.FOREST, T.GRASS, T.ROCK]),
    shade_clean=dict(area=0.01, lit_area=0.004),
    flat_tone={T.GRASS: 1},                          # calm straw pastures: the batdam walls carry the structure
)

# named ramps, hue-shifted toward the photos by name
R = {tod: dict(P.RAMPS[tod]) for tod in ("noon", "dusk", "night")}
R["noon"]["pasture"] = P.ramp("#b8a06a", 3, step=0.09, hue=0.08)          # straw winter pasture
R["noon"]["basalt"] = P.ramp("#4a4448", 3, step=0.08, hue=0.06)           # black stone walls, hareubang
R["noon"]["tangerine"] = P.ramp("#e8902c", 3, step=0.10, hue=0.06)
R["noon"]["silvergrass"] = P.ramp("#d8cbb0", 3, step=0.09, hue=0.06)
R["dusk"]["pasture"] = P.ramp("#b48a6a", 3, step=0.09, hue=0.08)
R["dusk"]["basalt"] = P.ramp("#4a3c48", 3, step=0.08, hue=0.06)
R["dusk"]["tangerine"] = P.ramp("#e07a34", 3, step=0.10, hue=0.06)
R["dusk"]["silvergrass"] = P.ramp("#e0bca4", 3, step=0.09, hue=0.06)
R["night"]["pasture"] = P.RAMPS["night"]["meadow_dry"]
R["night"]["basalt"] = P.RAMPS["night"]["rock_volcanic"]
R["night"]["tangerine"] = P.RAMPS["night"]["forest_maple"]
R["night"]["silvergrass"] = P.RAMPS["night"]["lane"]


def day_style(tod="noon"):
    r = R[tod]
    return dict(
        sun_az=170 if tod == "noon" else 240, sun_alt=34 if tod == "noon" else 6, tone_edges=[0.5, 0.8],
        sky_grad=[(236, 234, 222), (190, 212, 228), (126, 170, 214), (78, 126, 196)], sky_stops=[0, 0.14, 0.45, 1],
        sky=[(236, 234, 222)] * 8, haze=(176, 194, 214), haze_amt=[0.0, 0.14, 0.24, 0.30], snow_haze=0.04,
        pal=dict(snow=r["snow"], rock=r["rock_volcanic"], forest=r["forest_broadleaf"] if tod != "night" else r["forest_broadleaf"],
                 grass=r["pasture"]),
        water=r["water_sea"][1], water_mix=0.6, water_dark=0.95, ripple=(230, 236, 240), tod=tod,
    )


DAY = day_style("noon")
# the upper forest is Korean fir: give the forest a cooler ramp than the broadleaf band (one ramp, named)
DAY["pal"]["forest"] = P.ramp("#4a6a48", 3, step=0.10, hue=0.10)
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=80, moon=(0.0, 20.0, 10.0), moon_xy=(0.84, 0.14)),
                  moon_light=False, tod="night")
DUSK = dict(day_style("dusk"),
            sky_grad=[(250, 210, 170), (238, 176, 170), (160, 150, 196), (84, 96, 168)], sky_stops=[0, 0.15, 0.5, 1],
            haze=(204, 170, 186))
DUSK["pal"]["forest"] = [(70, 70, 96), (96, 90, 112), (130, 116, 124)]


# ------------------------------------------------------------------ helpers
def _ground_top(lab):
    """Per-column first terrain row (the skyline)."""
    terr = (lab >= 1) & (lab < T.WATER_L)
    return np.where(terr.any(0), terr.argmax(0), lab.shape[0])


def _decode(lab):
    v = lab.astype(np.int32) - 1
    return (v // T.NH) // 3, (v // T.NH) % 3, v % T.NH


def stone_walls(img, sc, lab, tod, s):
    """Batdam: black basalt walls round the tableland's pastures, drawn as broken 2-px lines along perspective
    field rows (row spacing grows toward the viewer) and lane-space dividers u = (x - vx) / (y - vy)."""
    W, H = img.size
    mat, tone, hz = _decode(lab)
    terr = (lab >= 1) & (lab < T.WATER_L)
    d = np.nan_to_num(sc.dist, nan=1e12)
    past = terr & (mat == T.GRASS) & (d > 500) & (d < 9000)
    if not past.any():
        return img
    arr = np.asarray(img).copy()
    ink = np.array(R[tod]["basalt"][0])
    ys = np.nonzero(past.any(1))[0]
    y0, y1 = ys.min(), ys.max()
    rng = np.random.default_rng(5)
    walls = np.zeros((H, W), bool)
    # rows: spacing in px grows with depth below the plain's top (perspective)
    y = float(y0 + 4 * s)
    while y < y1:
        t = (y - y0) / max(1, y1 - y0)
        th = max(2, int(round((2.0 + 1.0 * t) * s)))
        yi = int(y)
        row = np.zeros(W, bool)
        x = 0.0
        while x < W:                                    # broken: walls with gates/gaps
            ln = rng.uniform(40, 160) * s * (0.6 + t)
            row[int(x):int(min(W, x + ln))] = True
            x += ln + rng.uniform(4, 18) * s
        wav = (3 * s * np.sin(np.arange(W) / (90 * s) + yi)).astype(int)
        if t > 0.2:
            for xx in np.nonzero(row)[0]:
                yy = yi + wav[xx]
                walls[max(0, yy):min(H, yy + th), xx] = True
        y += (12 + 44 * t * t) * s
    # dividers in lane space (converge toward a vanishing point above the plain)
    vx, vy = 0.55 * W, y0 - 120 * s
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx - vx) / np.clip(yy - vy, 1, None)
    for ub in np.sort(rng.uniform(-6, 6, 12)):
        seg = (np.abs(u - ub) * (yy - vy) < 1.6 * s * (1 + (yy - y0) / max(1, y1 - y0)))
        band = rng.uniform(0, 1)
        seg &= (yy > y0 + band * (y1 - y0) * 0.6) & (yy < y0 + (band * 0.6 + 0.18) * (y1 - y0))
        walls |= seg
    walls &= past
    arr[walls] = ink
    return Image.fromarray(arr)


def windbreaks(img, sc, lab, tod, s):
    """Rectangular Japanese-cedar windbreak blocks on the tableland (ref-4), each a stand of narrow cones."""
    W, H = img.size
    mat, tone, hz = _decode(lab)
    terr = (lab >= 1) & (lab < T.WATER_L)
    d = np.nan_to_num(sc.dist, nan=1e12)
    past = terr & (mat == T.GRASS) & (d > 1200) & (d < 7000)
    rng = np.random.default_rng(8)
    ramp = R[tod]["forest_cedar"]
    for xf in (0.08, 0.27, 0.44, 0.83, 0.95):
        x0 = int(xf * W)
        col = np.nonzero(past[:, min(W - 1, x0)])[0]
        if not len(col):
            continue
        yb = float(col[int(len(col) * rng.uniform(0.2, 0.5))])
        t = (yb - col.min()) / max(1, H - col.min())
        w = rng.uniform(50, 110) * s * (0.7 + t)
        th = (7 + 10 * t) * s
        forests.stand(img, x0, x0 + w, lambda x, yb=yb, th=th: yb - th, lambda x, yb=yb: yb, "cedar", ramp, sun=SUN,
                      tree_h=(7 + 10 * t), seed=int(xf * 100), clearings=0.05, gullies=0, density=1.0, rows=2)
    return img


def orchard(img, x0, x1, yb, tod, s):
    """A tangerine (gamgyul) orchard: rows of round dark-green trees dotted with orange fruit, inside a wall."""
    dr = ImageDraw.Draw(img)
    g = R[tod]["forest_broadleaf"]
    fr = R[tod]["tangerine"][2]
    rng = np.random.default_rng(11)
    for row in range(3):
        y = yb - row * 7 * s
        x = x0 + (row % 2) * 6 * s
        while x < x1:
            r = rng.uniform(4.5, 6) * s
            dr.ellipse([x - r, y - 2 * r, x + r, y], fill=g[0])
            dr.ellipse([x - r, y - 2 * r, x + r * 0.4, y - r * 0.6], fill=g[1])
            if tod != "night":
                for _ in range(2):
                    fx, fy = x + rng.uniform(-r * 0.6, r * 0.6), y - rng.uniform(0.5, 1.6) * r
                    dr.rectangle([fx - 1.2 * s, fy - 1.2 * s, fx + 1.2 * s, fy + 1.2 * s], fill=fr)
            x += 13 * s
    dr.rectangle([x0 - 4 * s, yb, x1 + 4 * s, yb + 2.4 * s], fill=R[tod]["basalt"][0])


def hareubang(img, x, yb, h, tod):
    """Dol hareubang: a basalt grandfather statue, mushroom hat, bulging eyes, hands on the belly."""
    dr = ImageDraw.Draw(img)
    b = R[tod]["basalt"]
    w = h * 0.36
    dr.rounded_rectangle([x - w / 2, yb - h * 0.72, x + w / 2, yb], radius=w * 0.3, fill=b[1])
    dr.rectangle([x + w * 0.1, yb - h * 0.72, x + w / 2, yb], fill=b[0])                 # shade side (sun left)
    dr.ellipse([x - w * 0.62, yb - h * 0.86, x + w * 0.62, yb - h * 0.66], fill=b[1])       # hat brim
    dr.rounded_rectangle([x - w * 0.42, yb - h, x + w * 0.42, yb - h * 0.76], radius=w * 0.3, fill=b[1])
    dr.rectangle([x + w * 0.12, yb - h, x + w * 0.42, yb - h * 0.76], fill=b[0])
    e = w * 0.16
    for ex in (-0.2, 0.2):
        dr.ellipse([x + ex * w - e, yb - h * 0.62 - e, x + ex * w + e, yb - h * 0.62 + e], fill=b[2])
    dr.rectangle([x - w * 0.36, yb - h * 0.38, x + w * 0.36, yb - h * 0.3], fill=b[0])      # hands on the belly
    dr.rectangle([x - w * 0.7, yb - 2, x + w * 0.7, yb + h * 0.04], fill=b[0])               # base stone


def black_pine(dr, x, yb, h, ramp, trunk, s, seed):
    """Japanese black pine: a leaning dark trunk and flat umbrella tiers."""
    rng = np.random.default_rng(seed)
    lean = rng.uniform(-0.15, 0.15) * h
    dr.polygon([(x - 2 * s, yb), (x + 2 * s, yb), (x + lean + 1.5 * s, yb - h * 0.8), (x + lean - 1.5 * s, yb - h * 0.8)],
               fill=trunk)
    for i, (f, ww) in enumerate(((0.62, 0.55), (0.8, 0.42), (0.95, 0.28))):
        cx, cy = x + lean * f, yb - h * f
        dr.ellipse([cx - ww * h * 0.5, cy - h * 0.09, cx + ww * h * 0.5, cy + h * 0.05], fill=ramp[0])
        dr.ellipse([cx - ww * h * 0.5, cy - h * 0.09, cx + ww * h * 0.1, cy], fill=ramp[1])


def taegukgi(layer, x, yb, h, is_night, pole, s):
    """The Korean flag, flat: white field, red-over-blue taegeuk, four black trigram blocks (no emoji)."""
    dr = ImageDraw.Draw(layer)
    white, red, blue, black = (((246, 244, 236), (200, 48, 44), (46, 82, 160), (30, 30, 36)) if not is_night else
                               ((150, 152, 190), (104, 58, 92), (46, 56, 118), (24, 24, 40)))
    dr.rectangle([x - 1.3 * s, yb - h, x + 1.3 * s, yb], fill=pole)
    fw, fh = 0.5 * h, 0.33 * h
    x0, y0 = x + 1.3 * s, yb - h + 1 * s
    dr.rectangle([x0, y0, x0 + fw, y0 + fh], fill=white)
    cx, cy, rr = x0 + fw / 2, y0 + fh / 2, fh * 0.26
    dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=blue)
    dr.chord([cx - rr, cy - rr, cx + rr, cy + rr], 180, 360, fill=red)
    for (fx, fy) in ((0.14, 0.2), (0.86, 0.2), (0.14, 0.8), (0.86, 0.8)):
        bx, by = x0 + fx * fw, y0 + fy * fh
        dr.rectangle([bx - fw * 0.06, by - fh * 0.1, bx + fw * 0.06, by + fh * 0.1], fill=black)


def silver_grass(layer, x0, x1, yb_fn, tod, s, seed=3, n=26, hmin=50, hmax=110):
    """Silver grass (Miscanthus) clumps on the rim: fans of 2-px blades with pale feathery plumes."""
    dr = ImageDraw.Draw(layer)
    rng = np.random.default_rng(seed)
    blade = R[tod]["pasture"][0]
    plume = R[tod]["silvergrass"]
    for _ in range(n):
        x = rng.uniform(x0, x1)
        yb = yb_fn(x)
        h = rng.uniform(hmin, hmax) * s
        for j in range(int(rng.integers(5, 9))):
            a = rng.uniform(-0.45, 0.45)
            tx, ty = x + a * h, yb - h * rng.uniform(0.75, 1.0)
            dr.line([(x, yb), (tx, ty)], fill=blade, width=max(2, int(2 * s)))
            # plume (c3: the old stem+barbs read as hooks): a fluffy spindle continuing the blade, nodding
            # slightly downwind; lit half + shade half (two inks, no 1-px strokes)
            pc = plume[2 if a < 0.1 else 1]
            ux, uy = (tx - x) / h, (ty - yb) / h
            n_ = (ux * ux + uy * uy) ** 0.5
            ux, uy = ux / n_, uy / n_
            L, wd = h * rng.uniform(0.34, 0.44), h * 0.032 + 1.2 * s
            px_, py_ = -uy, ux
            pts_l, pts_r = [], []
            for q in np.linspace(0, 1, 7):
                cx_ = tx + ux * L * q + h * 0.06 * q * q        # nod toward the wind (right)
                cy_ = ty + uy * L * q + h * 0.04 * q * q
                ww = wd * np.sin(np.pi * min(1.0, q * 1.15 + 0.05)) ** 0.7
                pts_l.append((cx_ + px_ * ww, cy_ + py_ * ww))
                pts_r.append((cx_ - px_ * ww, cy_ - py_ * ww))
            dr.polygon(pts_l + pts_r[::-1], fill=pc)
            dr.polygon([(tx, ty)] + pts_r[1:], fill=plume[1 if a < 0.1 else 0])


def jeju_horse(img, x, yb, h, coat, dark, face=1, graze=False):
    """A Jeju pony (~1.2 m, chestnut): round barrel, short thick legs, arched neck, dark mane and tail.
    h = withers height in canvas px; face = +1 right / -1 left; graze = head down to the grass."""
    dr = ImageDraw.Draw(img)
    f = face
    lw = max(2.0, h * 0.09)
    for lx in (-0.55, -0.38, 0.28, 0.44):                                 # legs (2+ px strokes)
        dr.rectangle([x + f * lx * h - lw / 2, yb - 0.6 * h, x + f * lx * h + lw / 2, yb], fill=coat if lx in (-0.55, 0.28) else dark)
    dr.ellipse([x - 0.75 * h, yb - 1.02 * h, x + 0.62 * h, yb - 0.5 * h], fill=coat)                # barrel
    if f < 0:
        pass
    nx0, ny0 = x + f * 0.42 * h, yb - 0.95 * h
    if graze:
        hx, hy = x + f * 0.95 * h, yb - 0.18 * h
    else:
        hx, hy = x + f * 0.78 * h, yb - 1.42 * h
    dr.polygon([(nx0 - f * 0.12 * h, ny0 - 0.02 * h), (nx0 + f * 0.14 * h, ny0 + 0.22 * h),
                (hx + f * 0.02 * h, hy + 0.1 * h), (hx - f * 0.1 * h, hy - 0.06 * h)], fill=coat)          # neck
    dr.polygon([(hx - f * 0.1 * h, hy - 0.1 * h), (hx + f * 0.3 * h, hy + (0.02 if not graze else 0.12) * h),
                (hx + f * 0.28 * h, hy + (0.16 if not graze else 0.26) * h), (hx - f * 0.04 * h, hy + 0.14 * h)],
               fill=coat)                                                                           # head
    dr.line([(nx0 - f * 0.12 * h, ny0 - 0.02 * h), (hx - f * 0.1 * h, hy - 0.06 * h)], fill=dark,
            width=int(max(2, h * 0.08)))                                                            # mane
    tx = x - f * 0.74 * h
    dr.polygon([(tx, yb - 0.92 * h), (tx - f * 0.12 * h, yb - 0.4 * h), (tx - f * 0.02 * h, yb - 0.38 * h),
                (tx + f * 0.05 * h, yb - 0.85 * h)], fill=dark)                                     # tail


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    r = R[tod]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        top = _ground_top(lab)
        img = windbreaks(img, sc, lab, tod, s)
        img = stone_walls(img, sc, lab, tod, s)
        # (a) the cloud belt on the flank at ~1,300-1,500 m, thicker on the windward (left) side; behind the summit
        sxp = int(sc.summit_x * W)
        sy = top[sxp]
        lay = mo.layer(img)
        if not is_night:
            sky.cloud_belt(lay, -0.05 * W, 0.42 * W, sy + 200 * s, 30 * s, r["cloud"], SUN, seed=4, lobe=18)
            sky.cloud_belt(lay, 0.80 * W, 1.05 * W, sy + 172 * s, 22 * s, r["cloud"], SUN, seed=5, lobe=14)
        else:
            sky.cloud_belt(lay, -0.05 * W, 0.36 * W, sy + 200 * s, 26 * s, r["cloud"], SUN, seed=4, lobe=16)
        a = np.asarray(lay).copy()                       # the belt hides behind nearer ground (oreum, plain)
        terr_near = (lab >= 1) & (lab < T.WATER_L) & (np.nan_to_num(sc.dist, nan=1e12) < 13000)
        a[terr_near, 3] = 0
        a[int(sy + 179 * s):, :int(0.5 * W), 3] = 0     # the belt's flat foot never shows through ridge gaps
        a[int(sy + 158 * s):, int(0.75 * W):, 3] = 0
        from scipy import ndimage as _ndi                # drop the belt's 1-px rim lines (box edges at its ends)
        a[~_ndi.binary_opening(a[..., 3] > 0, np.ones((3, 3), bool), iterations=max(1, int(s))), 3] = 0
        lay = Image.fromarray(a)
        img = mo.mark("cloud_belt", lay, img, dict(kind="drift", period_s=150, path=dict(dx=0.04)), depth="hero")
        # (b) the near rim of Sangumburi: a straw bank with silver grass, a hareubang, black pines
        gy = lambda x: H * 0.885 + 0.02 * H * np.sin(x / W * 4.1 + 0.6) - 0.02 * H * (x / W)   # noqa: E731
        dr = ImageDraw.Draw(img)
        xs = np.linspace(0, W, 120)
        dr.polygon([(float(x), float(gy(x))) for x in xs] + [(W, H), (0, H)], fill=r["pasture"][1])
        dr.polygon([(float(x), float(gy(x) + 0.05 * H)) for x in xs] + [(W, H), (0, H)], fill=R[tod]["moor"][0])
        # (c) the ranch below the rim: a tangerine orchard, a shed with a blue tin roof, the Korean flag, horses
        yb_r = gy(0.30 * W) - 2 * s
        orchard(img, 0.17 * W, 0.29 * W, gy(0.23 * W) - 1 * s, tod, s)
        inks = P.culture_inks(CULTURE, tod)
        inks = dict(inks, roof=P.ramp("#3e74a8", 3, 0.10, 0.10) if not is_night else P.RAMPS["night"]["water_sea"])
        lit = kit.house(img, 0.335 * W, yb_r, 46 * s, CULTURE, inks, sun=SUN, night=is_night, lit=0.75)
        lay = mo.layer(img)
        taegukgi(lay, 0.375 * W, gy(0.375 * W), 58 * s, is_night, r["basalt"][0], s)
        img = mo.mark("flag", lay, img, dict(kind="flutter", period_s=2), depth="near")
        dr = ImageDraw.Draw(img)
        # Jeju horses (chestnut, ~1.2 m; drawn big at poster scale) grazing in front of the shed
        if not is_night:
            for hx, face, gz in ((0.46, 1, True), (0.505, -1, False), (0.545, 1, True)):
                jeju_horse(img, hx * W, gy(hx * W) + 4 * s, 22 * s, (150, 82, 46), (70, 40, 30), face=face, graze=gz)
        # black pines and the hareubang on the rim (right), the plan line's calm foot below
        dr = ImageDraw.Draw(img)
        black_pine(dr, 0.90 * W, gy(0.90 * W) + 8 * s, 150 * s, R[tod]["forest_pine"], r["basalt"][0], s, 1)
        black_pine(dr, 0.06 * W, gy(0.06 * W) + 8 * s, 120 * s, R[tod]["forest_pine"], r["basalt"][0], s, 2)
        hareubang(img, 0.78 * W, gy(0.78 * W) + 14 * s, 92 * s, tod)
        lay = mo.layer(img)
        silver_grass(lay, 0.0, W, lambda x: gy(x) + 34 * s, tod, s, seed=3, n=18, hmin=44, hmax=86)
        img = mo.mark("silver_grass", lay, img, dict(kind="sway", period_s=5), depth="near")
        if is_night:
            if lit:
                night.glows(img, lit)
            lay = mo.layer(img)
            d2 = ImageDraw.Draw(lay)
            rng = np.random.default_rng(6)
            mat, tone, hz = _decode(lab)
            terr = (lab >= 1) & (lab < T.WATER_L)
            ys, xs = np.nonzero(terr & (mat == T.GRASS) & (np.nan_to_num(sc.dist, nan=0) > 2000))
            far_from_pines = (np.abs(xs - 0.9 * W) > 50 * s) & (np.abs(xs - 0.06 * W) > 50 * s)
            ys, xs = ys[far_from_pines], xs[far_from_pines]
            for i in rng.choice(len(ys), size=min(9, len(ys)), replace=False) if len(ys) else []:
                x, y = xs[i], ys[i]
                d2.rectangle([x - 1.5 * s, y - 1.5 * s, x + 1.5 * s, y + 1.5 * s], fill=night.WINDOW + (255,))
            img = mo.mark("ranch_lights", lay, img, dict(kind="twinkle", period_s=8), depth="middle")
        else:
            lay = mo.layer(img)
            for bx, by, sp in ((0.30, 0.16, 18), (0.34, 0.19, 14), (0.26, 0.2, 12)):
                life.bird(lay, (bx + 0.5) * W * 0.9, by * H + 60 * s, sp * s, (30, 28, 34))
            img = mo.mark("crows", lay, img, dict(kind="cross", period_s=30, path=dict(dx=0.2)), depth="sky")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    args = sys.argv[1:]
    probe = "probe" in args
    which = [a for a in args if a != "probe"] or ["app", "wall"]
    if "app" in which:
        if probe:
            sc.cast(1280, 820)
            T.render(sc, DAY, LAND, (1280, 820), 1, f"{T.OUT}/{PEAK}-h12.00-app.png", extras(DAY, motion.Motion(PEAK, "p")))
        else:
            sc.cast(2560, 1640)
            for hour, st in (("h12.00", DAY), ("h21.00", NIGHT)):
                mo = motion.Motion(PEAK, hour)
                T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
                if mo.items:                       # trail_export replays main() without rendering the night
                    mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DUSK, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
