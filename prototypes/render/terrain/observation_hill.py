"""Observation Hill from Hut Point Ridge (McMurdo Station, Ross Island) as a screen-printed park poster.

references/observation-hill/notes.md + ref-1 (taken from almost this spot): a small, near-perfect dark cone of
basanite scoria with straight flanks and Scott's jarrah cross on top, late-December snow only as streaks in the
gullies; McMurdo Station's long flat-faced industrial boxes (tan, brown, green, blue-grey) and rows of coloured
containers on dark gravel at its foot; the white fuel-tank farm on terraces on the hill's lower slope; the flat
white McMurdo Ice Shelf to a very low horizon with White Island a pale swell; a deep clean polar blue sky.
Midnight sun: there is no dark night in late December, so 21:00 is the low gold evening sun from the WNW
(behind the viewer) with long shadows and lit windows (notes, "What the scene gets wrong" 6).

Motion (tlib.motion layers + <peak>-<hour>-motion.json): skuas cross, windsock flutter, truck cross on the ice road,
steam (smoke) from the power plant stack, red-parka walkers cross.

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python observation_hill.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from geo import elevation_angle, inverse, local_xy  # noqa: E402
from tlib import motion  # noqa: E402

PID = "observation-hill"
GRAVEL = T.GRASS          # the GRASS slot carries McMurdo's dark gravel flats (no plants at all here)

LAND = dict(
    treeline=0, forest_slope=0, grass_slope=0, grass_below=0,
    haze_km=[1.8, 8.0, 30.0], mode=9, min_area=900,
    flat_tone={T.FOREST: 1},     # FOREST slot = sea ice + ice shelf (one calm ink)
    tone_smooth=dict(k=0.03, mats=[T.ROCK, GRAVEL]),
    # custom keys read by materials() below
    ice_h=6.0, ice_slope=5.0, gravel_slope=9.0, gravel_h=75.0,
    streaks=dict(n=21, sharp=8.0, above=110.0, amp=60.0, seed=4),
)

MOTION = []   # filled by mark(): (name, kind, period_s, path) for Track M's layered export


def mark(name, kind, period, path):
    if not any(m[0] == name for m in MOTION):
        MOTION.append((name, kind, period, path))


def materials(sc, m):
    """Polar materials: scoria rock everywhere, gravel on the station flats, white ice on the sea ice and the
    shelf, snow only as streaks in the cone's gullies (late December) and drifts in hollows."""
    H, W = sc.dist.shape
    terr = ~np.isnan(sc.dist)
    h = np.nan_to_num(sc.h, nan=0.0)
    sl = np.nan_to_num(sc.slope, nan=90.0)
    d = np.nan_to_num(sc.dist, nan=1e9)
    mat = np.full((H, W), T.ROCK, np.int16)
    grav = terr & (sl < m["gravel_slope"]) & (h < m["gravel_h"]) & (d < 2600)
    mat[grav] = GRAVEL
    ice = terr & (((h < m["ice_h"]) & (sl < m["ice_slope"])) | (d > 2600) & (sl < 6))
    mat[ice] = T.FOREST
    mat[terr & (mat == T.ROCK) & (h < 35) & (d < 1500)] = GRAVEL     # low scoria slopes = the gravel ink
    st = m["streaks"]
    ok = terr & (h > st["above"] - 20) & (d < 3000)
    if ok.any():
        x, y = local_xy(sc.lat[ok], sc.lon[ok], sc.cfg["lat"], sc.cfg["lon"])
        th = np.arctan2(x, y)
        rr = np.hypot(x, y)
        rng = np.random.default_rng(st["seed"])
        # irregular drifts: 2-D smooth noise in local metres (no radial period), more snow on the lee (SW) side
        # and in hollows; dark scree ribs = the fall-line maxima left bare between drift tongues
        nz = np.zeros_like(th)
        for lam, amp in ((170.0, 1.0), (95.0, 0.7), (55.0, 0.45), (33.0, 0.3)):
            for _ in range(2):
                a = rng.uniform(0, math.pi)
                nz = nz + amp * np.sin((x * math.cos(a) + y * math.sin(a)) / lam * 2 * math.pi / 2.2
                                       + rng.uniform(0, 6.3))
        nz = nz / 2.6
        # fall-line ribs: a few uneven radial rock ribs (irregular angles, broad and narrow), not a period
        rib = np.zeros_like(th)
        for ang, wdt in ((200, 0.06), (228, 0.035), (251, 0.05), (276, 0.03), (310, 0.045), (165, 0.04),
                         (140, 0.03), (330, 0.035)):
            dth = np.angle(np.exp(1j * (th - math.radians(ang) + 0.15 * nz)))
            rib = np.maximum(rib, np.exp(-(dth / wdt) ** 2))
        lee = 0.5 + 0.5 * np.cos(th - math.radians(215))
        score = 0.55 * nz + 0.9 * lee - 0.9 * rib + (h[ok] - st["above"]) / 260.0
        s = (score > 0.42) & (sl[ok] < 42) & (lee > 0.3)
        sub = mat[ok]
        sub[s] = T.SNOW
        mat[ok] = sub
    return mat


T.materials = materials

DAY = dict(
    # 12:00 NZDT, 29 Dec: the sun high in the north, behind the viewer's left shoulder; the north-west flank
    # we see is lit, the right (south-west) flank turns to shade
    sun_az=20, sun_alt=34, tone_edges=[0.55, 0.82],
    sky=[(214, 228, 240), (190, 212, 236), (160, 194, 230), (130, 174, 224), (104, 152, 214),
         (82, 130, 204), (64, 112, 194), (52, 96, 182)],
    sky_grad=[(196, 214, 234), (172, 202, 232), (96, 146, 212), (46, 88, 176)], sky_stops=[0, 0.08, 0.38, 1],
    haze=(196, 214, 232), haze_amt=[0.0, 0.1, 0.3, 0.5], snow_haze=0.6,
    pal=dict(snow=[(168, 190, 220), (214, 226, 242), (246, 249, 252)],
             rock=[(40, 36, 40), (62, 54, 54), (92, 78, 72)],
             forest=[(244, 248, 252)] * 3,
             grass=[(58, 54, 58), (82, 76, 76), (108, 100, 96)]),
    water=(40, 70, 110),
    bld=dict(lit=0.0, shade=0.32, roof=(196, 200, 204), win=(44, 46, 58), tank=(234, 236, 236),
             tank_sh=(176, 184, 196), cross=(30, 26, 26), pole=(52, 48, 50), skua=(70, 56, 46),
             sock=[(236, 110, 40), (240, 236, 228)], steam=(236, 240, 246), parka=(206, 40, 40),
             road=(44, 42, 46), truck=(236, 150, 30), drift=(226, 234, 244), block=(30, 27, 30), block_lit=(78, 68, 64)),
)

EVE = dict(
    # 21:00 NZDT: the midnight-sun "night" (real: no darkness in late December). Designed as a low-sun night:
    # the sun low in the WNW (alt ~9) rakes gold across the facing flank, long blue shadows, a deep cool sky
    # overhead and a darker land than noon (warm-cool split)
    sun_az=292, sun_alt=9, tone_edges=[0.46, 0.74],
    sky=[(236, 196, 170), (204, 176, 184), (150, 140, 180), (110, 112, 168), (80, 88, 150),
         (60, 68, 132), (44, 52, 112), (32, 40, 94)],
    sky_grad=[(232, 190, 162), (186, 160, 178), (78, 90, 152), (26, 34, 84)], sky_stops=[0, 0.08, 0.36, 1],
    haze=(206, 170, 170), haze_amt=[0.0, 0.12, 0.3, 0.5], snow_haze=0.5,
    pal=dict(snow=[(112, 118, 170), (196, 168, 172), (244, 214, 186)],
             rock=[(28, 24, 38), (58, 42, 48), (118, 76, 58)],
             forest=[(214, 180, 176)] * 3,
             grass=[(44, 38, 52), (62, 50, 60), (92, 70, 66)]),
    water=(44, 50, 96),
    bld=dict(lit=0.0, shade=0.5, roof=(196, 170, 160), win=(255, 206, 120), tank=(236, 206, 180),
             tank_sh=(120, 114, 156), cross=(24, 18, 26), pole=(40, 30, 40), skua=(60, 42, 40),
             sock=[(236, 110, 44), (230, 210, 196)], steam=(226, 200, 192), parka=(200, 44, 40),
             road=(36, 30, 40), truck=(236, 150, 40), drift=(196, 172, 182), block=(22, 18, 28), block_lit=(104, 66, 52),
             lit_win=True, dim=0.72),
)


# ---------------------------------------------------------------------------------------------------------
def project(sc, lat, lon, h=None):
    """(lat, lon[, ground h]) -> render px (x, y_ground, dist_m)."""
    az, d = inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    az, d = float(az), float(d)
    if h is None:
        h = float(sc.D(np.array([lat]), np.array([lon]))[0])
    x = sc.W / 2 + ((az - sc.az_c + 180) % 360 - 180) * sc.ppx
    ang = float(elevation_angle(h, d, sc.h0))
    return x, sc.hy - ang * sc.ppy, d


def px_m(sc, d):
    """Vertical px per metre at distance d (true size)."""
    return math.degrees(1.0 / d) * sc.ppy


def shade(c, k):
    return tuple(int(round(v * (1 - k))) for v in c)


# McMurdo's buildings: (colour, length m, height m, storeys) -- long flat-faced boxes, low-pitched roofs
BCOL = [(196, 160, 112), (150, 104, 74), (84, 110, 88), (110, 126, 146), (176, 82, 62), (206, 186, 150)]
CONT = [(196, 52, 40), (226, 124, 40), (232, 190, 52), (52, 96, 160), (60, 120, 90), (220, 220, 214)]


def ground_pts(sc, lab, rng, n, dmin, dmax, hmin, hmax, smax, xmin, xmax):
    """Visible gentle ground pixels (render coords) in a distance/height window, nearest-visible only."""
    H, W = sc.dist.shape
    d = np.nan_to_num(sc.dist, nan=1e9)
    h = np.nan_to_num(sc.h, nan=-1)
    sl = np.nan_to_num(sc.slope, nan=90)
    ok = (d > dmin) & (d < dmax) & (h > hmin) & (h < hmax) & (sl < smax)
    ok[:, :int(xmin * W)] = False
    ok[:, int(xmax * W):] = False
    ys, xs = np.nonzero(ok)
    if not len(ys):
        return []
    i = rng.choice(len(ys), size=min(n, len(ys)), replace=False)
    return list(zip(xs[i], ys[i], d[ys[i], xs[i]]))


def box_building(dr, x, yb, w, hpx, col, st, rng, lit_side, windows):
    """A long flat-faced box seen slightly from above: lit facade, a shaded gable end, a pale low-pitch roof
    strip, rows of small square windows (one row per storey)."""
    end = max(2, int(w * rng.uniform(0.14, 0.22)))
    roof_h = max(2, int(hpx * 0.18))
    face = col if st["lit"] == 0 else tuple(min(255, int(v * (1 + st["lit"]))) for v in col)
    face = tuple(int(v * st.get("dim", 1.0)) for v in face)
    col = face
    sh = shade(col, st["shade"])
    if lit_side > 0:
        fx0, fx1, ex0, ex1 = x, x + w - end, x + w - end, x + w
    else:
        ex0, ex1, fx0, fx1 = x, x + end, x + end, x + w
    dr.rectangle([fx0, yb - hpx, fx1, yb], fill=face)
    dr.rectangle([ex0, yb - hpx, ex1, yb], fill=sh)
    dr.polygon([(x - 1, yb - hpx), (x + w + 1, yb - hpx), (x + w - end * 0.4, yb - hpx - roof_h),
                (x + end * 0.4, yb - hpx - roof_h)], fill=st["roof"])
    if windows:
        storeys = windows
        ws = max(2, int(hpx / (storeys * 2.6)))
        for s in range(storeys):
            wy = yb - hpx + (s + 0.5) * hpx / storeys - ws / 2
            gap = ws * 3
            for wx in np.arange(fx0 + ws * 1.5, fx1 - ws * 1.5, gap):
                lit = st.get("lit_win") and (int(wx * 7.3 + wy * 13.1) % 10) < 7   # no rng draw
                dr.rectangle([wx, wy, wx + ws, wy + ws], fill=st["win"] if (lit or not st.get("lit_win"))
                             else shade(face, 0.45))


def tank(dr, x, yb, w, hpx, st):
    """A squat white fuel tank: lit cylinder with a shaded right third and an elliptical roof."""
    e = max(2, hpx * 0.28)
    dr.rectangle([x, yb - hpx, x + w, yb - e / 2], fill=st["tank"])
    dr.ellipse([x, yb - e, x + w, yb], fill=st["tank"])
    dr.rectangle([x + w * 0.68, yb - hpx, x + w, yb - e / 2], fill=st["tank_sh"])
    dr.pieslice([x, yb - e, x + w, yb], 0, 90, fill=st["tank_sh"])
    dr.ellipse([x, yb - hpx - e / 2, x + w, yb - hpx + e / 2], fill=shade(st["tank"], 0.06))


def scott_cross(dr, sc, st):
    xs, ys, d = project(sc, sc.cfg["lat"], sc.cfg["lon"], sc.summit_h)
    # find the real drawn summit top near the projected x (the skyline pixel)
    k = px_m(sc, d) * 1.6            # poster licence: cross drawn ~1.6x true so it reads (3.5 m jarrah)
    hpx, arm = 3.5 * k, 2.0 * k
    lw = max(2, int(0.28 * k))
    dr.rectangle([xs - lw / 2, ys - hpx, xs + lw / 2, ys + 2], fill=st["cross"])
    dr.rectangle([xs - arm / 2, ys - hpx * 0.72 - lw / 2, xs + arm / 2, ys - hpx * 0.72 + lw / 2], fill=st["cross"])


def skua(dr, x, y, s, col):
    """South polar skua in a glide: a dark shallow-M wing line with white wing flashes."""
    dr.line([(x - s, y - s * 0.15), (x - s * 0.45, y - s * 0.32), (x, y), (x + s * 0.45, y - s * 0.32),
             (x + s, y - s * 0.12)], fill=col, width=max(2, int(s * 0.16)))
    dr.ellipse([x - s * 0.14, y - s * 0.1, x + s * 0.14, y + s * 0.12], fill=col)
    for sg in (-1, 1):
        dr.line([(x + sg * s * 0.55, y - s * 0.29), (x + sg * s * 0.7, y - s * 0.24)], fill=(236, 232, 226),
                width=max(1, int(s * 0.08)))


def extras(style, mo):
    st = style["bld"]

    def f(img, sc, lab, ss):
        W, H = img.size
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(31)
        terr = lab < T.SKY0
        # --- station: grown along the flats between the ridge and the cone, far first --------------------
        items = []
        # lanes first: McMurdo's dark gravel roads follow the ground at a few distances (contours of the cast)
        dist = np.nan_to_num(sc.dist, nan=1e9)
        hgt = np.nan_to_num(sc.h, nan=1e9)
        arr = np.asarray(img).copy()
        road = np.array(st["road"], np.uint8)
        for dd in (700.0, 880.0, 1080.0, 1300.0):
            band = 5.0 * dd / 700.0
            rm = (np.abs(dist - dd) < band) & (hgt < 45) & terr & (np.nan_to_num(sc.slope, nan=90) < 8)
            rm[:, :int(0.08 * W)] = False
            rm[:, int(0.70 * W):] = False
            arr[rm] = road
        img.paste(Image.fromarray(arr))
        dr = ImageDraw.Draw(img)
        # container yards: rows of tiny coloured blocks on the gravel
        for (x, y, d) in ground_pts(sc, lab, rng, 46, 620, 1500, 5, 60, 6, 0.12, 0.62):
            items.append(("yard", x, y, d))
        for (x, y, d) in ground_pts(sc, lab, rng, 16, 650, 1400, 8, 60, 7, 0.10, 0.60):
            items.append(("bld", x, y, d))
        items.sort(key=lambda t: -t[3])
        for kind, x, y, d in items:
            k = px_m(sc, d)
            if kind == "yard":
                cw, chh = 6.1 * k * 1.3, 2.6 * k * 1.3
                n = int(rng.integers(3, 7))
                for i in range(n):
                    c = CONT[int(rng.integers(len(CONT)))]
                    dr.rectangle([x + i * cw * 1.05, y - chh, x + i * cw * 1.05 + cw, y], fill=c)
                    dr.rectangle([x + i * cw * 1.05, y - chh, x + i * cw * 1.05 + cw, y - chh * 0.75],
                                 fill=tuple(min(255, v + 30) for v in c))
            else:
                L = rng.uniform(35, 70)
                st_n = int(rng.integers(2, 4))
                hm = 3.6 * st_n + 1
                w, hp = L * k * 0.7, hm * k * 1.15
                col = BCOL[int(rng.integers(len(BCOL)))]
                box_building(dr, x - w / 2, y + 1, w, hp, col, st, rng, 1, st_n)
        # --- fuel tank farm on terraces on the lower slope of the cone -------------------------------------
        tpts = ground_pts(sc, lab, np.random.default_rng(5), 10, 900, 1700, 28, 70, 14, 0.30, 0.72)
        tpts.sort(key=lambda t: -t[2])
        placed = []
        for x, y, d in tpts:
            k = px_m(sc, d)
            w, hp = 30 * k * 0.55, 11 * k * 1.1
            if any(abs(x - px) < w * 0.9 and abs(y - py) < hp for px, py in placed):
                continue
            placed.append((x, y))
            dr.rectangle([x - w / 2 - 4, y - 1, x + w / 2 + 4, y + 2 * ss], fill=style["pal"]["grass"][2])
            tank(dr, x - w / 2, y + 1, w, hp, st)
        # --- power poles along the road up the ridge (near) ----------------------------------------------
        for i, fx in enumerate(np.linspace(0.05, 0.2, 3)):
            x = int(fx * W)
            col = terr[:, x]
            if not col.any():
                continue
            yb = H - 1
            ytop = int(np.argmax(col))
            yb = min(H - 1, ytop + int((H - ytop) * (0.55 - 0.06 * i)))
            hp = H * (0.11 - 0.012 * i)
            dr.line([(x, yb), (x, yb - hp)], fill=st["pole"], width=max(2, int(ss * 2.2 - i * 0.2)))
            dr.line([(x - hp * 0.16, yb - hp * 0.92), (x + hp * 0.16, yb - hp * 0.92)], fill=st["pole"],
                    width=max(2, int(ss * 1.6)))
        # --- near ridge: flat snow drifts in the hollows, angular basalt blocks, a red-parka pair --------
        fg = np.random.default_rng(41)
        top_row = np.argmax(terr, axis=0)
        for i in range(7):
            cx = fg.uniform(0.03, 0.97) * W
            cy = H * fg.uniform(0.94, 0.99)
            w = W * fg.uniform(0.05, 0.11)
            hh = H * fg.uniform(0.006, 0.011)
            u = np.linspace(0, 1, 24)
            top = cy - hh * np.sin(np.pi * u) ** 0.5 * (1 + 0.25 * np.sin(u * 9 + i))
            poly = [(cx - w / 2 + w * a, b) for a, b in zip(u, top)]
            dr.polygon(poly, fill=st["drift"])
        for i in range(9):
            cx = fg.uniform(0.0, 1.0) * W
            cy = H * fg.uniform(0.955, 1.0)
            r = H * fg.uniform(0.012, 0.03)
            pts = [(cx - r * 1.2, cy), (cx - r * 0.9, cy - r * 0.8), (cx - r * 0.1, cy - r * fg.uniform(1.0, 1.4)),
                   (cx + r * 0.8, cy - r * 0.7), (cx + r * 1.1, cy)]
            dr.polygon(pts, fill=st["block"])
            dr.polygon([pts[1], pts[2], (cx - r * 0.2, cy - r * 0.5)], fill=st["block_lit"])
        # --- Scott's cross on the summit -----------------------------------------------------------------
        scott_cross(dr, sc, st)
        # --- motion layers (tlib.motion: each moving thing in its own RGBA layer, marked) ----------------
        def layer():
            lay = mo.layer(img)
            return lay, ImageDraw.Draw(lay)
        # two people in red parkas walking the ridge road toward Ob Hill (true size at ~120 m, x1.6)
        lay, ld = layer()
        for j, px_ in enumerate((0.045, 0.062)):
            x = px_ * W
            y = H * (0.905 + 0.004 * j)
            ph = H * 0.034
            ld.rectangle([x - ph * 0.17, y - ph * 0.78, x + ph * 0.17, y - ph * 0.36], fill=st["parka"])
            ld.rectangle([x - ph * 0.14, y - ph * 0.36, x + ph * 0.14, y], fill=(40, 40, 46))
            ld.ellipse([x - ph * 0.12, y - ph, x + ph * 0.12, y - ph * 0.76], fill=(236, 200, 170))
        img = mo.mark("walkers", lay, img, dict(kind="cross", period_s=60, path=[[0.045, 0.905], [0.11, 0.90]]),
                      depth="foreground")
        # an orange Delta-style truck on the ice road toward the shelf
        tp = ground_pts(sc, lab, np.random.default_rng(17), 1, 900, 1400, 5, 40, 5, 0.66, 0.74)
        if tp:
            lay, ld = layer()
            x, y, d = tp[0]
            k = px_m(sc, d) * 1.5
            ld.rectangle([x, y - 3.2 * k, x + 7 * k, y - 0.9 * k], fill=st["truck"])
            ld.rectangle([x + 4.8 * k, y - 4.4 * k, x + 7 * k, y - 3.2 * k], fill=st["truck"])
            for wx in (x + 1.2 * k, x + 5.6 * k):
                ld.ellipse([wx - 0.9 * k, y - 1.8 * k, wx + 0.9 * k, y], fill=(30, 30, 34))
            img = mo.mark("truck", lay, img, dict(kind="cross", period_s=40,
                                                  path=[[x / W, y / H], [(x + 0.06 * W) / W, y / H]]), depth="land")
        # an orange windsock on a mast at the station (mast still, sock flutters)
        dr = ImageDraw.Draw(img)
        pts = ground_pts(sc, lab, np.random.default_rng(9), 1, 600, 900, 10, 50, 6, 0.40, 0.50)
        if pts:
            fx, fy, fd = pts[0]
            k = px_m(sc, fd) * 1.4
            top = fy - 10 * k
            dr.line([(fx, fy), (fx, top)], fill=st["pole"], width=max(2, int(ss)))
            lay, ld = layer()
            sw, sh_ = 4.0 * k, 1.2 * k
            for i in range(4):
                x0 = fx + i * sw / 4
                a, b = 0.1 * i * sh_ / 2, 0.1 * (i + 1) * sh_ / 2
                ld.polygon([(x0, top + a), (x0 + sw / 4, top + b), (x0 + sw / 4, top + sh_ - b),
                            (x0, top + sh_ - a)], fill=st["sock"][i % 2])
            img = mo.mark("windsock", lay, img, dict(kind="flutter", period_s=1.2, path=[[fx / W, top / H]]),
                          depth="land")
        # steam from the power plant (stack still, plume smokes)
        dr = ImageDraw.Draw(img)
        sp = ground_pts(sc, lab, np.random.default_rng(13), 1, 850, 1150, 8, 40, 6, 0.12, 0.45)
        if sp:
            x, y, d = sp[0]
            k = px_m(sc, d)
            dr.rectangle([x - 1.2 * k, y - 18 * k, x + 1.2 * k, y], fill=shade(BCOL[3], 0.2))
            lay, ld = layer()
            for i in range(5):
                r = (1.4 + i * 0.7) * k
                cx, cy = x + i * 3.6 * k, y - 18 * k - r * 0.6 - i * 1.4 * k
                ld.ellipse([cx - r, cy - r, cx + r, cy + r], fill=st["steam"])
            img = mo.mark("steam", lay, img, dict(kind="smoke", period_s=6,
                                                  path=[[x / W, (y - 18 * k) / H], [(x + 20 * k) / W, (y - 40 * k) / H]]),
                          depth="land")
        # skuas over the station, in the sky right of the title area
        lay, ld = layer()
        for (bx, by, bs) in [(0.82, 0.30, 0.016), (0.88, 0.26, 0.012), (0.70, 0.18, 0.010)]:
            skua(ld, bx * W, by * H, bs * W, st["skua"])
        img = mo.mark("skuas", lay, img, dict(kind="cross", period_s=30, path=[[0.70, 0.30], [0.95, 0.22]]),
                      depth="sky")
        return img
    return f


def main():
    t0 = time.time()
    # poster licence: the eye ~35 m up Hut Point Ridge's crest (ref-1's camera height) so the McMurdo Ice Shelf
    # shows as a white plain over the saddle left of the cone
    T.PEAKS[PID]["eye_lift"] = float(os.environ.get("OH_LIFT", 35.0))
    # fov 26 (data frame 44): the cone fills the right half like ref-1; relief 1.15 (true flanks ~35 deg)
    sc = T.Scene(PID, fov=float(os.environ.get("OH_FOV", 26.0)), exag=float(os.environ.get("OH_EXAG", 1.05)),
                 summit_x=0.62, summit_y=0.27, dmax_km=60, d0=12.0)
    sc.data_h0 = sc.h0 - T.PEAKS[PID]["eye_lift"]          # trail_export: the data route was cast from here
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which or "noon" in which:
        sc.cast(2560, 1640)
        mo = motion.Motion(PID, "h12.00")
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/{PID}-h12.00-app.png", extras(DAY, mo))
        mo.save(T.OUT, scale_to=(1280, 820))
        if "noon" not in which:
            mo = motion.Motion(PID, "h21.00")
            T.render(sc, EVE, LAND, (1280, 820), 2, f"{T.OUT}/{PID}-h21.00-app.png", extras(EVE, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, EVE, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PID}.png", extras(EVE, motion.Motion(PID, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
