"""Pico de Orizaba (Citlaltepetl, 5,636 m) from Tlachichuca (2,610 m) on the Serdan plain, looking ESE.

Dry season (Nov-Apr, the climbing season): a broad, near-symmetric snow cone with a smooth domed summit, the
Jamapa Glacier cap over the top third ending in ragged tongues between dark andesite ribs, dark pine/fir foothills
to ~4,000 m, Sierra Negra's lower hump to the right (notes). Near: dark grey-brown ploughed volcanic fields and
maize stubble with stooks, maguey hedges and dirt tracks; the edge of Tlachichuca with flat-roofed houses painted
ochre / pink / turquoise / lime with black water tanks, the parish church with twin bell towers and a tiled dome;
tall ragged eucalyptus; a big maguey with its flowering quiote framing the right edge (culture notes [V]).
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import kit, landmarks, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "pico-de-orizaba"
CULTURE = "mexican"
SUN = "right"                 # dry-season morning sun from the east-south-east, a little right of the view axis

FRAME = dict(fov=24.0, exag=1.25, summit_x=0.60, summit_y=0.22, dmax_km=40, d0=0.6)

LAND = dict(
    treeline=4000, forest_slope=60, grass_slope=89, grass_below=0,
    snow=dict(line=4750, amp=140, wavelength_m=700, slope_lo=40, slope_max=70, slope_m_per_deg=30,
              sun_az=110, aspect_m=150, seed=23),
    haze_km=[3.0, 10.0, 20.0], lake_tol=0.5, lake_max_m=1, mode=9, min_area=2400,
    forest_smooth=dict(k=0.09, thr=0.40),
    shade_clean=dict(area=0.006, lit_area=0.002),
    tone_smooth=dict(k=0.03, mats=[T.ROCK]),
)

MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_pine", grass="meadow_dry")


def day_style(tod="noon"):
    pal = P.style_pal(tod, **MATS)
    if tod == "noon":
        pal["rock"] = P.ramp("#5e6276", 3, 0.13, 0.08)        # blue-grey andesite seen through dry-season haze
        pal["forest"] = P.ramp("#2c4a3a", 3, 0.09, 0.12)      # Hartweg pine / oyamel foothills
        pal["grass"] = P.ramp("#8a7a5a", 3, 0.10, 0.10)       # dry plain: stubble and soil
    return dict(
        sun_az=245, sun_alt=44, tone_edges=[0.50, 0.80],
        sky_grad=[(234, 232, 222), (180, 206, 230), (96, 150, 212), (46, 96, 180)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(234, 232, 222)] * 8, haze=(184, 196, 214), haze_amt=[0.0, 0.16, 0.30, 0.44], snow_haze=0.05,
        pal=pal, water=(60, 120, 140), water_mix=0.4, water_dark=0.94, ripple=(240, 240, 230), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, sun_az=158, stars=True, moon=(0.0, 22.0, 11.0), moon_xy=(0.86, 0.13)), moon_light=False,
                  tod="night")   # night keeps the c4 first light (az 158): more moonlit snow on the right flank

INK = {
    "noon": dict(soil=[(74, 62, 54), (96, 82, 70), (122, 106, 88)], stub=(176, 156, 106), stook=[(196, 170, 104), (150, 126, 74)],
                 track=(168, 148, 118), mag=[(66, 104, 88), (96, 140, 116), (136, 172, 140)], quiote=(120, 98, 62),
                 flower=(236, 196, 60), euc=[(70, 92, 80), (104, 128, 108), (142, 160, 132)], bark=(208, 200, 180),
                 walls=[(214, 160, 70), (228, 140, 150), (70, 170, 168), (176, 196, 80), (200, 196, 188)],
                 wall_shade=0.72, tank=(30, 30, 34), roof=(150, 140, 130), win=(60, 56, 70),
                 church=[(232, 214, 180), (186, 166, 136)], dome=[(70, 120, 170), (230, 200, 80)],
                 truck=(214, 60, 46), coat=[(200, 60, 50), (40, 90, 160)], skin=(170, 120, 90), burro=(120, 110, 104)),
    "night": dict(soil=[(18, 18, 36), (26, 26, 48), (36, 36, 62)], stub=(52, 52, 80), stook=[(60, 58, 88), (40, 40, 66)],
                  track=(50, 50, 80), mag=[(18, 26, 44), (28, 38, 60), (40, 52, 78)], quiote=(30, 30, 50),
                  flower=(80, 76, 90), euc=[(16, 20, 38), (24, 30, 50), (34, 40, 64)], bark=(70, 70, 100),
                  walls=[(70, 62, 92), (78, 62, 96), (52, 70, 100), (64, 72, 90), (74, 74, 104)],
                  wall_shade=0.7, tank=(14, 14, 26), roof=(50, 50, 76), win=tuple(night.WINDOW),
                  church=[(96, 92, 128), (66, 64, 98)], dome=[(40, 52, 90), (90, 84, 90)],
                  truck=(60, 40, 60), coat=[(50, 40, 70), (30, 40, 70)], skin=(70, 60, 80), burro=(40, 40, 60)),
}


def plain_top(W, H, u):
    def top(x):
        return H * 0.745 + 3 * u * np.sin(x / W * 9.0) + 2 * u * np.sin(x / W * 31.0)
    return top


def maguey(dr, x, yb, h, ink, quiote=False, s=1.0):
    """Agave salmiana: a broad rosette of thick pointed leaves, lit on the sun (right) side; optional 6-8 m
    flowering quiote with yellow flower clusters on side branches."""
    if quiote:
        qh = h * 3.2
        dr.polygon([(x - h * 0.05, yb - h * 0.4), (x + h * 0.05, yb - h * 0.4), (x + h * 0.03, yb - qh),
                    (x - h * 0.01, yb - qh)], fill=ink["quiote"])
        for k in range(7):
            t = 0.45 + 0.08 * k
            by = yb - qh * t
            L = h * (0.32 - 0.03 * k)
            for sgn in (-1, 1):
                ex = x + sgn * L
                dr.line([(x, by), (ex, by - L * 0.3)], fill=ink["quiote"], width=max(2, int(h * 0.025)))
                r = h * (0.05 - 0.003 * k)
                dr.ellipse([ex - r, by - L * 0.3 - r * 0.9, ex + r, by - L * 0.3 + r * 0.5], fill=ink["flower"])
    for a in (-74, -54, -34, -14, 4, 22, 40, 58, 76):
        r = math.radians(a)
        L = h * (0.72 + 0.28 * math.cos(r))
        tip = (x + L * math.sin(r), yb - L * math.cos(r))
        w = h * 0.12
        nx, ny = math.cos(r) * w, math.sin(r) * w
        col = ink["mag"][2] if a > 0 else ink["mag"][1]
        if abs(a) > 60:
            col = ink["mag"][0]
        dr.polygon([(x - nx, yb - ny), (x + nx, yb + ny), tip], fill=col)


def eucalyptus(dr, x, yb, h, ink, rng):
    """Tall, narrow, ragged eucalyptus: pale trunk, hanging grey-green leaf clumps, lit on the right."""
    dr.polygon([(x - h * 0.025, yb), (x + h * 0.025, yb), (x + h * 0.012, yb - h * 0.8), (x - h * 0.01, yb - h * 0.8)],
               fill=ink["bark"])
    for k in range(7):
        cy = yb - h * (0.35 + 0.09 * k)
        cx = x + rng.uniform(-0.08, 0.08) * h
        rw = h * (0.16 - 0.012 * k) * rng.uniform(0.8, 1.15)
        rh = h * 0.10
        dr.ellipse([cx - rw, cy - rh, cx + rw, cy + rh * 1.2], fill=ink["euc"][0])
        dr.ellipse([cx - rw * 0.1, cy - rh * 0.9, cx + rw, cy + rh * 0.8], fill=ink["euc"][1])
        if k % 2 == 0:
            dr.ellipse([cx + rw * 0.3, cy - rh * 0.8, cx + rw * 0.9, cy + rh * 0.2], fill=ink["euc"][2])


def flat_house(dr, x, yb, w, h, wall, ink, lit_list, night_=False, tank=True, rebar=False):
    """Flat-roofed block/adobe house: lit front, shaded side (sun right -> shade on the left), parapet, black
    Rotoplas tank, small windows; lit windows at night."""
    sh = tuple(int(c * ink["wall_shade"]) for c in wall)
    side = w * 0.28
    dr.polygon([(x - w / 2 - side, yb), (x - w / 2 - side, yb - h * 0.92), (x - w / 2, yb - h), (x - w / 2, yb)], fill=sh)
    dr.rectangle([x - w / 2, yb - h, x + w / 2, yb], fill=wall)
    dr.rectangle([x - w / 2 - side, yb - h - max(2, h * 0.06), x + w / 2, yb - h], fill=ink["roof"])
    if tank:
        tw = max(4, w * 0.18)
        dr.rectangle([x + w * 0.12, yb - h - tw * 1.1, x + w * 0.12 + tw, yb - h], fill=ink["tank"])
    if rebar:
        for k in range(3):
            rx = x - w / 2 + w * (0.15 + 0.3 * k)
            dr.line([(rx, yb - h), (rx, yb - h - h * 0.25)], fill=ink["tank"], width=2)
    nwin = max(1, int(w / max(8, h * 0.45)))
    for k in range(nwin):
        wx = x - w / 2 + w * (k + 0.5) / nwin
        r = [wx - w * 0.06, yb - h * 0.62, wx + w * 0.06, yb - h * 0.36]
        dr.rectangle(r, fill=ink["win"])
        if night_:
            lit_list.append(r)


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    ink = INK["night" if is_night else "noon"]

    def f(img, sc, lab, ss):
        W, H = img.size
        u = W / 1280.0
        rng = np.random.default_rng(5)
        if is_night:
            from scipy import ndimage as ndi
            from PIL import Image as _I
            arr = np.asarray(img).copy()
            landm = lab < T.SKY0
            for ch in range(3):
                med = ndi.median_filter(arr[..., ch], size=5)
                arr[..., ch][landm] = med[landm]
            img = _I.fromarray(arr)
        top = plain_top(W, H, u)
        # (a) a late-morning cumulus building on the right shoulder (drift)
        land = lab < T.SKY0
        sk = np.argmax(land, axis=0)
        if False and not is_night:       # dropped: a lone cumulus over the foothills read as a floating puff
            lay = mo.layer(img)
            sky.cloud_belt(lay, 0.80 * W, W + 80 * u, float(sk[int(0.9 * W)]) + 10 * u, 26,
                           [(206, 212, 222), (228, 232, 238), (246, 246, 248)], SUN, seed=6, lobe=26)
            img = mo.mark("cumulus", lay, img, dict(kind="drift", period_s=150, path=dict(dx=-0.03)), depth="sky")
        dr = ImageDraw.Draw(img)
        # (b) the near plain: dark ploughed fields in perspective strips, stubble, a dirt track toward the volcano
        xs = np.linspace(-10 * u, W + 10 * u, 160)
        y0 = np.array([top(x) for x in xs])
        dr.polygon(list(zip(xs, y0)) + [(W, H), (0, H)], fill=ink["soil"][1])
        vx, vy = 0.60 * W, top(0.6 * W) - 30 * u
        # plots: three depth bands, each with its own irregular field bounds (a patchwork, not one runway of
        # strips running to a single vanishing point), lanes along the band edges
        rng3 = np.random.default_rng(31)
        ya = top(0) + 4 * u
        cols = [ink["soil"][0], ink["soil"][2], ink["stub"], ink["soil"][1], ink["soil"][0], ink["stub"], ink["soil"][2]]
        bands_y = [ya, ya + 0.20 * (H - ya), ya + 0.50 * (H - ya), H + 40 * u]
        for bi in range(3):
            y_a, y_b = bands_y[bi], bands_y[bi + 1]
            bounds = [-4.0]
            while bounds[-1] < 4.0:
                bounds.append(bounds[-1] + rng3.uniform(0.25, 0.9) * (1.0 + 0.5 * bi))
            for i in range(len(bounds) - 1):
                a, b = bounds[i], bounds[i + 1]
                pts = [(vx + a * (y_a - vy), y_a), (vx + b * (y_a - vy), y_a), (vx + b * (y_b - vy), y_b),
                       (vx + a * (y_b - vy), y_b)]
                col = cols[(i + 2 * bi) % len(cols)]
                dr.polygon(pts, fill=col)
                if col == ink["stub"] and not is_night:                 # maize stooks on the stubble field
                    for j in range(3):
                        yy = y_a + (min(y_b, H) - y_a) * (0.25 + 0.3 * j)
                        k = a + (b - a) * rng.uniform(0.25, 0.75)
                        sxx = vx + k * (yy - vy)
                        hh = (yy - vy) * 0.11
                        dr.polygon([(sxx - hh * 0.35, yy), (sxx, yy - hh), (sxx + hh * 0.35, yy)], fill=ink["stook"][1])
                        dr.polygon([(sxx, yy - hh), (sxx + hh * 0.35, yy), (sxx + hh * 0.05, yy)], fill=ink["stook"][0])
            if bi > 0:                   # lanes: gently curving, not ruler lines
                lx = np.linspace(-10 * u, W + 10 * u, 40)
                ly = y_a + 4 * u * np.sin(lx / W * 2.4 + 1.7 * bi) + (lx - vx) * 0.012 * (1 if bi == 1 else -1)
                lw = 1.2 * u * (1 + bi)
                dr.polygon(list(zip(lx, ly - lw)) + list(zip(lx[::-1], ly[::-1] + lw)), fill=ink["track"])
        # dirt track
        dr.polygon([(vx - 2 * u, top(vx) + 2 * u), (vx + 2 * u, top(vx) + 2 * u), (vx + 0.20 * (H - vy) + 60 * u, H),
                    (vx + 0.05 * (H - vy) - 10 * u, H)], fill=ink["track"])
        # maguey hedges along two field bounds
        for kb in (-1.4, 1.1):
            for j in range(9):
                t = j / 8.0
                yy = top(0) + 10 * u + (H - top(0)) * t ** 1.4
                xx = vx + kb * (yy - vy)
                if -20 * u < xx < W + 20 * u:
                    maguey(dr, xx, yy, (yy - vy) * 0.07, ink)
        # (c) Tlachichuca's edge on the plain line, left of the cone: painted houses grown along a lane, church
        lit = []
        base = top(0.30 * W)
        rng2 = np.random.default_rng(12)
        for k in range(14):
            hx = (0.06 + 0.42 * rng2.random()) * W
            if 0.25 * W < hx < 0.36 * W:
                continue
            hw = rng2.uniform(18, 34) * u
            hh = hw * rng2.uniform(0.5, 0.85)
            flat_house(dr, hx, top(hx) + rng2.uniform(0, 6) * u, hw, hh, ink["walls"][k % 5], ink, lit, is_night,
                       tank=rng2.random() < 0.7, rebar=rng2.random() < 0.3)
        ci = dict(P.culture_inks(CULTURE, tod))
        if not is_night:
            ci["wall"] = list(ink["church"]) + [ink["church"][1]]
        lit += landmarks.twin_church(img, 0.305 * W, base + 2 * u, 70 * u, ci, sun=SUN, night=is_night, dome=True) or []
        dr = ImageDraw.Draw(img)
        for (ex, eh) in [(0.04, 190), (0.20, 150), (0.40, 170), (0.47, 120), (0.75, 140)]:
            eucalyptus(dr, ex * W, top(ex * W) + 6 * u, eh * u, ink, rng)
        # (d) the framing maguey with its quiote at the right edge, nopal and a burro on the track
        maguey(dr, 0.93 * W, H - 18 * u, 120 * u, ink, quiote=True)
        maguey(dr, 0.80 * W, H - 4 * u, 70 * u, ink)
        if not is_night:
            life.person(img, 0.66 * W, H * 0.90, 30 * u, ink["coat"][0], skin=ink["skin"], face=1)
            dr = ImageDraw.Draw(img)
            bx, byy, bh = 0.70 * W, H * 0.90, 26 * u                      # burro
            dr.ellipse([bx - bh * 0.6, byy - bh * 0.85, bx + bh * 0.6, byy - bh * 0.4], fill=ink["burro"])
            for lx in (-0.4, -0.25, 0.25, 0.4):
                dr.rectangle([bx + lx * bh - 2 * u, byy - bh * 0.5, bx + lx * bh + 1 * u, byy], fill=ink["burro"])
            dr.polygon([(bx + bh * 0.5, byy - bh * 0.75), (bx + bh * 0.85, byy - bh * 1.05), (bx + bh * 0.95, byy - bh * 0.9),
                        (bx + bh * 0.62, byy - bh * 0.5)], fill=ink["burro"])
            dr.polygon([(bx + bh * 0.78, byy - bh * 1.0), (bx + bh * 0.8, byy - bh * 1.35), (bx + bh * 0.86, byy - bh * 1.02)],
                       fill=ink["burro"])
            lay = mo.layer(img)
            for (bx_, by_, sp) in [(0.24, 0.20, 14), (0.28, 0.23, 11)]:
                life.bird(lay, bx_ * W, by_ * H, sp * u, (40, 40, 46))
            img = mo.mark("zopilotes", lay, img, dict(kind="cross", period_s=20, path=dict(dx=0.25)), depth="sky")
        else:
            lay = mo.layer(img)
            d = ImageDraw.Draw(lay)
            for r in lit:
                d.rectangle(r, fill=tuple(night.WINDOW) + (255,))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=5), depth="near")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "noon" in which:
        shots = shots[:1]
        which = which + ["app"]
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
