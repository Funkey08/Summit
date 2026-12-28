"""Victoria Peak from the Avenue of Stars (Tsim Sha Tsui) across Victoria Harbour, on the tlib library (STYLE.md).

references/victoria-peak/notes.md + ref-1..6: a rounded multi-humped green ridge (~552 m, masts on the summit, the
wok-shaped Peak Tower on Victoria Gap to its left) behind the densest skyline in the world, sized against each
other from the real heights and distances: Two IFC (412 m at 1.85 km) rising ABOVE the ridge, the Bank of China
(367 m to the masts at 2.0 km) and The Center (346 m at 2.3 km) about as high as the Peak; Mid-Levels white
residential slabs climbing the slope to half its height; teal choppy harbour with Star Ferries (green and white),
a red-sailed junk and sampans; the promenade deck with its railing in front. Taste: "the Victoria Peak and
Diamond Head skylines were the ideal (flat facades, few colours, one calm band)".

Motion (tlib.motion, <peak>-<hour>-motion.json): Star Ferry cross, junk cross, Peak Tram cross, black kites
cross, water shimmer, windows twinkle (night).

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python victoria_peak.py [app] [wall]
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
from tlib import life, motion, night, palettes as P, water  # noqa: E402

PEAK = "victoria-peak"
SUN = "left"                   # November noon: the sun in the south, left of the view (az 235)
FRAME = dict(fov=36.0, exag=1.6, summit_x=0.60, summit_y=0.23, dmax_km=20, d0=40.0)
# cycle 2 (lead: "the towers wall off the Peak"): the Peak is the hero, exaggerated 1.55x, and the city is ONE calm
# band of flat facades drawn at CITY of its true angular height (poster licence), no day windows (taste: "flat
# facades, no visible windows by day, few colours, one calm band").
CITY = 0.30

LAND = dict(
    treeline=2000, forest_slope=80, grass_slope=0, grass_below=0,
    haze_km=[2.6, 3.6, 8.0], lake_tol=1.5, lake_max_m=6000, mode=9, min_area=900,
    forest_smooth=dict(k=0.03, thr=0.5),
    tone_smooth=dict(k=0.04, mats=[T.FOREST, T.ROCK]),
    refl_k=0.5,
)
MATS = dict(snow="snow", rock="forest_tropical", forest="forest_tropical", grass="forest_tropical")
# night: the wooded ridge as one calm ink per haze step (voted light/shade left dark blotches under the moon)
LAND_NIGHT = dict(LAND, flat_tone={T.FOREST: 1, T.ROCK: 1})


def day_style(tod="noon"):
    return dict(
        sun_az=150, sun_alt=40, tone_edges=[0.62, 0.86],
        sky_grad=[(226, 230, 222), (190, 212, 226), (128, 170, 212), (86, 132, 196)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(226, 230, 222)] * 8, haze=(176, 196, 208), haze_amt=[0.0, 0.2, 0.32, 0.5], snow_haze=0.2,
        pal=P.style_pal(tod, **MATS),
        water=P.RAMPS[tod]["water_sea"][1], water_mix=0.86, water_dark=0.95, ripple=(214, 232, 230),
        ripple_every=1e9, tod=tod,      # no 1-px engine ripples; wind lanes drawn in extras
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=60, moon=(0.0, 20.0, 9.0), moon_xy=(0.9, 0.09)),
                  moon_light=False, tod="night", water_mix=0.9)
# cycle 2: a brighter violet sky behind the ridge so the dark Peak reads as a silhouette (the hero at night too)
NIGHT = dict(NIGHT, sky_grad=[(92, 84, 156), (58, 58, 128), (36, 38, 96), (18, 20, 54)], sky_stops=[0, 0.45, 0.8, 1])

# real towers (bearing deg from the viewpoint, distance m, height m, width m, kind) from notes "Real sizes"
LANDMARKS = [
    (221.0, 2000, 315, 52, "boc"), (241.0, 1850, 412, 55, "ifc"), (245.0, 2300, 346, 50, "center"),
    (236.0, 1600, 60, 60, "wheel"), (238.5, 2050, 283, 45, "ck"), (232.5, 1950, 179, 40, "jardine"),
    (225.4, 2150, 260, 45, "glass"), (230.8, 2200, 150, 40, "glass"), (243.0, 2100, 210, 42, "glass"),
    (248.5, 2400, 180, 40, "glass"), (251.0, 2550, 150, 40, "glass"), (224.0, 2300, 200, 40, "glass"),
]
# few inks: one glass ramp and one cream ramp (lit face, shade face); night: one indigo body + one window ink
GLASS = dict(noon=[(176, 192, 208), (176, 192, 208), (130, 148, 170)], night=[(44, 48, 92), (44, 48, 92), (32, 34, 74)])
CREAM = dict(noon=[(234, 230, 218), (234, 230, 218), (192, 192, 192)], night=GLASS["night"])


def to_px(sc, az, d, h):
    x = sc.W / 2 + ((az - sc.az_c + 180) % 360 - 180) * sc.ppx
    y = sc.hy - float(elevation_angle(h, d, sc.h0)) * sc.ppy
    return x, y


def tower(dr, x, yb, w, hpx, body, sun, rows, win, lit=None, rng=None, crown=None):
    """A flat-faced tower in planes: lit face + narrower shade face, window bands, a set-back crown."""
    lw = w * 0.68
    q0 = lambda v: 2.0 * round(v / 2.0)                    # noqa: E731  whole app px (ss 2): no 1-px slivers
    x, w, lw, yb = q0(x), max(6.0, q0(w)), q0(lw), q0(yb)
    lit_c, mid_c, sh_c = body
    if sun == "left":
        dr.rectangle([x, yb - hpx, x + lw - 1, yb], fill=lit_c)
        dr.rectangle([x + lw, yb - hpx, x + w - 1, yb], fill=sh_c)
    else:
        dr.rectangle([x, yb - hpx, x + w - lw - 1, yb], fill=sh_c)
        dr.rectangle([x + w - lw, yb - hpx, x + w - 1, yb], fill=lit_c)
    rects = []
    if rows:
        q = lambda v: 2.0 * round(v / 2.0)                 # noqa: E731  snap to whole app px (ss 2)
        step = max(10.0, q(hpx / rows))
        bh = max(4.0, q(step * 0.4))
        yy = q(yb - hpx + step * 0.6)
        while yy < yb - step * 0.4:
            if lit is not None:
                # night: each floor band in short lit runs (60-80 % of windows)
                xx = q(x + w * 0.08)
                seg = max(12.0, q(w * 0.2))
                while xx < x + w * 0.92 - 4:
                    if rng.random() < lit:
                        r = (xx, yy, q(min(x + w * 0.92, xx + seg - 4)) - 1, yy + bh - 1)
                        dr.rectangle(r, fill=win)
                        rects.append(r)
                    xx += seg
            else:
                pass                                       # day: flat facades, no windows (taste.md)
            yy += step
    if crown:
        cw = w * 0.5
        dr.polygon([(x + (w - cw) / 2, yb - hpx), (x + (w + cw) / 2, yb - hpx), (x + w * 0.56, yb - hpx - crown),
                    (x + w * 0.44, yb - hpx - crown)], fill=mid_c)
    return rects


def boc(dr, x, yb, w, hpx, ink, night_):
    """Bank of China: stacked triangular prisms (the faceted glass X-braced shaft) and two white masts."""
    lit_c, mid_c, sh_c = ink
    dr.rectangle([x, yb - hpx * 0.86, x + w, yb], fill=mid_c)
    dr.polygon([(x, yb - hpx * 0.86), (x + w * 0.5, yb - hpx * 0.86), (x + w * 0.5, yb - hpx)], fill=lit_c)
    dr.polygon([(x + w * 0.5, yb - hpx), (x + w, yb - hpx * 0.70), (x + w, yb - hpx * 0.86),
                (x + w * 0.5, yb - hpx * 0.86)], fill=sh_c)
    edge = (236, 240, 248) if night_ else (206, 214, 224)
    t = max(4.0, w * 0.05)
    for k in range(4):                                  # the X bracing in the faces (white lines at night)
        y0 = yb - hpx * (0.70 - 0.17 * k)
        y1 = yb - hpx * (0.53 - 0.17 * k)
        if y1 > yb:
            break
        dr.line([(x, y0), (x + w, y1)], fill=edge, width=int(t))
        dr.line([(x + w, y0), (x, y1)], fill=edge, width=int(t))
    for mx in (x + w * 0.36, x + w * 0.64):
        dr.line([(mx, yb - hpx * 0.92), (mx, yb - hpx * 1.12)], fill=edge, width=int(t))


def ifc(dr, x, yb, w, hpx, ink, night_):
    """Two IFC: a tall tapering shaft with stepped set-backs and a split crown."""
    lit_c, mid_c, sh_c = ink
    if night_:
        lit_c, mid_c, sh_c = (206, 212, 236), (170, 180, 216), (120, 128, 176)
    for i, (f0, f1, ww) in enumerate([(0, 0.62, 1.0), (0.62, 0.82, 0.86), (0.82, 0.93, 0.72), (0.93, 1.0, 0.56)]):
        a, b = x + w * (1 - ww) / 2, x + w * (1 + ww) / 2
        dr.rectangle([a, yb - hpx * f1, a + (b - a) * 0.62, yb - hpx * f0], fill=lit_c)
        dr.rectangle([a + (b - a) * 0.62, yb - hpx * f1, b, yb - hpx * f0], fill=sh_c)
    for s in (-1, 1):                                   # the crown's open fins
        cx = x + w / 2 + s * w * 0.18
        dr.polygon([(cx - w * 0.05, yb - hpx), (cx + w * 0.05, yb - hpx), (cx + s * w * 0.06, yb - hpx * 1.05)],
                   fill=mid_c)


def wheel(dr, x, yb, w, ink, sun):
    r = w / 2
    cx, cy = x + r, yb - r * 1.1
    t = max(4.0, r * 0.08)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink, width=int(t))
    for k in range(8):
        a = k * math.pi / 8
        dr.line([(cx - r * math.cos(a), cy - r * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))],
                fill=ink, width=max(4, int(t * 0.5)))
    dr.polygon([(cx, cy), (cx - r * 0.5, yb), (cx + r * 0.5, yb)], fill=ink)


def star_ferry(dr, x, yw, L, night_):
    """Star Ferry: low green lower deck, white upper deck with a band of windows, short funnel; double-ended."""
    h = L * 0.2
    green, white, dark = ((34, 110, 78), (236, 238, 230), (30, 40, 44)) if not night_ else \
        ((16, 44, 40), (80, 84, 112), (14, 16, 30))
    dr.polygon([(x, yw - h * 0.45), (x + L, yw - h * 0.45), (x + L * 0.94, yw), (x + L * 0.06, yw)], fill=green)
    dr.rectangle([x + L * 0.1, yw - h * 0.95, x + L * 0.9, yw - h * 0.45], fill=white)
    dr.rectangle([x + L * 0.2, yw - h * 1.2, x + L * 0.8, yw - h * 0.95], fill=green)
    win = night.WINDOW if night_ else dark
    for i in range(9):
        wx = x + L * (0.14 + i * 0.085)
        dr.rectangle([wx, yw - h * 0.82, wx + L * 0.05, yw - h * 0.6], fill=win)
    dr.rectangle([x + L * 0.06, yw, x + L * 0.94, yw + h * 0.22], fill=tuple(int(c * 0.55) for c in green))


def junk(dr, x, yw, L, night_):
    """A red-sailed junk (Aqua Luna): dark wooden hull, three battened red fan sails."""
    hull = (70, 40, 30) if not night_ else (24, 14, 22)
    red = (196, 48, 36) if not night_ else (112, 34, 50)
    batten = (120, 26, 22) if not night_ else (60, 18, 34)
    h = L * 0.14
    dr.polygon([(x - L * 0.05, yw - h * 1.4), (x + L * 1.05, yw - h * 1.6), (x + L * 0.9, yw), (x + L * 0.1, yw)],
               fill=hull)
    for i, (f, sh) in enumerate([(0.2, 0.75), (0.5, 1.0), (0.78, 0.7)]):
        mx = x + L * f
        top = yw - h - L * sh * 0.7
        sw = L * 0.26 * sh
        dr.polygon([(mx, top), (mx + sw * 0.5, top + L * 0.06), (mx + sw * 0.55, yw - h * 1.5),
                    (mx - sw * 0.45, yw - h * 1.5)], fill=red)
        for k in range(1, 5):
            yy = top + (yw - h * 1.5 - top) * k / 5
            dr.line([(mx - sw * 0.42, yy), (mx + sw * 0.52, yy - L * 0.01)], fill=batten, width=max(2, int(L * 0.012)))


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"
    rng = np.random.default_rng(3)

    def f(img, sc, lab, ss):
        W, H = img.size
        dr = ImageDraw.Draw(img)
        wat = lab == T.WATER_L
        shore = np.full(W, H, float)
        has = wat.any(axis=0)
        shore[has] = np.argmax(wat, axis=0)[has]
        wl = float(np.median(shore[has])) if has.any() else H * 0.7
        lights = []
        win_lit = []
        # harbour chop: a few wind lanes of 2-app-px dashes (the engine's 1-px ripples are off), own layer
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        chop = tuple(int(c) for c in P.RAMPS[tod]["water_sea"][2]) + (255,)
        rch = np.random.default_rng(21)
        for lane in range(6):
            yy = 2 * int((wl + (H * 0.9 - wl) * (lane + 0.5) / 6) / 2)
            for _ in range(int(5 + lane * 2)):
                xx = 2 * int(rch.uniform(0, W) / 2)
                ln = 2 * int(W * rch.uniform(0.01, 0.03) * (0.6 + lane * 0.15) / 2)
                if wat[min(H - 1, yy), min(W - 1, xx)]:
                    ld.rectangle([xx, yy, xx + ln - 1, yy + 3], fill=chop)
        img = mo.mark("harbour-chop", lay, img, dict(kind="shimmer", period_s=3), depth="water")
        dr = ImageDraw.Draw(img)
        # --- Mid-Levels: white/cream residential slabs climbing the slope to about half its height ---------
        d = np.nan_to_num(sc.dist, nan=1e9)
        h = np.nan_to_num(sc.h, nan=-1)
        # Mid-Levels grown on tiers: slabs along the contour roads (Robinson ~60 m, Conduit ~110 m, Kotewall ~160 m,
        # Peak-side ~215 m), denser low, thinning up the slope (STYLE 7.2)
        tiers = np.array([60.0, 110.0, 160.0, 215.0])
        near_tier = np.min(np.abs(h[..., None] - tiers), axis=-1) < 14
        okm = (h > 30) & (h < 140) & (d > 2000) & (d < 3600) & near_tier
        okm[:, :int(0.04 * W)] = False
        ys, xs = np.nonzero(okm)
        pw = (1.0 - h[ys, xs] / 300.0) ** 1.5 if len(ys) else None
        sl = rng.choice(len(ys), size=min(30, len(ys)), replace=False, p=pw / pw.sum()) if len(ys) else []
        pts = sorted([(int(xs[i]), int(ys[i]), float(d[ys[i], xs[i]]), float(h[ys[i], xs[i]])) for i in sl],
                     key=lambda t: -t[2])
        if nt:
            # Mid-Levels and Peak lights speckle the dark hill up to the ridge along the roads (ref-6)
            okl = (h > 200) & (h < 540) & (d > 2400) & (d < 4200) & (lab < T.SKY0)
            ly, lx = np.nonzero(okl)
            if len(ly):
                for i in rng.choice(len(ly), size=min(28, len(ly)), replace=False):
                    r = ss * 1.5
                    dr.rectangle([lx[i] - r, ly[i] - r, lx[i] + r, ly[i] + r], fill=night.WINDOW)
        for (x, y, dd, hh) in pts:
            k = math.degrees(1.0 / dd) * sc.ppy
            th = rng.uniform(70, 150) * (1 - hh / 500.0) * CITY * 1.3
            w = rng.uniform(22, 34) * k
            win = night.WINDOW
            hp_ = (wl + 1 - y) + th * k                    # grounded: each slab runs down to the waterfront band
            r = tower(dr, x - w / 2, wl + 1, w, hp_, CREAM["night" if nt else "noon"], SUN, max(2, int(hp_ / k / 12)),
                      win, lit=0.7 if nt else None, rng=rng)
            win_lit += r
        # --- the Peak Tower (wok) on Victoria Gap and masts on the summit -----------------------------------
        gx, gy = to_px(sc, *[float(v) for v in inverse(sc.view["lat"], sc.view["lon"], 22.27145, 114.14956)], 400.0)
        k = math.degrees(1.0 / 3300.0) * sc.ppy * 1.6
        pt_ink = (226, 222, 210) if not nt else (90, 88, 140)
        dr.rectangle([gx - 9 * k, gy - 22 * k, gx + 9 * k, gy + 2 * ss], fill=tuple(int(c * 0.8) for c in pt_ink))
        dr.polygon([(gx - 26 * k, gy - 34 * k), (gx + 26 * k, gy - 34 * k), (gx + 14 * k, gy - 22 * k),
                    (gx - 14 * k, gy - 22 * k)], fill=pt_ink)
        if nt:
            dr.rectangle([gx - 22 * k, gy - 31 * k, gx + 22 * k, gy - 28 * k], fill=night.WINDOW)
        az_s, d_s = sc.az_s, sc.d_s
        sx, sy = to_px(sc, az_s, d_s, sc.summit_h)
        km = math.degrees(1.0 / d_s) * sc.ppy * 1.4
        mast = (70, 74, 84) if not nt else (30, 30, 60)
        for off, mh in ((-6, 40), (8, 55), (22, 32)):
            mx_ = 2 * round((sx + off * km) / 2)
            dr.rectangle([mx_ - 2, sy - mh * km, mx_ + 1, sy + 4 * km], fill=mast)
            if nt:
                dr.ellipse([sx + off * km - 2 * ss, sy - mh * km - 2 * ss, sx + off * km + 2 * ss,
                            sy - mh * km + 2 * ss], fill=(255, 70, 60))
        # --- motion: Peak Tram on its track from Garden Road to Victoria Gap -------------------------------
        bx, by = to_px(sc, *[float(v) for v in inverse(sc.view["lat"], sc.view["lon"], 22.2777, 114.1594)], 60.0)
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        ld.line([(bx, by), (gx, gy)], fill=(60, 50, 50, 255) if not nt else (200, 180, 120, 255), width=4)
        tx, ty = bx + (gx - bx) * 0.55, by + (gy - by) * 0.55
        tl = 16 * ss
        ld.polygon([(tx - tl / 2, ty - tl * 0.25 + 3 * ss), (tx + tl / 2, ty - tl * 0.25 - 3 * ss),
                    (tx + tl / 2, ty + tl * 0.05 - 3 * ss), (tx - tl / 2, ty + tl * 0.05 + 3 * ss)],
                   fill=(176, 36, 40, 255) if not nt else (255, 200, 120, 255))
        img = mo.mark("peak-tram", lay, img, dict(kind="cross", period_s=40, path=[[bx / W, by / H], [gx / W, gy / H]]),
                      depth="hero")
        dr = ImageDraw.Draw(img)
        # --- the waterfront skyline: real heights at real distances, back to front ---------------------------
        ink = GLASS["night" if nt else "noon"]
        for az, dd, hm, wm, kind in sorted(LANDMARKS, key=lambda t: -t[1]):
            x, yb = to_px(sc, az, dd, 2.0)
            yb = max(yb, wl - 1)
            kpx = math.degrees(1.0 / dd) * sc.ppy
            w, hp = wm * kpx, hm * kpx * CITY
            if kind == "boc":
                boc(dr, x - w / 2, yb, w, hp, ink, nt)
            elif kind == "ifc":
                ifc(dr, x - w / 2, yb, w, hp, ink, nt)
            elif kind == "wheel":
                wheel(dr, x - w * 0.35, yb, w * 0.7, (230, 232, 236) if not nt else (240, 200, 120), SUN)
            elif kind == "center":
                body = ink if not nt else ((150, 40, 60), (150, 40, 60), (110, 30, 52))
                win_lit += tower(dr, x - w / 2, yb, w, hp, body, SUN, 8, (255, 120, 120),
                                 lit=0.8 if nt else None, rng=rng, crown=hp * 0.06)
            elif kind == "jardine":
                win_lit += tower(dr, x - w / 2, yb, w, hp, CREAM["night" if nt else "noon"], SUN, 6, night.WINDOW,
                                 lit=0.7 if nt else None, rng=rng)
            else:
                win_lit += tower(dr, x - w / 2, yb, w, hp, ink, SUN, max(3, int(hm * CITY / 14)),
                                 night.WINDOW, lit=0.7 if nt else None, rng=rng, crown=hp * 0.04)
            lights.append((x, yb - hp * 0.5))
        # low waterfront blocks along the island's shore (one calm band, flat facades)
        xs_ = np.arange(0, W, 30 * ss)
        for x in xs_:
            if shore[min(W - 1, int(x))] >= H:
                continue
            hp = rng.uniform(14, 26) * ss
            win_lit += tower(dr, x, wl + 1, 24 * ss, hp, CREAM["night" if nt else "noon"], SUN, 2, night.WINDOW,
                             lit=0.7 if nt else None, rng=rng)
        if nt and win_lit:
            pass
        # --- harbour life: Star Ferries, a junk, sampans ------------------------------------------------------
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        y1 = wl + (H - wl) * 0.34
        star_ferry(ld, W * 0.14, y1, W * 0.11, nt)
        img = mo.mark("star-ferry-1", lay, img, dict(kind="cross", period_s=60, path=[[0.14, y1 / H], [0.5, y1 / H]]),
                      depth="water")
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        y2 = wl + (H - wl) * 0.12
        star_ferry(ld, W * 0.72, y2, W * 0.07, nt)
        img = mo.mark("star-ferry-2", lay, img, dict(kind="cross", period_s=80, path=[[0.72, y2 / H], [0.4, y2 / H]]),
                      depth="water")
        lay = mo.layer(img)
        ld = ImageDraw.Draw(lay)
        y3 = wl + (H - wl) * 0.5
        junk(ld, W * 0.5, y3, W * 0.1, nt)
        img = mo.mark("junk", lay, img, dict(kind="cross", period_s=90, path=[[0.5, y3 / H], [0.85, y3 / H]]),
                      depth="water")
        dr = ImageDraw.Draw(img)
        for (sx_, f_) in ((0.36, 0.22), (0.9, 0.4)):
            life.rowboat(img, W * sx_, wl + (H - wl) * f_, W * 0.022, (40, 40, 46) if not nt else (16, 16, 30),
                         (120, 90, 60) if not nt else (40, 34, 50))
        # night: streaks under the towers on the water
        if nt:
            lay = mo.layer(img)
            water.streaks(lay, wat, lights[:10] + [((a + c) / 2, b) for a, b, c, dd in win_lit[::90]],
                          night.WINDOW, length=0.5)
            # grain: the library's streak dashes are 1 canvas px tall; thicken to 2 app px (no hairlines)
            from PIL import Image as _I
            la_ = np.asarray(lay)
            la_ = np.maximum.reduce([la_, np.roll(la_, 1, 0), np.roll(la_, 2, 0), np.roll(la_, 3, 0)])
            lay = _I.fromarray(la_, "RGBA")
            img = mo.mark("tower-streaks", lay, img, dict(kind="shimmer", period_s=4), depth="water")
            dr = ImageDraw.Draw(img)
        # --- the promenade deck: dark deck band with railing, lamps and visitors (foot stays calm) ---------
        deck_top = H * 0.95
        deck = (64, 62, 66) if not nt else (16, 16, 32)
        dr.rectangle([0, deck_top, W, H], fill=deck)
        rail = (40, 40, 44) if not nt else (10, 10, 24)
        dr.rectangle([0, deck_top - H * 0.03, W, deck_top - H * 0.026], fill=rail)
        for x in np.arange(0, W, W * 0.02):
            dr.rectangle([x, deck_top - H * 0.03, x + 4, deck_top], fill=rail)
        for lx in (0.08, 0.30, 0.86):
            if nt:
                night.lamp(img, lx * W, deck_top, H * 0.075, post=(10, 10, 24))
            else:
                dr.rectangle([lx * W - ss, deck_top - H * 0.12, lx * W + ss, deck_top], fill=rail)
                dr.ellipse([lx * W - 3 * ss, deck_top - H * 0.125, lx * W + 3 * ss, deck_top - H * 0.115], fill=(220, 220, 210))
        coats = [(196, 52, 44), (40, 80, 140), (230, 200, 60), (60, 120, 90), (236, 236, 230)]
        for i, px_ in enumerate((0.18, 0.205, 0.44, 0.62, 0.645, 0.95)):
            c = coats[i % len(coats)] if not nt else (24, 24, 44)
            life.person(img, px_ * W, deck_top + 2 * ss, H * 0.045, c, legs=(40, 40, 50) if not nt else (14, 14, 28))
        # black kites circling over the harbour (cross, out of the title box)
        lay = mo.layer(img)
        if not nt:
            for (bx_, by_, s_) in ((0.78, 0.2, 0.022), (0.84, 0.26, 0.016), (0.72, 0.3, 0.014)):
                life.bird(lay, bx_ * W, by_ * H, s_ * W, (50, 42, 40, 255))
            img = mo.mark("black-kites", lay, img, dict(kind="cross", period_s=30, path=[[0.72, 0.2], [0.9, 0.26]]),
                          depth="sky")
        return img
    return f


def scene():
    T.PEAKS[PEAK]["water"] = dict(T.PEAKS[PEAK].get("water") or {}, probe=(22.2885, 114.1650))
    return T.Scene(PEAK, **FRAME)


def unsliver(path):
    """Grain (STYLE sec. 4): towers drawn back to front leave 1-app-px slivers of a building behind peeking
    between two nearer ones; a pixel that differs from both side neighbours (> 40 luma) while those two agree
    takes their colour. Scene-local post pass on the saved app image."""
    from PIL import Image
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    L = im @ np.array([30, 59, 11]) // 100
    c, lf, rt = L[:, 1:-1], L[:, :-2], L[:, 2:]
    m = (np.abs(c - lf) > 40) & (np.abs(c - rt) > 40) & (np.abs(lf - rt) < 14) & (np.sign(c - lf) == np.sign(c - rt))
    # only vertical runs (>= 4 rows) are slivers; lone dots (stars, lights) stay
    from scipy import ndimage as ndi
    comp, n = ndi.label(m, structure=np.array([[0, 1, 0], [0, 1, 0], [0, 1, 0]]))
    if n:
        sz = np.bincount(comp.ravel())
        m = (sz >= 4)[comp] & m
    out = im.copy()
    ys, xs = np.nonzero(m)
    out[ys, xs + 1] = im[ys, xs]
    Image.fromarray(out.astype(np.uint8)).save(path)
    print(f"    unsliver: {int(m.sum())} px")


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY, LAND), ("h21.00", NIGHT, LAND_NIGHT)]
    if "app" in which or "noon" in which:
        sc.cast(2560, 1640)
        for hour, st, land in shots[:1] if "noon" in which else shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, land, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            unsliver(f"{T.OUT}/{PEAK}-{hour}-app.png")
            mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, NIGHT, LAND_NIGHT, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png",
                 extras(NIGHT, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
