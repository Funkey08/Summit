"""Diamond Head (Le'ahi) from Waikiki Beach as a screen-printed park poster in place colour.

references/diamond-head/notes.md + ref-1..4: a broad tuff ring seen side-on: a near-level rim with the summit at
the seaward (right) end and a long smooth shoulder into the sea; a band of rust tuff cliffs under the rim, green
(wet season, December: ref-2) flanks corrugated by parallel gullies; Kapi'olani Park's palms and banyans as a thin
dark band at its foot; the Kuhio Beach hotel towers on the left, as tall as the cone (Marriott ~95 m at 0.75 km);
the Gold Coast condos under the shoulder on the right; turquoise reef water with white surf lines, outrigger
canoes, surfers and a beach catamaran; coconut palms on pale coral sand.

Layers (motion, for Track M's layered export): every moving thing is drawn by its own function and listed in
MOTION (name -> kind, period, path); still land is the terrain render + `still_*` functions.

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs
     --with pyproj python diamond_head.py [app] [wall] [probe]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import life, motion, palettes as P  # noqa: E402

# ---- named ramps (STYLE.md sec. 2): house ramps, hue-shifted toward the photos by name, shared by land + props
R_NOON = dict(
    tuff=P.ramp("#a2603e", 3, step=0.12, hue=0.10),        # rust rim tuff (rock_sandstone shifted to rust)
    green=P.RAMPS["noon"]["forest_tropical"],               # wet-season kiawe/grass flanks, park, fronds
    reef=P.ramp("#2aa8b6", 3, step=0.10, hue=0.06),         # Waikiki shallows (water_sea shifted to turquoise)
    sand=P.ramp("#e4d2ae", 3, step=0.06, hue=0.06),         # coral sand; also the towers' plaster
    wood=P.ramp("#84684c", 3, step=0.10, hue=0.08),
    cloud=P.RAMPS["noon"]["cloud"],
)
R_NIGHT = dict(
    tuff=P.RAMPS["night"]["rock_sandstone"], green=P.RAMPS["night"]["forest_tropical"],
    reef=P.RAMPS["night"]["water_sea"], sand=P.RAMPS["night"]["lane"], wood=P.RAMPS["night"]["rock_volcanic"],
    cloud=P.RAMPS["night"]["cloud"],
)


def _snap(c):
    """Centre an ink in check.py's 12-level bins (12k+6): an ink sitting on a bin edge splits into two 'inks' under
    the downsample's +-1 ringing and every flat area turns to speckle in the measure (cycle 2 finding)."""
    return tuple(int(min(246, (v // 12) * 12 + 6)) for v in c)


for _R in (R_NOON, R_NIGHT):
    for _k in [k for k in _R if k != "cloud"]:      # clouds are sky, not land inks
        _R[_k] = [_snap(c) for c in _R[_k]]

PID = "diamond-head"

# Motion (STYLE.md sec. 10): every moving thing is drawn into its own RGBA layer in extras_for() and registered
# with tlib.motion.Motion.mark: clouds_trade (drift), windows_night (twinkle), surf_lines (shimmer), canoes
# (cross), surfers (bob), catamaran + palms (sway), iwa birds (cross), street_glow (shimmer), lighthouse (blink).

LAND = dict(
    treeline=0, forest_slope=0,
    grass_slope=40, grass_below=600,                # green tuff flanks; steeper than 40 deg = rust rim cliffs
    grass_rock_below=135,                           # the rust band only under the rim (ref-2), green below
    haze_km=[4.0, 8.0, 14.0], lake_tol=1.5, lake_max_m=12000, mode=7, min_area=500,   # the cone in one haze step
)
LAND = dict(LAND, tone_smooth=dict(k=0.012, mats=[T.ROCK]))
# dusk: the low sun leaves round light/shade blotches on the rim cliffs; vote them into broad faces
LAND_DUSK = dict(LAND, tone_smooth=dict(k=0.05, mats=[T.ROCK]),
                 shade_clean=dict(area=0.01, elong=2.5, lit_area=0.01, mats=[T.ROCK]))

DAY = dict(
    sun_az=195, sun_alt=48, tone_edges=[0.5, 0.82],    # December noon sun from the south: rakes across the flank
    sky=[(236, 240, 232), (214, 232, 236), (186, 220, 236), (160, 206, 234), (136, 190, 230),
         (116, 174, 224), (98, 158, 216), (84, 144, 208)],
    sky_grad=[(238, 240, 228), (196, 226, 236), (128, 190, 230), (78, 142, 210)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(190, 214, 226), haze_amt=[0.0, 0.1, 0.2, 0.4], snow_haze=0.2,
    pal=dict(rock=R_NOON["tuff"], forest=R_NOON["green"], grass=R_NOON["green"]),   # one green ramp for the flanks
    water=R_NOON["reef"][1], water_mix=0.94, water_dark=1.0, ripple=(236, 250, 246), ripple_every=90,
    sand=R_NOON["sand"][2], foam=R_NOON["cloud"][2], wet=R_NOON["sand"][0],
)

NIGHT = dict(
    sun_az=195, sun_alt=40, tone_edges=[0.5, 0.82], moon_light=False,
    stars=True, star=(250, 246, 226), n_stars=60,
    sky=DAY["sky"], haze=(50, 60, 104), haze_amt=[0.0, 0.12, 0.25, 0.4], snow_haze=0.25,
    pal=dict(rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    water_mix=0.9, water_dark=1.0,
    moon=(150.0, 20.0, 11.0), moon_xy=(0.84, 0.13),
    sand=R_NIGHT["sand"][1], foam=R_NIGHT["cloud"][1], wet=R_NIGHT["sand"][0],
)
NIGHT = T.moonlit(NIGHT, pal=dict(rock=R_NIGHT["tuff"], forest=R_NIGHT["green"], grass=R_NIGHT["green"]),
                  water=R_NIGHT["reef"][1], ripple=R_NIGHT["cloud"][1])
NIGHT = dict(NIGHT, moon_path_style="shimmer", shimmer_alpha=0.25)

DUSK = dict(
    # winter evening: the sun sets in the south-west behind the viewer's right; the cone and towers turn gold (ref-1)
    sun_az=245, sun_alt=8, tone_edges=[0.35, 0.65],
    sky=[(252, 214, 170), (246, 196, 168), (230, 176, 172), (200, 164, 186), (168, 156, 196),
         (138, 146, 200), (112, 134, 198), (92, 120, 190)],
    sky_grad=[(252, 214, 168), (240, 184, 170), (176, 160, 196), (98, 124, 192)], sky_stops=[0, 0.15, 0.5, 1],
    haze=(220, 180, 180), haze_amt=[0.0, 0.12, 0.24, 0.4], snow_haze=0.3,
    pal=dict(rock=[(126, 70, 70), (176, 98, 74), (222, 140, 92)],
             forest=[(84, 88, 80), (116, 120, 82), (160, 152, 92)],
             grass=[(84, 88, 80), (116, 120, 82), (160, 152, 92)]),
    water=(96, 150, 176), water_mix=0.86, water_dark=1.0, ripple=(252, 226, 200),
    sand=(232, 200, 168), foam=(252, 236, 220), wet=(196, 160, 140),
)


# ------------------------------------------------------------------ helpers
def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def _mixc(a, b, t):
    return tuple(int(round(x * (1 - t) + y * t)) for x, y in zip(a, b))


def far_shore(lab):
    """Per-column first water row (the far shoreline); -1 where no water."""
    wat = lab == T.WATER_L
    H, W = wat.shape
    has = wat.any(axis=0)
    top = np.where(has, wat.argmax(axis=0), -1)
    # columns with no water (towers' feet etc.) take the median
    med = int(np.median(top[has])) if has.any() else int(0.66 * H)
    top = np.where(top < 0, med, top)
    from scipy.ndimage import median_filter
    return median_filter(top, size=31, mode="nearest"), med


def palm(dr, x, yb, h, lean, trunk, frond, frond_dark, k, seed):
    """Coconut palm: a curved tapering trunk and a crown of drooping pinnate fronds (stepped wedges)."""
    rng = np.random.default_rng(seed)
    n = 14
    pts_l, pts_r = [], []
    for i in range(n + 1):
        t = i / n
        cx = x + lean * h * (t ** 1.6)
        cy = yb - h * t
        w = (0.022 - 0.01 * t) * h
        pts_l.append((cx - w, cy))
        pts_r.append((cx + w, cy))
    dr.polygon(pts_l + pts_r[::-1], fill=trunk)
    tx, ty = x + lean * h, yb - h
    for j in range(9):
        a = math.radians(-180 + j * 22.5 + rng.uniform(-8, 8))
        L = h * rng.uniform(0.34, 0.46)
        droop = 0.55 + 0.3 * abs(math.cos(a))
        pts = []
        for s in np.linspace(0, 1, 9):
            px = tx + math.cos(a) * L * s
            py = ty + math.sin(a) * L * s * 0.55 + droop * L * s * s * 0.8
            pts.append((px, py))
        col = frond if (j % 2 == 0) else frond_dark
        wd = max(2, int(0.035 * h))
        up = [(px, py - wd * (1 - s) * 0.9) for (px, py), s in zip(pts, np.linspace(0, 1, 9))]
        dn = [(px, py + wd * (1 - s) * 0.6 + wd * 0.4) for (px, py), s in zip(pts, np.linspace(0, 1, 9))]
        dr.polygon(up + dn[::-1], fill=col)
    r = 0.03 * h
    dr.ellipse([tx - r, ty - r * 0.4, tx + r, ty + r * 1.2], fill=_shade(trunk, 0.7))


# ------------------------------------------------------------------ the scene
def still_towers(img, sc, lab, ss, st, shore):
    """The Kuhio Beach hotels on the left and the Gold Coast condos under the shoulder: flat balconied slabs in
    the land's inks (lit face, one shade step), sized against each other by distance (one scale per band)."""
    W, H = img.size
    k = H / 820.0
    dr = ImageDraw.Draw(img)
    night = st.get("night", False)
    pal = st["towers"]
    rng = np.random.default_rng(4)
    # (x0 frac, width frac, height px at 1280x820, colour idx): Kuhio towers stepping down toward the cone
    # Kuhio towers stepping down toward the cone; the tallest kept just under the title box (y < 0.30 H: STYLE
    # sec. 1), still taller than the cone as from the beach (Marriott ~95 m at 0.75 km)
    towers = [(-0.01, 0.075, 372, 0), (0.07, 0.06, 336, 1), (0.135, 0.07, 300, 2), (0.21, 0.055, 252, 0),
              (0.27, 0.05, 214, 3), (0.325, 0.04, 160, 1)]
    # Gold Coast condos under the seaward shoulder (2.8 km: 25-45 m -> 20-40 px with the cone ~300 px)
    condos = [(0.80, 0.03, 30, 0), (0.835, 0.025, 40, 1), (0.866, 0.022, 26, 3), (0.894, 0.03, 34, 2),
              (0.93, 0.02, 22, 0)]
    out = []
    for group, base_off in ((towers, 0.0), (condos, 0.0)):
        for x0f, wf, hp, ci in group:
            x0, x1 = int(x0f * W), int((x0f + wf) * W)
            xm = min(W - 1, max(0, (x0 + x1) // 2))
            yb = int(shore[xm]) + 1
            hh = hp * k
            col = pal[ci]
            sh = st.get("tower_shade") or _shade(col, 0.78)
            # roof: a slim plant-room box set back
            dr.rectangle([x0, yb - hh, x1, yb], fill=col)
            sw = int((x1 - x0) * 0.34)
            dr.rectangle([x1 - sw, yb - hh, x1, yb], fill=sh)             # sun from the right-south: west face lit
            pr = int((x1 - x0) * 0.3)
            dr.rectangle([x0 + pr, yb - hh - 7 * k, x1 - pr, yb - hh], fill=sh)
            # balcony bands: one 2-px band per ~3 floors in the shade face's own ink (no extra inks, no hairlines)
            fl = max(12.0 * k, hp * k / max(4, hp / 22))          # one calm band per ~5 floors
            y = yb - hh + fl
            while y < yb - 3 * k:
                dr.rectangle([x0 + 1, round(y), x1 - sw - 1, round(y + 3 * k) - 1], fill=sh)
                y += fl
            out.append((x0, x1, yb - hh, yb, fl))
    return out


def lit_windows(img, boxes, st, k):
    if not st.get("night"):
        return img
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(12)
    for x0, x1, yt, yb, fl in boxes:
        y = yt + fl * 0.5
        while y < yb - 2 * k:
            x = x0 + 2 * k
            while x < x1 - 3 * k:
                if rng.random() < 0.68:
                    rng.random()
                    c = P.ACCENT["window_lit"]
                    dr.rectangle([x, y, x + 2.2 * k, y + max(1, 1.3 * k)], fill=c)
                x += 4 * k
            y += fl
    return img


def park_band(img, sc, lab, ss, st, shore):
    """Kapi'olani Park at the cone's foot: a thin dark band of monkeypod/banyan domes with palm crowns over it,
    seated on the far shore (about 25 m at ~2 km: 20-30 px)."""
    W, H = img.size
    k = H / 820.0
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(9)
    dark, mid = st["park"]
    x = 0.0
    while x < 0.80 * W:
        near = x < 0.33 * W                     # the hotels' own gardens (0.8 km): twice the park's scale
        r = rng.uniform(8, 16) * k * (1.8 if near else 1.0)
        yb = shore[int(min(W - 1, x))]
        h = rng.uniform(10, 18) * k * (1.8 if near else 1.0)
        dr.ellipse([x - r * 1.4, yb - h - r * 0.6, x + r * 1.4, yb + r * 0.3], fill=dark)
        if rng.random() < 0.5:
            dr.ellipse([x - r * 0.9, yb - h - r * 0.7, x + r * 0.5, yb - h + r * 0.1], fill=mid)
        x += r * rng.uniform(1.3, 2.0)
    for xf in np.sort(rng.uniform(0.0, 0.32, 4)):
        xi = int(xf * W)
        palm(dr, xi, shore[xi], rng.uniform(80, 110) * k, rng.uniform(-0.12, 0.12), dark, dark, mid, k,
             int(rng.integers(1e6)))
    # small far palms standing over the band (25 m -> ~28 px)
    for xf in np.sort(rng.uniform(0.33, 0.8, 8)):
        xi = int(xf * W)
        palm(dr, xi, shore[xi], rng.uniform(22, 32) * k, rng.uniform(-0.15, 0.15), dark, dark, mid, k,
             int(rng.integers(1e6)))
    # sea wall / beach line: a thin sand strip at the water's edge
    for x in range(int(0.3 * W), W):
        pass
    return img


def lighthouse(img, shore, st, k):
    W, H = img.size
    dr = ImageDraw.Draw(img)
    x = int(0.945 * W)
    yb = shore[min(W - 1, x)] - 14 * k
    h = 16 * k
    dr.rectangle([x - 2.2 * k, yb - h, x + 2.2 * k, yb], fill=st["light_tower"])
    dr.rectangle([x - 2.8 * k, yb - h - 3 * k, x + 2.8 * k, yb - h], fill=st["light_top"])
    if st.get("night"):
        dr.ellipse([x - 3 * k, yb - h - 4.5 * k, x + 3 * k, yb - h + 1.5 * k], fill=(255, 240, 190))


def surf_lines(img, lab, shore, st, k):
    """Reef surf lines and turquoise shallows: white broken lines on the far water, lighter aqua bands nearer."""
    W, H = img.size
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(21)
    med = int(np.median(shore))
    # shallows near the far shore: paler aqua bands following the (smoothed) shore, drawn as whole polygons
    from scipy.ndimage import uniform_filter1d
    sm = uniform_filter1d(shore.astype(float), size=int(90 * k), mode="nearest")
    xs = np.linspace(0, W, 160)
    sy = np.interp(xs, np.arange(W), sm)
    for i, (dy, col) in enumerate(st["water_bands"]):
        top = sy + dy * k + 2.0 * k * np.sin(xs / (37 * k) + i)
        bot = top + (5 + 3 * i) * k + 1.5 * k * np.sin(xs / (53 * k) + 2 * i)
        dr.polygon([(float(a), float(b)) for a, b in zip(xs, top)] + [(float(a), float(b)) for a, b in zip(xs[::-1], bot[::-1])],
                   fill=col)
    for row, (dy, n, lw) in enumerate([(6, 5, 2.0), (16, 4, 2.0), (34, 3, 2.4), (64, 3, 2.8)]):
        for _ in range(n):
            x0 = rng.uniform(0.0, 0.95) * W
            ln = rng.uniform(30, 110) * k * (1 + row * 0.3)
            y = shore[min(W - 1, int(x0))] + dy * k + rng.uniform(-2, 2) * k
            dr.rectangle([x0, y, x0 + ln, y + lw * k], fill=st["foam"])
            dr.rectangle([x0 + ln * 0.2, y + lw * k, x0 + ln * 0.85, y + lw * 2 * k], fill=st["foam_shade"])


def canoes(img, shore, st, k):
    """Outrigger canoes (OC6, 13-14 m: ~120 px when ~150 m out, ~45 px at ~400 m) with paddlers and the ama float."""
    W, H = img.size
    dr = ImageDraw.Draw(img)
    med = int(np.median(shore))
    for xf, dy, L, hull in [(0.38, 34, 70, st["canoe"][0]), (0.62, 62, 112, st["canoe"][1])]:
        x0 = xf * W
        y = med + dy * k
        Lp = L * k
        dr.polygon([(x0, y - 2.5 * k), (x0 + Lp, y - 2.5 * k), (x0 + Lp * 0.96, y + 1.5 * k), (x0 + Lp * 0.05, y + 1.5 * k)],
                   fill=hull)
        # ama (float) on the far side with two iako booms
        ay = y - 7 * k * L / 100
        dr.rectangle([x0 + Lp * 0.25, ay - 1.2 * k, x0 + Lp * 0.55, ay + 0.6 * k], fill=hull)
        for f in (0.3, 0.5):
            dr.line([(x0 + Lp * f, y - 2.5 * k), (x0 + Lp * f, ay)], fill=hull, width=max(1, int(k)))
        for i in range(6):
            px = x0 + Lp * (0.12 + i * 0.14)
            ph = 9 * k * L / 100
            dr.rectangle([px - 1.6 * k * L / 100, y - 2.5 * k - ph, px + 1.6 * k * L / 100, y - 2.5 * k], fill=st["people"])
            dr.ellipse([px - 2 * k * L / 100, y - 2.5 * k - ph - 4 * k * L / 100, px + 2 * k * L / 100,
                        y - 2.5 * k - ph + 0.2 * k], fill=st["people"])
            dr.line([(px + 3 * k, y - 2.5 * k - ph * 0.6), (px - 4 * k * L / 100, y + 3 * k)],
                    fill=st["paddle"], width=max(1, int(1.2 * k)))


def surfers(img, shore, st, k):
    W, H = img.size
    dr = ImageDraw.Draw(img)
    med = int(np.median(shore))
    rng = np.random.default_rng(33)
    for xf, dy, s in [(0.47, 14, 0.6), (0.53, 15, 0.6), (0.72, 22, 0.8), (0.86, 40, 1.1), (0.25, 48, 1.2)]:
        x = xf * W
        y = med + dy * k
        bl = 16 * k * s
        dr.ellipse([x - bl / 2, y - 1.4 * k * s, x + bl / 2, y + 1.4 * k * s], fill=st["boards"][int(rng.integers(3))])
        dr.rectangle([x - 1.5 * k * s, y - 7 * k * s, x + 1.5 * k * s, y - 1 * k * s], fill=st["people"])
        dr.ellipse([x - 2 * k * s, y - 11 * k * s, x + 2 * k * s, y - 6.5 * k * s], fill=st["people"])


def catamaran(img, st, k, yb):
    """A beach catamaran (Na Hoku style) pulled up at the water's edge on the right: twin hulls, striped sail."""
    W, H = img.size
    dr = ImageDraw.Draw(img)
    x = 0.865 * W
    L = 150 * k
    dr.polygon([(x - L / 2, yb - 10 * k), (x + L / 2, yb - 12 * k), (x + L / 2 - 8 * k, yb), (x - L / 2 + 6 * k, yb)],
               fill=st["cat_hull"])
    dr.rectangle([x - L / 2 + 10 * k, yb - 16 * k, x + L / 2 - 14 * k, yb - 10 * k], fill=st.get("cat_shade") or _shade(st["cat_hull"], 0.8))
    mx = x - 6 * k
    mh = 230 * k
    dr.rectangle([mx - 1.4 * k, yb - 16 * k - mh, mx + 1.4 * k, yb - 16 * k], fill=st["mast"])
    # mainsail: a tall triangle in horizontal stripes
    top = (mx + 2 * k, yb - 16 * k - mh + 6 * k)
    foot_y = yb - 22 * k
    foot_x = mx + 80 * k
    nstr = 7
    for i in range(nstr):
        t0, t1 = i / nstr, (i + 1) / nstr
        ya, yb2 = top[1] + (foot_y - top[1]) * t0, top[1] + (foot_y - top[1]) * t1
        xa, xb2 = top[0] + (foot_x - top[0]) * t0, top[0] + (foot_x - top[0]) * t1
        dr.polygon([(top[0], ya), (xa, ya), (xb2, yb2), (top[0], yb2)], fill=st["sail"][i % len(st["sail"])])


def near_palm_cluster(img, st, k, ysand):
    W, H = img.size
    dr = ImageDraw.Draw(img)
    # two big leaning coconut palms on the left beach and one on the right edge, crossing the towers' feet
    palm(dr, 0.06 * W, ysand + 40 * k, 470 * k, 0.32, st["trunk"], st["frond"], st["frond_dark"], k, 1)
    palm(dr, 0.155 * W, ysand + 26 * k, 420 * k, 0.22, st["trunk"], st["frond_dark"], st["frond"], k, 2)
    palm(dr, 0.985 * W, ysand + 34 * k, 440 * k, -0.18, st["trunk"], st["frond"], st["frond_dark"], k, 3)


def beach_people(img, st, k, ysand):
    W, H = img.size
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(5)
    # umbrellas and people on the sand (1.7 m at ~40 m -> ~28 px)
    for xf, col in ([] if st.get("night") else [(0.29, st["umbrella"][0]), (0.47, st["umbrella"][1]), (0.66, st["umbrella"][2])]):
        x = xf * W
        y = ysand + rng.uniform(30, 60) * k
        dr.line([(x, y), (x, y - 40 * k)], fill=st["mast"], width=max(1, int(1.5 * k)))
        dr.chord([x - 26 * k, y - 54 * k, x + 26 * k, y - 26 * k], 180, 360, fill=col)
    sw = st["swim"]
    # beach towels with sunbathers lying on them (flat, low: they break the row of standing figures)
    for xf, dy, ci in ([] if st.get("night") else [(0.36, 44, 1), (0.69, 40, 3), (0.8, 52, 0)]):
        x, y = xf * W, ysand + dy * k
        dr.rectangle([x - 20 * k, y - 5 * k, x + 20 * k, y], fill=sw[ci])
        dr.rectangle([x - 15 * k, y - 8 * k, x + 10 * k, y - 4 * k], fill=st["skin"])
        dr.ellipse([x + 9 * k, y - 10 * k, x + 16 * k, y - 3 * k], fill=st["skin"])
    # standing / walking people at different depths (nearer = lower and bigger), some in pairs
    people = [(0.24, 18), (0.265, 20), (0.42, 12), (0.52, 30), (0.585, 54), (0.745, 16), (0.46, 4)]
    if st.get("night"):                            # an evening stroll: a couple and one walker
        people = [people[0], people[1], people[4]]
    for i, (xf, dy) in enumerate(people):
        x = xf * W
        y = ysand + dy * k
        s = 0.8 + (y - ysand) / (60 * k)
        u = 2.6 * k * s
        dr.rectangle([x - u * 1.3, y - 9 * u, x - u * 0.2, y], fill=st["skin"])          # legs
        dr.rectangle([x + u * 0.2, y - 9 * u, x + u * 1.3, y], fill=st["skin"])
        dr.rectangle([x - u * 1.5, y - 11 * u, x + u * 1.5, y - 8 * u], fill=sw[i % len(sw)])  # trunks / suit
        dr.rectangle([x - u * 1.6, y - 16 * u, x + u * 1.6, y - 11 * u], fill=st["skin"] if i % 2 else sw[i % len(sw)])
        dr.ellipse([x - u * 1.2, y - 19.6 * u, x + u * 1.2, y - 15.6 * u], fill=st["skin"])
        dr.rectangle([x - u * 1.2, y - 19.8 * u, x + u * 1.2, y - 18.4 * u], fill=st["hair"])
    # a surfboard stuck upright in the sand
    x, y = 0.55 * W, ysand + 50 * k
    dr.rounded_rectangle([x - 4 * k, y - 46 * k, x + 4 * k, y + 2 * k], radius=4 * k, fill=st["boards"][0])


def clouds(img, sc, lab, st, k):
    """Trade-wind cumulus: small flat-based clouds behind/over the cone (scalloped lobes, lit sun-side crescent)."""
    if not st.get("cloud"):
        return img
    W, H = img.size
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(17)
    lit, shade = st["cloud"]
    sky = lab >= T.SKY0
    for cx, cy, w in [(0.40, 0.335, 0.09), (0.55, 0.30, 0.1), (0.9, 0.27, 0.12), (0.72, 0.16, 0.07)]:
        x0, yb, ww = cx * W, cy * H, w * W
        lobes = []
        x = x0 - ww / 2
        while x < x0 + ww / 2:
            r = rng.uniform(0.09, 0.2) * ww * (1 - 0.6 * abs(x - x0) / ww * 2) + 4 * k
            lobes.append((x, r))
            x += r * 0.9
        cloud = np.zeros((H, W), bool)
        from PIL import Image as _I
        m = _I.new("L", (W, H), 0)
        md = ImageDraw.Draw(m)
        for x, r in lobes:
            md.ellipse([x - r, yb - 1.6 * r, x + r, yb + 0.4 * r], fill=255)
        md.rectangle([x0 - ww / 2 - 2, yb, x0 + ww / 2 + 2, H], fill=0)
        sm = _I.new("L", (W, H), 0)
        sd = ImageDraw.Draw(sm)
        for x, r in lobes:
            sd.ellipse([x - r + 0.25 * r, yb - 1.2 * r, x + r + 0.25 * r, yb + 0.4 * r], fill=255)
        mm = np.asarray(m) > 0
        sh = mm & ~(np.asarray(sm) > 0) | (mm & (np.arange(H)[:, None] > yb - 0.35 * ww * 0.12))
        arr = np.asarray(img).copy()
        keep = sky
        if arr.shape[2] == 4:                      # motion layer: paint opaque cloud pixels only
            arr[mm & keep] = tuple(lit) + (255,)
            arr[sh & keep] = tuple(shade) + (255,)
        else:
            arr[mm & keep] = lit
            arr[sh & keep] = shade
        img = _I.fromarray(arr)
    return img


def flank_gullies(img, lab, ss, sx_app=851, sy_app=296):
    """The lower green flank is corrugated by parallel erosion gullies (ref-2/3): repaint the GRASS label's tone
    along fan-shaped fall lines from the rim (xr = sx + (x - sx) / (1 + dy / L): converging up, never bending
    inward), an uneven gully list, each gully a shade strip with a lit rib on its left (sun) side, tapering toward
    the rim. Inks are read from the print itself (same haze step), so no new ink appears."""
    W, H = img.size
    k = H / 820.0
    arr = np.asarray(img).copy()
    terr = (lab >= 1) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = (v // T.NH) // 3
    tone = (v // T.NH) % 3
    hz = v % T.NH
    grass = terr & (mat == T.GRASS)
    if not grass.any():
        return img
    ink = {}
    for t in range(3):
        for h in range(T.NH):
            sel = grass & (tone == t) & (hz == h)
            if sel.sum() > 50:
                ys, xs = np.nonzero(sel)
                vals, cnt = np.unique(arr[ys, xs, :3].reshape(-1, 3), axis=0, return_counts=True)
                ink[(t, h)] = vals[cnt.argmax()]
    sx, sy = sx_app * k, sy_app * k
    L = 200 * k
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dy = np.clip(yy - sy, 1, None)
    xr = sx + (xx - sx) / (1 + dy / L)
    xr = xr + 1.2 * k * np.sin(yy / (31 * k) + xx / (210 * k))      # a little meander, never a ruler
    rng = np.random.default_rng(44)
    pos, x = [], sx - 200 * k
    while x < sx + 170 * k:
        pos.append(x)
        x += rng.uniform(24, 44) * k
    gully = np.zeros((H, W), bool)
    rib = np.zeros((H, W), bool)
    depth = np.clip((dy - 50 * k) / (220 * k), 0, 1)               # nothing just under the rim cliffs
    for g in pos:
        w = rng.uniform(2.6, 4.2) * k
        d = xr - g
        on = depth > rng.uniform(0.2, 0.55)
        gully |= on & (np.abs(d) < w * (0.6 + 0.4 * depth))
        rib |= on & (d <= -w * depth) & (d > -(w + 1.6 * k) * depth - 0.6 * k) & (rng.random() < 0.6)
    flank = grass & (yy > sy + 60 * k)
    for (msk, tv) in ((gully & flank, 0),):
        for h in range(T.NH):
            if (tv, h) in ink:
                arr[msk & (hz == h)] = ink[(tv, h)]
    from PIL import Image as _I
    return _I.fromarray(arr)


def extras_for(st, mo=None):
    """Repaint pass. Every moving thing goes to its own RGBA layer registered with tlib.motion (STYLE.md sec. 10)."""
    mo = mo or motion.Motion(PID, "x")

    def mark(name, draw, img, spec, depth):
        lay = mo.layer(img)
        out = draw(lay)
        lay = out if out is not None else lay
        if lay.getbbox() is None:
            return img
        return mo.mark(name, lay, img, spec, depth=depth)

    def f(img, sc, lab, ss):
        W, H = img.size
        k = H / 820.0
        shore, med = far_shore(lab)
        img = img if os.environ.get("DH_NOGULLY") else flank_gullies(img, lab, ss)
        img = mark("clouds_trade", lambda L: clouds(L, sc, lab, st, k), img,
                   dict(kind="drift", period_s=90, path=dict(dx=0.08)), "sky")
        boxes = still_towers(img, sc, lab, ss, st, shore)
        img = park_band(img, sc, lab, ss, st, shore)
        img = mark("windows_night", lambda L: lit_windows(L, boxes, st, k) and None, img,
                   dict(kind="twinkle", period_s=10), "buildings")
        lighthouse(img, shore, st, k)
        img = mark("surf_lines", lambda L: surf_lines(L, lab, shore, st, k), img,
                   dict(kind="shimmer", period_s=6), "water")
        if not st.get("night"):                    # nobody paddles the reef at 21:00
            img = mark("canoes", lambda L: canoes(L, shore, st, k), img,
                       dict(kind="cross", period_s=60, path=dict(dx=0.25)), "water")
            img = mark("surfers", lambda L: surfers(L, shore, st, k), img,
                       dict(kind="bob", period_s=4, path=dict(dy=0.0015)), "water")

            def iwa(L):                            # 'iwa (great frigatebirds): long angled wings, high over the bay
                life.bird(L, 0.74 * W, 0.11 * H, 30 * k, (40, 38, 46))
                life.bird(L, 0.8 * W, 0.15 * H, 22 * k, (40, 38, 46))
            img = mark("iwa_birds", iwa, img, dict(kind="cross", period_s=40, path=dict(dx=-0.3)), "sky")
        # the beach: foam lip, wet sand, dry sand
        img = T.shore_bank(img, st["foam"], 0.895, seed=31, tufts=False)
        img = T.shore_bank(img, st["wet"], 0.91, seed=32, tufts=False)
        img = T.shore_bank(img, st["sand"], 0.925, seed=33, tufts=False)
        ysand = 0.925 * H
        beach_people(img, st, k, ysand)
        img = mark("catamaran", lambda L: catamaran(L, st, k, ysand + 46 * k), img,
                   dict(kind="sway", period_s=5), "foreground")
        img = mark("palms", lambda L: near_palm_cluster(L, st, k, ysand), img,
                   dict(kind="sway", period_s=7), "foreground")
        if st.get("night"):
            def glow(L):
                dr = ImageDraw.Draw(L)
                # Kalakaua's street glow under the towers: warm streaks on the water
                rng = np.random.default_rng(8)
                for _ in range(60):
                    x = rng.uniform(0.0, 0.36) * W
                    y = med + rng.uniform(2, 80) * k
                    dr.rectangle([x, y, x + rng.uniform(6, 18) * k, y + 2 * k], fill=(214, 168, 112))
            img = mark("street_glow", glow, img, dict(kind="shimmer", period_s=4), "water")
            img = mark("lighthouse", lambda L: lighthouse(L, shore, st, k), img, dict(kind="blink", period_s=10),
                       "hero")
        return img
    return f


#  one accent set for the whole beach (STYLE sec. 2 ink budget): red, yellow, teal + white, reused by swimwear,
#  umbrellas, boards, the sail, the canoe and the lighthouse lantern
_RED, _YEL, _TEAL, _WHT = (226, 74, 60), (248, 198, 72), R_NOON["reef"][1], R_NOON["cloud"][2]
_N = R_NOON
DAY_ST = dict(
    towers=[_N["sand"][2], _N["sand"][2], _WHT, _N["sand"][2]], tower_shade=_N["sand"][1],   # plaster = beach inks
    park=(_N["green"][0], _N["green"][1]),
    light_tower=_WHT, light_top=_RED,
    water_bands=[(3, _N["reef"][2])],
    foam=_WHT, foam_shade=_N["reef"][2],
    canoe=[_RED, _N["wood"][0]], people=_N["wood"][0], paddle=_N["wood"][1],
    boards=[_YEL, _RED, _WHT],
    cat_hull=_WHT, cat_shade=_N["cloud"][0], mast=_N["wood"][1], sail=[_RED, _YEL, _TEAL, _WHT],
    trunk=_N["wood"][1], frond=_N["green"][1], frond_dark=_N["green"][0],
    umbrella=[_RED, _YEL, _TEAL],
    skin=_N["tuff"][1], hair=_N["wood"][0], swim=[_RED, _TEAL, _YEL, _N["green"][1]],
    sand=DAY["sand"], wet=DAY["wet"],
    cloud=(_N["cloud"][2], _N["cloud"][0]),
)
_M = R_NIGHT
NIGHT_ST = dict(
    DAY_ST, night=True,
    towers=[_M["sand"][1]] * 4, tower_shade=_M["sand"][0],
    park=(_M["green"][0], _M["green"][1]),
    light_tower=_M["sand"][2], light_top=_M["tuff"][1],
    water_bands=[(3, _M["reef"][2])],
    foam=_M["cloud"][1], foam_shade=_M["reef"][2],
    canoe=[_M["tuff"][0], _M["wood"][0]], people=_M["wood"][0], paddle=_M["wood"][1],
    boards=[_M["tuff"][1], _M["sand"][1], _M["cloud"][0]],
    cat_hull=_M["sand"][2], cat_shade=_M["sand"][0], mast=_M["wood"][0],
    sail=[_M["tuff"][1], _M["sand"][2], _M["reef"][2], _M["cloud"][0]],
    trunk=_M["wood"][0], frond=_M["green"][1], frond_dark=_M["green"][0],
    umbrella=[_M["tuff"][1], _M["sand"][1], _M["reef"][2]],
    skin=_M["wood"][2], hair=_M["wood"][0], swim=[_M["tuff"][1], _M["reef"][2], _M["sand"][2], _M["green"][2]],
    sand=NIGHT["sand"], wet=NIGHT["wet"], foam_beach=NIGHT["foam"],
    cloud=(_M["cloud"][1], _M["cloud"][0]),
)
DUSK_ST = dict(
    DAY_ST,
    towers=[(246, 206, 166), (236, 190, 152), (250, 220, 186), (240, 180, 160)], tower_shade=(214, 160, 140),
    park=((52, 58, 66), (80, 82, 74)),
    water_bands=[(3, (140, 176, 186)), (20, (118, 164, 182)), (52, (100, 150, 176))],
    foam=(252, 236, 222), foam_shade=(214, 196, 196),
    trunk=(110, 80, 70), frond=(70, 86, 64), frond_dark=(48, 60, 56),
    sand=DUSK["sand"], wet=DUSK["wet"],
    cloud=((254, 226, 196), (222, 170, 172)),
)


def main():
    t0 = time.time()
    T.PEAKS[PID]["water"] = dict(T.PEAKS[PID]["water"], probe=(21.268, -157.835))   # Waikiki Bay
    probe = "probe" in sys.argv
    sc = T.Scene(PID, fov=25.0, exag=1.2, summit_x=0.66, summit_y=0.36, dmax_km=20, d0=20.0)
    which = [a for a in sys.argv[1:] if a != "probe"] or ["app", "wall"]
    if "app" in which:
        if probe:
            sc.cast(1280, 820)
            T.render(sc, DAY, LAND, (1280, 820), 1, f"{T.OUT}/diamond-head-h12.00-app.png", extras_for(DAY_ST))
        else:
            sc.cast(2560, 1640)
            for hour, st_, xs_ in (("h12.00", DAY, DAY_ST), ("h21.00", NIGHT, NIGHT_ST)):
                mo = motion.Motion(PID, hour)
                T.render(sc, st_, LAND, (1280, 820), 2, f"{T.OUT}/diamond-head-{hour}-app.png", extras_for(xs_, mo))
                if mo.items:                       # trail_export replays main() without rendering the night
                    mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND_DUSK, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/diamond-head.png", extras_for(DUSK_ST))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
