"""Nevado de Toluca (Xinantecatl) from the Cerro del Calvario, Metepec, as a terrain screen print (tlib, STYLE.md).

references/nevado-de-toluca/notes.md + ref-1..6, references/_culture/notes.md (Metepec): a long, low massif ~8x wider
than tall in the view, a short jagged crater crown (Pico del Fraile, El Aguila) dusted with winter snow, a dark
ragged pine/fir belt up to ~4000 m, tawny zacatonal and grey scree above; 12 km of flat Toluca valley (beige dry-season
maize stubble, eucalyptus rows); Metepec below as a carpet of flat-roofed painted concrete houses (ochre, terracotta,
pink, cream, blue, unfinished grey) shrinking toward the volcano, the San Juan Bautista convent's twin towers and
tiled dome; on the Calvario hill itself: dry grass, maguey (the Cerro de los Magueyes), nopal, Mexican cypress.
Night: the valley as a sea of orange/white street lights to the volcano's foot under a dark moonlit massif.

Motion (tlib.motion): black vultures circle-cross (day), wisps drift over the crown (day), valley lights twinkle
(night).
Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python nevado_de_toluca.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, grain, kit, landmarks, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "nevado-de-toluca"
CULTURE = "mexican"
SUN = "left"                   # December noon: sun due south, high, left of the SW view axis

FRAME = dict(fov=float(os.environ.get("NT_FOV", 30.0)), exag=float(os.environ.get("NT_EXAG", 1.45)),
             summit_x=0.60, summit_y=float(os.environ.get("NT_SY", 0.40)), dmax_km=45, d0=1.2)

LAND = dict(
    treeline=3950, forest_slope=40, grass_slope=9.0, grass_below=2860,
    snow=dict(line=4470, amp=150, wavelength_m=260, slope_lo=26, slope_max=46, slope_m_per_deg=28,
              sun_az=180, aspect_m=160, seed=7),
    haze_km=[3.0, 10.0, 20.0], mode=9, min_area=700,
    forest_smooth=dict(k=0.05, thr=0.5),
    tone_smooth=dict(k=0.05, mats=[T.FOREST, T.ROCK]),
    shade_clean=dict(area=0.006, lit_area=0.002),
)
MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_pine", grass="moor")


def day_style(tod="noon"):
    return dict(
        sun_az=165, sun_alt=48, tone_edges=[0.55, 0.84],
        sky_grad=[(222, 226, 220), (170, 204, 232), (92, 150, 214), (44, 98, 190)], sky_stops=[0, 0.10, 0.42, 1],
        sky=[(222, 226, 220)] * 8, haze=(170, 186, 208), haze_amt=[0.0, 0.22, 0.4, 0.55], snow_haze=0.15,
        pal=P.style_pal(tod, **MATS),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230), tod=tod,
    )


DAY = day_style("noon")
LAND_NIGHT = dict(LAND, flat_tone={T.FOREST: 1, T.GRASS: 1})
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=60, moon=(0.0, 20.0, 10.0), moon_xy=(0.84, 0.14)),
                  moon_light=False, tod="night")

# Metepec wall colours (painted concrete): ochre, terracotta, pink, cream, blue, unfinished grey
WALLS = ["#d8b070", "#c07c5c", "#c98e94"]
JACARANDA = [(96, 70, 128), (132, 100, 170), (168, 136, 204)]
EUCALYPT = [(52, 74, 70), (78, 104, 94), (112, 136, 118)]
ASH = [(52, 78, 44), (80, 110, 62), (116, 142, 82)]
CYPRESS = [(30, 50, 40), (46, 70, 54), (66, 92, 70)]
MAGUEY = [(70, 104, 100), (104, 140, 128), (150, 180, 164)]
DRYGRASS = [(150, 120, 72), (186, 156, 96), (214, 188, 128)]


def nightify(c):
    return P.mix((int(c[0] * 0.30), int(c[1] * 0.30), int(c[2] * 0.42) + 18), (40, 40, 92), 0.35)


def px_m(sc, d):
    return math.degrees(1.0 / d) * sc.ppy


def row_at(dist, land, d):
    """Per column: the first land row (from the top) nearer than d (the valley floor row at distance d)."""
    m = land & (dist < d)
    has = m.any(axis=0)
    y = np.argmax(m, axis=0).astype(float)
    y[~has] = np.nan
    return y


def maguey(dr, x, yb, h, ramp, s):
    """Agave salmiana rosette: broad pointed leaves fanning up and out, lit on the sun side."""
    for i, a in enumerate((-70, -48, -26, -8, 10, 30, 52, 72)):
        r = math.radians(a)
        L = h * (0.75 + 0.25 * math.cos(r))
        tip = (x + L * math.sin(r), yb - L * math.cos(r))
        w = h * 0.11
        nx, ny = math.cos(r) * w, math.sin(r) * w
        col = ramp[2] if a < 0 else ramp[1]
        if abs(a) > 60:
            col = ramp[0]
        dr.polygon([(x - nx, yb - ny), (x + nx, yb + ny), tip], fill=col)


def nopal(dr, x, yb, h, ramp):
    pads = [(0, 0.0, 0.42), (-0.22, 0.38, 0.34), (0.2, 0.42, 0.3), (0.02, 0.72, 0.26)]
    for dx, dy, r in pads:
        cx, cy = x + dx * h, yb - dy * h - r * h * 0.9
        dr.ellipse([cx - r * h * 0.55, cy - r * h * 0.9, cx + r * h * 0.55, cy + r * h * 0.9], fill=ramp[1])
        dr.ellipse([cx - r * h * 0.55, cy - r * h * 0.9, cx, cy + r * h * 0.6], fill=ramp[2])


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"
    inks0 = P.culture_inks(CULTURE, tod)

    def wall_inks(hexc):
        w = P.ramp(hexc, 3, 0.12, 0.08)
        if nt:
            w = [nightify(c) for c in w]
        d = dict(inks0)
        d["wall"] = w
        return d

    def tr(r):
        return [nightify(c) for c in r] if nt else r

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        rng = np.random.default_rng(5)
        dr = ImageDraw.Draw(img)
        land = (lab < T.SKY0) & (lab != T.WATER_L)
        dist = np.nan_to_num(sc.dist, nan=1e9)
        hh = np.nan_to_num(sc.h, nan=1e9)
        lit = []
        # (a0) the valley floor as a patchwork of dry-season fields (maize stubble, fodder, ploughed earth, a
        # little green oats) in ~150 m plots, hazed with distance (no flat empty plain)
        fz = land & (hh < 2860) & (np.nan_to_num(sc.slope, nan=90) < 9) & (dist > 2500) & (dist < 18000)
        if fz.any():
            fy, fx = np.nonzero(fz)
            ring = np.floor(np.log(dist[fz]) / 0.075).astype(np.int64)           # distance rings ~7.5 % deep
            lane_w = W * 0.05 * (1.0 + 0.6 * np.sin(ring * 1.7))                  # plot width varies by ring
            lane = np.floor((fx + ring * 97.0) / lane_w).astype(np.int64)
            k = ((lane * 73856093) ^ (ring * 19349663)) % 7
            tones = np.array(tr([(196, 170, 118), (170, 148, 100), (204, 184, 136), (136, 132, 86),
                                 (196, 170, 118), (170, 148, 100), (204, 184, 136)]), np.float32)
            hz = np.clip((dist[fz] - 2500) / 15000, 0, 1)[:, None] * 0.55
            if nt:
                tones = np.clip(tones * 1.7, 0, 255)                  # moonlit dry fields: a lighter land step
            hcol = np.array(tr([style["haze"]])[0], np.float32)
            arr = np.asarray(img).copy()
            arr[fz] = (tones[k] * (1 - hz) + hcol * hz).astype(np.uint8)
            from PIL import Image
            img = Image.fromarray(arr)
            dr = ImageDraw.Draw(img)
        # (a) day: thin wisps over the crown, drifting (own layer)
        if not nt:
            lay = mo.layer(img)
            sky.wisps(lay, int(0.62 * W), int(0.98 * W), int(0.17 * H), [(214, 226, 238), (240, 244, 248)], n=2,
                      seed=4, sun=SUN)
            img = mo.mark("wisps", lay, img, dict(kind="drift", period_s=90, path=dict(dx=0.04)), depth="sky")
            dr = ImageDraw.Draw(img)
        # (b) valley floor 3.5-12 km: eucalyptus rows along the roads (middle band: stands, no single trees)
        for k, d in enumerate((7800.0, 5200.0)):
            yr = row_at(dist, land & (hh < 2750), d)
            th = 40.0 * px_m(sc, d) * 0.9
            if th < 3 * s:
                th = 3 * s
            x = rng.uniform(0, 60) * s
            while x < W:
                run = rng.uniform(40, 160) * s
                xe = min(W, x + run)
                for xx in np.cumsum(np.full(60, 1.0) * max(2 * s, th * 0.3) * rng.uniform(0.6, 2.4, 60)) + x:
                    if xx >= xe:
                        break
                    yy = yr[int(min(W - 1, xx))]
                    if not np.isnan(yy):
                        forests.tree(dr, xx, yy + 1, th * rng.uniform(0.8, 1.1), "cypress", tr(EUCALYPT), sun=SUN,
                                     rng=rng, s=s)
                x = xe + rng.uniform(200, 520) * s
        # (c) Metepec: rows of flat-roofed painted blocks, far -> near, shrinking toward the volcano
        y_far = np.nanmedian(row_at(dist, land & (hh < 2750), 3600.0))
        y = float(y_far)
        church_done = False
        while y < H * 0.96:
            row_land = land[int(min(H - 1, y))]
            dd_row = dist[int(min(H - 1, y))][row_land]
            d = float(np.median(dd_row)) if len(dd_row) else 1300.0
            if d < 900:
                break                                          # the Calvario's own slope: the foot knoll below
            hpx = max(3 * s, 6.0 * px_m(sc, d) * 1.35)
            if os.environ.get("NT_DEBUG"):
                print("row", round(y), round(d), round(hpx, 1), "ppy", round(sc.ppy, 1), "H", H)
            x = -rng.uniform(0, 40) * s
            while x < W:
                seg = rng.uniform(120, 320) * s
                if rng.random() < 0.10:                         # a plaza / yard gap with trees
                    for xx in np.arange(x + 6 * s, x + seg - 6 * s, max(4 * s, hpx * 0.9)):
                        th = hpx * rng.uniform(1.4, 2.1)
                        sp, rp = (("broadleaf", JACARANDA) if rng.random() < 0.3 else ("broadleaf", EUCALYPT))
                        if rng.random() < 0.25:
                            sp, rp, th = "cypress", EUCALYPT, hpx * 3.0
                        forests.tree(dr, xx, y + 1, th, sp, tr(rp), sun=SUN, rng=rng, s=s)
                else:
                    lit += kit.town_band(img, x, x + seg, lambda _x, _y=y: _y, hpx,
                                         wall_inks(WALLS[int(rng.integers(len(WALLS)))]), sun=SUN, night=nt and y < 0.84 * H,
                                         lit=0.7,
                                         seed=int(rng.integers(1 << 30)), roofs=False,
                                         blocks=(max(5, hpx / s * 1.2), max(9, hpx / s * 2.6)))
                    # black rooftop water tanks on the nearer rows
                    if hpx >= 13 * s:
                        for xx in np.arange(x + rng.uniform(4, 14) * s, x + seg, rng.uniform(14, 26) * s):
                            tw = max(3 * s, hpx * 0.22)
                            top = y - hpx * rng.uniform(0.62, 1.0)
                            dr.rectangle([xx, top - tw * 0.9, xx + tw, top], fill=(26, 26, 30) if not nt else (14, 14, 30))
                x += seg
            # the San Juan Bautista convent: twin towers + tiled dome, once, at ~2 km
            if not church_done and d < 2700:
                ch = 28.0 * px_m(sc, d) * 1.35
                ci = wall_inks("#d8a850")
                ci["roof"] = [c for c in P.ramp("#c0603c", 3, 0.10, 0.10)] if not nt else [nightify(c) for c in P.ramp("#c0603c", 3, 0.1, 0.1)]
                lit += landmarks.twin_church(img, 0.33 * W, y, ch, ci, sun=SUN, night=nt, dome=True) or []
                church_done = True
            dr = ImageDraw.Draw(img)
            y += max(3 * s, hpx * 0.72)
        # (c2) no 1-px slivers between overlapping town rows: a pixel run 1 app px tall whose rows above and
        # below agree takes that colour (canvas offsets of 2 = 1 app px)
        arr = np.asarray(img).copy()
        y0b, y1b = int(max(2, y_far - 40 * s)), H - 3
        for _ in range(2):
            up = arr[y0b - 2:y1b - 2].astype(np.int16)
            dn = arr[y0b + 2:y1b + 2].astype(np.int16)
            me = arr[y0b:y1b].astype(np.int16)
            m = (np.abs(up - dn).sum(-1) < 12) & (np.abs(me - up).sum(-1) > 24)
            sub = arr[y0b:y1b]
            sub[m] = arr[y0b - 2:y1b - 2][m]
        from PIL import Image
        img = Image.fromarray(arr)
        dr = ImageDraw.Draw(img)
        # (d) the Calvario hill's own slope across the foot: dry grass, magueys, nopal, two cypresses (calm foot)
        xs = np.linspace(0, W, 64)
        top = H * (0.915 - 0.05 * np.clip((xs / W - 0.55) / 0.45, 0, 1) ** 1.3) + 4 * s * np.sin(xs / W * 9)
        gr = tr(DRYGRASS)
        dr.polygon([(0, H)] + list(zip(xs, top)) + [(W, H)], fill=gr[1])
        dr.polygon([(0, H)] + list(zip(xs, top + 10 * s)) + [(W, H)], fill=gr[0])
        ground = lambda x: float(np.interp(x, xs, top))          # noqa: E731
        for fx, hm in ((0.64, 34), (0.70, 26), (0.78, 40), (0.86, 30), (0.93, 46), (0.12, 24), (0.30, 20)):
            x = fx * W
            maguey(dr, x, ground(x) + 6 * s, hm * s, tr(MAGUEY), s)
        nopal(dr, 0.74 * W, ground(0.74 * W) + 5 * s, 34 * s, tr(MAGUEY))
        for fx, hm in ((0.965, 190), (0.995, 150)):
            forests.tree(dr, fx * W, ground(fx * W) + 8 * s, hm * s, "cypress", tr(CYPRESS), sun=SUN, rng=rng, s=s)
        # (e) life: black vultures circling (day); night: valley lights to the volcano's foot
        if not nt:
            lay = mo.layer(img)
            for bx, by, bs in ((0.80, 0.22, 26), (0.86, 0.17, 20), (0.74, 0.12, 16)):
                life.bird(lay, bx * W, by * H, bs * s, (34, 30, 34))
            img = mo.mark("vultures", lay, img, dict(kind="cross", period_s=36, path=[[0.72, 0.2], [0.96, 0.14]]),
                          depth="sky")
        else:
            night.glows(img, lit)
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            lr = np.random.default_rng(23)
            for d in np.geomspace(3800, 12500, 11):
                yr = row_at(dist, land & (hh < 2800), d)
                x = lr.uniform(0, 10) * s
                while x < W:
                    yy = yr[int(min(W - 1, x))]
                    if not np.isnan(yy) and lr.random() < 0.45:
                        c = (255, 190, 104) if lr.random() < 0.7 else (246, 238, 214)
                        yj = yy + lr.integers(0, 3) * s
                        ld.rectangle([x, yj, x + 2 * s, yj + 2 * s - 1], fill=c + (255,))
                    x += lr.uniform(4, 12) * s * (1 + d / 8000)
            img = mo.mark("valley-lights", lay, img, dict(kind="twinkle", period_s=3.6), depth="land")
        return img
    return f


def scene():
    # poster licence: the eye ~35 m above the Calvario's top (its chapel terrace / a rooftop) so the valley floor
    # and Metepec show over the hill's own crown, like ref-3; data_h0 keeps the data eye for trail_export
    lift = float(os.environ.get("NT_LIFT", 35.0))
    T.PEAKS[PEAK]["eye_lift"] = lift
    sc = T.Scene(PEAK, **FRAME)
    sc.data_h0 = sc.h0 - lift
    return sc


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY, LAND), ("h21.00", NIGHT, LAND_NIGHT)]
    if "noon" in which:
        shots, which = shots[:1], which + ["app"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st, land in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, land, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            if mo.items:
                mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
