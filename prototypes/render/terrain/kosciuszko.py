"""Mount Kosciuszko from Kosciuszko Lookout on the walk from Thredbo (Australia), as a terrain poster.

references/kosciuszko/notes.md + _culture (Australia): a worn granite plateau, the summit a low smooth dome barely
above its neighbours (rounder, not taller); silver-grey granite boulders and tors strewn over olive/straw snow
grass; the raised steel-mesh walkway winding across the shallow Snowy River bowl toward Rawson Pass; January
(the trail's date 01-20): snow-free, alpine herbfield in flower (silver snow daisies, yellow billy buttons).
The hero is LOW (170 m above the lookout at 2.9 km), so the frame is tight (fov 22, exag 1.9) and the foreground is
brought up and near: a granite-tor knoll with snow gums (ribboned cream/ochre/grey trunks, poster licence: they
grow ~200 m lower), the walkway on posts with walkers, a wombat, a kangaroo, crimson rosellas, the Australian
flag at the lookout; Seaman's Hut on the mid ground toward Rawson Pass; the young Snowy River as a thin creek.

Built from _template.py on tlib. Night is designed (indigo, Southern Cross, Milky Way band, walkers' headlamps
on the walkway, the hut's lit window), never a darkened noon.

Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \\
     --with scipy --with tifffile --with imagecodecs --with pyproj python kosciuszko.py [app] [wall] [fast]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402,F401

PEAK = "kosciuszko"
CULTURE = "australian"
SUN = "right"          # late-morning sun from the north-east (frame right-front), raking the dome's east flank

FRAME = dict(fov=22.0, exag=1.9, summit_x=0.60, summit_y=0.33, dmax_km=30, d0=1200.0)

LAND = dict(
    # no trees at this height (snow gums stop ~1,900 m); snow grass everywhere, granite on the steeper knuckles
    treeline=1500, forest_slope=80, grass_slope=45, grass_below=2400,
    snow=None,
    haze_km=[1.0, 3.5, 10.0], mode=9, min_area=900,
    tone_smooth=dict(k=0.02, mats=[T.ROCK, T.GRASS]),
)

MATS = dict(snow="snow", rock="rock_granite", forest="forest_fynbos", grass="meadow_dry")


def day_style(tod="noon"):
    return dict(
        sun_az=70, sun_alt=52, tone_edges=[0.5, 0.82],
        sky_grad=[(234, 238, 232), (176, 210, 236), (96, 152, 214), (46, 98, 184)], sky_stops=[0, 0.1, 0.42, 1],
        sky=[(234, 238, 232)] * 8, haze=(178, 196, 214), haze_amt=[0.0, 0.14, 0.3, 0.46], snow_haze=0.2,
        pal=P.style_pal(tod, **MATS),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
        bank=P.RAMPS[tod]["meadow_dry"][0], tuft=P.RAMPS[tod]["meadow_dry"][0], tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 20.0, 11.0), moon_xy=(0.86, 0.14)),
                  moon_light=False, tod="night")


# ---------------------------------------------------------------------------------------------------- scene inks
def inks(tod):
    if tod == "night":
        return dict(
            bowl=[(40, 42, 78), (50, 52, 90), (62, 64, 104)], dome=[(36, 38, 74), (72, 74, 120), (104, 106, 154)],
            far=[(56, 58, 98), (64, 66, 108), (74, 76, 118)],
            knoll=[(22, 26, 56), (32, 36, 70), (44, 48, 86)], granite=[(46, 48, 92), (70, 72, 120), (104, 106, 156)],
            crack=(18, 18, 40), bark=[(120, 116, 160), (84, 80, 124), (58, 56, 96)], gum=[(20, 28, 52), (30, 40, 66)],
            daisy=(150, 152, 196), button=(132, 124, 120), steel=[(16, 16, 34), (60, 62, 100)],
            hut=[(64, 62, 100), (42, 42, 76), (90, 92, 130)], creek=(110, 116, 176),
            wombat=[(26, 22, 40), (40, 36, 58)], roo=[(40, 34, 58), (56, 48, 76)],
            rosella=[(120, 40, 70), (50, 60, 130)], coat=[(60, 50, 90), (50, 60, 96)],
            cloud=[(70, 72, 130), (96, 98, 160), (130, 132, 196)], flag=[(26, 30, 80), (150, 150, 190), (120, 50, 80)])
    return dict(
        bowl=[(164, 142, 78), (190, 168, 98), (212, 194, 128)], dome=[(98, 100, 78), (128, 126, 96), (160, 156, 120)],
        far=[(150, 160, 162), (166, 174, 174), (182, 188, 186)],
        knoll=[(112, 104, 56), (150, 138, 72), (186, 170, 98)], granite=[(116, 118, 116), (162, 164, 158),
                                                                         (206, 206, 198)],
        crack=(70, 70, 72), bark=[(236, 226, 198), (204, 162, 96), (150, 150, 132)], gum=[(84, 104, 66), (120, 140, 86)],
        daisy=(246, 246, 238), button=(236, 196, 52), steel=[(64, 62, 64), (138, 96, 70)],
        hut=[(196, 186, 168), (140, 132, 120), (176, 180, 186)], creek=(190, 222, 236),
        wombat=[(92, 76, 64), (124, 104, 88)], roo=[(140, 104, 76), (176, 140, 104)],
        rosella=[(204, 30, 40), (40, 90, 190)], coat=[(214, 80, 52), (60, 110, 170)],
        cloud=[(196, 206, 222), (234, 238, 244), (252, 252, 252)], flag=[(18, 40, 120), (250, 250, 250), (204, 30, 40)])


# --------------------------------------------------------------------------------------------------- shape kit
def boulder(dr, x, yb, w, h, ik, sun=SUN, seed=0):
    """A rounded granite boulder: flat-based lumpy dome, the shade body, a lit cap on the sun side, a crack."""
    rng = np.random.default_rng(seed)
    g = ik["granite"]
    us = np.linspace(0, np.pi, 14)
    pts = [(x - w / 2 * np.cos(u) * rng.uniform(0.94, 1.04), yb - h * np.sin(u) ** 0.7 * rng.uniform(0.92, 1.0))
           for u in us]
    dr.polygon(pts + [(x + w / 2, yb), (x - w / 2, yb)], fill=g[1])
    L = 1 if sun == "right" else -1
    cap = [(x + L * w * 0.48, yb - h * 0.3), (x + L * w * 0.3, yb - h * 0.85), (x, yb - h * 0.98),
           (x - L * w * 0.18, yb - h * 0.9), (x + L * w * 0.08, yb - h * 0.55)]
    dr.polygon(cap, fill=g[2])
    shade = [(x - L * w * 0.5, yb), (x - L * w * 0.46, yb - h * 0.4), (x - L * w * 0.25, yb - h * 0.2),
             (x - L * w * 0.1, yb)]
    dr.polygon(shade, fill=g[0])
    if w > 14:
        cx = x + rng.uniform(-0.15, 0.15) * w
        dr.line([(cx, yb - h * 0.85), (cx + w * 0.05, yb - h * 0.45), (cx - w * 0.03, yb - h * 0.1)],
                fill=ik["crack"], width=max(2, int(w * 0.03)))


def tor(dr, x, yb, s, ik, seed=0):
    """A granite tor: 3-5 stacked rounded blocks, bigger at the base."""
    rng = np.random.default_rng(seed)
    parts = [(-0.35, 0, 0.7, 0.45), (0.3, 0, 0.6, 0.38), (-0.05, -0.36, 0.62, 0.4), (0.12, -0.68, 0.4, 0.3)]
    for k, (dx, dy, w, h) in enumerate(parts[:3 + int(rng.random() < 0.6)]):
        boulder(dr, x + dx * s, yb + dy * s, w * s, h * s, ik, seed=seed * 7 + k)


def snow_gum(dr, x, yb, h, ik, seed=0, lean=1):
    """A snow gum: a low twisted multi-stem trunk with ribboned cream/ochre/grey bark, drooping olive crown
    clumps (sparse, sky showing through)."""
    rng = np.random.default_rng(seed)
    b = ik["bark"]
    gm = ik["gum"]
    stems = []
    for k in range(3):
        a = (k - 1) * 0.35 + lean * 0.15 + rng.uniform(-0.1, 0.1)
        pts = []
        for t in np.linspace(0, 1, 9):
            px = x + (k - 1) * h * 0.03 + np.sin(a) * h * 0.55 * t + h * 0.04 * np.sin(t * 6 + k)
            py = yb - h * 0.62 * t
            pts.append((px, py, h * (0.05 - 0.032 * t) * (1.0 if k == 1 else 0.75)))
        stems.append(pts)
    # crown clumps first (behind the upper limbs)
    for pts in stems:
        tx, ty, _ = pts[-1]
        for j in range(5):
            cx = tx + rng.uniform(-0.2, 0.2) * h
            cy = ty + rng.uniform(-0.14, 0.06) * h
            rw, rh = h * rng.uniform(0.1, 0.17), h * rng.uniform(0.05, 0.08)
            dr.ellipse([cx - rw, cy - rh, cx + rw, cy + rh * 1.3], fill=gm[0])
            dr.ellipse([cx - rw * 0.8 + rw * 0.25, cy - rh, cx + rw * 0.9, cy + rh * 0.4], fill=gm[1])
    for pts in stems:
        left = [(px - w, py) for px, py, w in pts]
        right = [(px + w, py) for px, py, w in pts[::-1]]
        dr.polygon(left + right, fill=b[0])
        # ribbons: ochre and grey streaks peeling down the trunk
        for c, off in ((b[1], -0.5), (b[2], 0.45)):
            rib = [(px + w * off, py) for px, py, w in pts[1:7]]
            rib2 = [(px + w * (off + 0.35 * np.sign(off)), py) for px, py, w in pts[1:7][::-1]]
            dr.polygon(rib + rib2, fill=c)


def herbs(dr, x0, x1, top_fn, depth, ik, rng, n):
    """Silver snow daisies (white heads on silver rosettes) and billy buttons (yellow globes on stems), in
    clumps; sizes >= 3 app px so they never read as specks."""
    s = depth
    for _ in range(n):
        cx = rng.uniform(x0, x1)
        cy = top_fn(cx) + rng.uniform(0.02, 1.0) * s * 18
        for k in range(rng.integers(3, 7)):
            px, py = cx + rng.normal(0, s * 6), cy + rng.normal(0, s * 2)
            if rng.random() < 0.55:
                r = s * rng.uniform(1.6, 2.4)
                dr.ellipse([px - r * 1.6, py - r * 0.2, px + r * 1.6, py + r * 0.9], fill=ik["gum"][1])
                dr.ellipse([px - r, py - r, px + r, py + r * 0.6], fill=ik["daisy"])
            else:
                hgt = s * rng.uniform(5, 8)
                dr.line([(px, py), (px, py - hgt)], fill=ik["gum"][0], width=max(2, int(s * 0.9)))
                r = s * rng.uniform(1.5, 2.1)
                dr.ellipse([px - r, py - hgt - r, px + r, py - hgt + r], fill=ik["button"])


def walkway(dr, pts, w, ik, post_h):
    """The raised steel-mesh walkway: a dark deck band with a lighter rusty lip on top and short posts under."""
    # c3 (lead: 'walkway is a harsh black line'): a lit galvanised-metal path in the land's own granite inks:
    # the deck in the mid granite tone, a sunlit top half in the light granite, a thin shade lip under it
    g = ik["granite"]
    st = [g[0], g[2]]
    for (x0, y0, w0), (x1, y1, w1) in zip(pts[:-1], pts[1:]):
        dr.polygon([(x0, y0 - w0 / 2), (x1, y1 - w1 / 2), (x1, y1 + w1 / 2), (x0, y0 + w0 / 2)], fill=g[1])
        dr.polygon([(x0, y0 + w0 / 2 - max(1, w0 * 0.2)), (x1, y1 + w1 / 2 - max(1, w1 * 0.2)), (x1, y1 + w1 / 2),
                    (x0, y0 + w0 / 2)], fill=g[0])
        dr.polygon([(x0, y0 - w0 / 2), (x1, y1 - w1 / 2), (x1, y1 - w1 / 2 + max(2, w1 * 0.45)),
                    (x0, y0 - w0 / 2 + max(2, w0 * 0.45))], fill=st[1])
        n = max(1, int(abs(x1 - x0) / max(8, w0 * 1.6)))
        for k in range(n + 1):
            t = k / max(1, n)
            px, py, pw = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w0 + (w1 - w0) * t
            dr.rectangle([px - max(1, pw * 0.06), py + pw / 2, px + max(1, pw * 0.06), py + pw / 2 + post_h * pw],
                         fill=st[0])


def wombat(dr, x, yb, h, ik, face=1):
    c0, c1 = ik["wombat"]
    L = h * 1.7
    dr.ellipse([x - L / 2, yb - h, x + L / 2, yb + h * 0.1], fill=c0)
    dr.ellipse([x - L * 0.35, yb - h * 0.98, x + L * 0.3, yb - h * 0.5], fill=c1)
    hx = x + face * L * 0.45
    dr.ellipse([hx - h * 0.35, yb - h * 0.72, hx + h * 0.35, yb - h * 0.05], fill=c0)
    dr.polygon([(hx - h * 0.15, yb - h * 0.62), (hx - h * 0.05, yb - h * 0.9), (hx + h * 0.05, yb - h * 0.6)], fill=c0)
    for lx in (-0.3, 0.25):
        dr.rectangle([x + lx * L - h * 0.1, yb - h * 0.2, x + lx * L + h * 0.1, yb + h * 0.05], fill=c0)


def kangaroo(dr, x, yb, h, ik, face=-1):
    """An eastern grey kangaroo sitting upright: big haunch, slim upright chest, small head with tall ears,
    short forearms, the long tail along the ground as the third leg."""
    c0, c1 = ik["roo"]
    f = face

    def X(u):
        return x + f * u * h
    dr.polygon([(X(-0.1), yb - h * 0.1), (X(-0.75), yb + h * 0.01), (X(-0.75), yb - h * 0.03), (X(-0.15), yb - h * 0.2)],
               fill=c0)                                                                       # tail
    dr.ellipse([min(X(-0.25), X(0.12)), yb - h * 0.42, max(X(-0.25), X(0.12)), yb], fill=c0)   # haunch
    dr.polygon([(X(-0.02), yb - h * 0.02), (X(0.32), yb - h * 0.01), (X(0.32), yb + h * 0.02), (X(-0.05), yb + h * 0.02)],
               fill=c0)                                                                       # foot
    dr.polygon([(X(-0.16), yb - h * 0.3), (X(-0.06), yb - h * 0.74), (X(0.1), yb - h * 0.78), (X(0.12), yb - h * 0.3)],
               fill=c0)                                                                       # body
    dr.polygon([(X(0.02), yb - h * 0.72), (X(0.1), yb - h * 0.74), (X(0.1), yb - h * 0.36), (X(0.04), yb - h * 0.4)],
               fill=c1)                                                                       # pale chest
    dr.line([(X(0.1), yb - h * 0.6), (X(0.2), yb - h * 0.48)], fill=c0, width=max(2, int(h * 0.04)))
    dr.polygon([(X(-0.04), yb - h * 0.76), (X(0.06), yb - h * 0.92), (X(0.24), yb - h * 0.86), (X(0.2), yb - h * 0.8),
                (X(0.08), yb - h * 0.74)], fill=c0)                                           # head + muzzle
    for e in (0.0, 0.06):
        dr.polygon([(X(e), yb - h * 0.88), (X(e - 0.02), yb - h * 1.02), (X(e + 0.04), yb - h * 0.9)], fill=c0)


def _old_kangaroo(dr, x, yb, h, ik, face=-1):
    c0, c1 = ik["roo"]
    f = face
    dr.ellipse([x - h * 0.22, yb - h * 0.62, x + h * 0.22, yb - h * 0.1], fill=c0)          # body
    dr.ellipse([x - h * 0.18 * f - h * 0.1, yb - h * 0.62, x - h * 0.18 * f + h * 0.1, yb - h * 0.2], fill=c1)
    dr.polygon([(x - f * h * 0.1, yb - h * 0.15), (x - f * h * 0.75, yb + h * 0.02), (x - f * h * 0.7, yb - h * 0.04),
                (x - f * h * 0.1, yb - h * 0.3)], fill=c0)                                   # tail
    dr.polygon([(x - h * 0.12, yb - h * 0.12), (x + f * h * 0.3, yb), (x + f * h * 0.3, yb - h * 0.05),
                (x + h * 0.05, yb - h * 0.2)], fill=c0)                                      # foot
    hx, hy = x + f * h * 0.12, yb - h * 0.8
    dr.polygon([(x + f * h * 0.02, yb - h * 0.55), (hx, hy + h * 0.05), (hx + f * h * 0.1, hy + h * 0.08),
                (x + f * h * 0.15, yb - h * 0.5)], fill=c0)                                  # neck
    dr.ellipse([hx - h * 0.08, hy - h * 0.06, hx + h * 0.1, hy + h * 0.08], fill=c0)
    dr.polygon([(hx + f * h * 0.05, hy), (hx + f * h * 0.2, hy + h * 0.05), (hx + f * h * 0.06, hy + h * 0.08)], fill=c0)
    for e in (-0.04, 0.02):
        dr.polygon([(hx + e * h, hy - h * 0.04), (hx + e * h - f * h * 0.03, hy - h * 0.17),
                    (hx + e * h + f * h * 0.03, hy - h * 0.05)], fill=c0)


def rosella(dr, x, y, s, ik, face=1):
    red, blue = ik["rosella"]

    def E(a, b, c, d_, fill):
        dr.ellipse([min(a, c), min(b, d_), max(a, c), max(b, d_)], fill=fill)
    dr.ellipse([x - s * 0.5, y - s * 0.45, x + s * 0.5, y + s * 0.45], fill=red)
    dr.polygon([(x - face * s * 0.1, y - s * 0.2), (x - face * s * 0.6, y + s * 0.1), (x - face * s * 1.3, y + s * 0.9),
                (x - face * s * 0.9, y + s * 0.95), (x, y + s * 0.3)], fill=blue)            # wing + tail
    E(x + face * s * 0.2, y - s * 0.75, x + face * s * 0.7, y - s * 0.25, red)
    E(x + face * s * 0.2, y - s * 0.5, x + face * s * 0.45, y - s * 0.2, blue)   # blue cheek


def au_flag(dr, x, yb, h, ik):
    """Australian flag, flat: blue field, a simplified Union Jack canton (white saltire + red cross), white stars."""
    blue, white, red = ik["flag"]
    pw = max(2, h * 0.025)
    dr.rectangle([x - pw, yb - h, x + pw, yb], fill=(70, 70, 80) if blue[2] > 100 else (20, 20, 40))
    fh = h * 0.3
    fw = fh * 2
    x0, y0 = x + pw, yb - h
    dr.rectangle([x0, y0, x0 + fw, y0 + fh], fill=blue)
    cw, ch = fw / 2, fh / 2
    t = max(2, fh * 0.07)
    dr.line([(x0, y0), (x0 + cw, y0 + ch)], fill=white, width=int(t * 1.4))
    dr.line([(x0, y0 + ch), (x0 + cw, y0)], fill=white, width=int(t * 1.4))
    dr.rectangle([x0, y0 + ch / 2 - t, x0 + cw, y0 + ch / 2 + t], fill=white)
    dr.rectangle([x0 + cw / 2 - t, y0, x0 + cw / 2 + t, y0 + ch], fill=white)
    dr.rectangle([x0, y0 + ch / 2 - t * 0.55, x0 + cw, y0 + ch / 2 + t * 0.55], fill=red)
    dr.rectangle([x0 + cw / 2 - t * 0.55, y0, x0 + cw / 2 + t * 0.55, y0 + ch], fill=red)

    def star(cx, cy, r):
        pts = []
        for k in range(14):
            a = -np.pi / 2 + k * np.pi / 7
            rr = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
        dr.polygon(pts, fill=white)
    star(x0 + cw / 2, y0 + fh * 0.75, fh * 0.12)
    for sx, sy in ((0.75, 0.25), (0.62, 0.5), (0.75, 0.82), (0.88, 0.45)):
        star(x0 + fw * sx, y0 + fh * sy, fh * 0.07)


def seamans_hut(dr, x, yb, w, ik, night_=False):
    """Seaman's Hut: a squat granite-block hut with a gabled corrugated-iron roof and a chimney at one end."""
    wall, shade, roof = ik["hut"]
    wh = w * 0.42
    dr.rectangle([x, yb - wh, x + w, yb], fill=wall)
    dr.polygon([(x + w, yb), (x + w, yb - wh), (x + w * 1.25, yb - wh - w * 0.08), (x + w * 1.25, yb - w * 0.08)],
               fill=shade)
    dr.polygon([(x + w, yb - wh), (x + w * 1.12, yb - wh - w * 0.32), (x + w * 1.25, yb - wh - w * 0.08)], fill=shade)
    dr.polygon([(x - w * 0.05, yb - wh), (x + w, yb - wh), (x + w * 1.12, yb - wh - w * 0.32),
                (x + w * 0.08, yb - wh - w * 0.32)], fill=roof)
    dr.rectangle([x + w * 0.12, yb - wh - w * 0.45, x + w * 0.24, yb - wh - w * 0.1], fill=shade)
    win = (x + w * 0.58, yb - wh * 0.7, x + w * 0.76, yb - wh * 0.35)
    dr.rectangle([x + w * 0.22, yb - wh * 0.75, x + w * 0.36, yb], fill=ik["crack"])
    if night_:
        return [win]
    dr.rectangle(win, fill=ik["crack"])
    return []


# --------------------------------------------------------------------------------------------------- the scene
def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"

    def f(img, sc, lab, ss):
        W, H = img.size
        ik = inks(tod)
        # repaint by zone (value bands for depth): the bowl straw-gold, the dome darker grey-olive (finer scree and
        # heath, notes), the far plateau pale and cool; light/shade from the DEM tone, two steps per zone
        L0 = lab.astype(np.int32)
        terr0 = (L0 >= 1) & (L0 < T.WATER_L)
        tone0 = np.where(terr0, ((L0 - 1) // T.NH) % 3, 0)
        d0_ = np.nan_to_num(sc.dist, nan=1e9)
        arr = np.asarray(img).copy()
        for zmask, ramp in ((d0_ < 2300, ik["bowl"]), ((d0_ >= 2300) & (d0_ < 4300), ik["dome"]),
                            (d0_ >= 4300, ik["far"])):
            m = terr0 & zmask
            if zmask is not None:
                rim = ~terr0 & (L0 < T.SKY0) & zmask
                arr[rim] = np.array(ramp[1], np.uint8)          # edge hairlines between depth layers
            for tv in range(3):
                mm = m & (tone0 == tv)
                arr[mm] = np.array(ramp[min(tv, 2)], np.uint8)
        rim_all = ~terr0 & (L0 < T.SKY0)
        # sky holes under the skyline (thin slits between depth layers) count as rims too
        above = np.maximum.accumulate(terr0, axis=0)
        rim_all |= (L0 >= T.SKY0) & above
        # far-zone slits seen through gaps between the bowl and the dome (pale lines): far pixels with nearer land
        # above them in the column
        nearer = terr0 & (d0_ < 4300)
        rim_all |= terr0 & (d0_ >= 4300) & np.vstack([np.zeros((1, W), bool),
                                                      np.maximum.accumulate(nearer, axis=0)[:-1]])
        ry, rx = np.nonzero(rim_all)
        for k in (1, 2, 3, 4, 6, 9, 12):                     # rim hairlines (nan distance) take the land just below them
            yy = np.clip(ry + k, 0, H - 1)
            ok = terr0[yy, rx] & ~rim_all[yy, rx]
            arr[ry[ok], rx[ok]] = arr[yy[ok], rx[ok]]
            ry, rx = ry[~ok], rx[~ok]
        img = Image.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        L = lab.astype(np.int32)
        skym = L >= T.SKY0
        d = np.nan_to_num(sc.dist, nan=1e9)
        terr = (L >= 1) & (L < T.WATER_L)
        rng = np.random.default_rng(7)

        def ground_at(x, dist):
            col = d[:, int(np.clip(x, 0, W - 1))]
            ok = terr[:, int(np.clip(x, 0, W - 1))]
            if not ok.any():
                return H * 0.8
            rows = np.nonzero(ok)[0]
            return float(rows[np.argmin(np.abs(col[rows] - dist))])

        # (a) cumulus over the far plateau (ref-1): a belt behind the skyline at the right, clipped to the sky
        lay = mo.layer(img)
        if not is_night:
            # fast-moving cumulus (ref-1): heaped lobes on a flat grey base, lit on the sun side (no slab)
            dl = ImageDraw.Draw(lay)
            cr = np.random.default_rng(4)
            for (c0, c1, base, ht) in ((0.70, 1.04, 0.30, 0.13),):
                lobes = []
                x = c0 * W
                while x < c1 * W:
                    q = np.sin(np.pi * np.clip((x / W - c0) / (c1 - c0), 0, 1)) ** 0.6
                    r = (0.25 + 0.75 * q) * ht * H * cr.uniform(0.45, 0.7)
                    lobes.append((x, base * H - r * 0.9 - q * ht * H * 0.35, r))
                    x += r * cr.uniform(0.8, 1.1)
                cl = ik["cloud"]
                for (cx, cy, r) in lobes:
                    dl.ellipse([cx - r, cy - r, cx + r, max(cy - r + 1, min(cy + r, base * H))], fill=cl[0] + (255,))
                for (cx, cy, r) in lobes:
                    dl.ellipse([cx - r * 0.92, cy - r * 0.98, cx + r * 0.85,
                                max(cy - r + 1, min(cy + r * 0.5, base * H - 0.01 * H))], fill=cl[1] + (255,))
                for (cx, cy, r) in lobes:
                    dl.chord([cx - r * 0.75, cy - r * 0.95, cx + r * 0.9, cy + r * 0.3], 270, 360, fill=cl[2] + (255,))
        else:
            # night: a Milky Way band (soft violet stroke of flat ellipses) and the Southern Cross, right of 640
            dl = ImageDraw.Draw(lay)
            for k in range(90):
                t = k / 89
                cx, cy = (0.35 + 0.65 * t) * W, (0.05 + 0.3 * t ** 1.2) * H
                r = (0.035 + 0.012 * np.sin(t * 7)) * W
                dl.ellipse([cx - r, cy - r * 0.32, cx + r, cy + r * 0.32], fill=(70, 66, 132, 40))
            for sx, sy, r in ((0.74, 0.08, 3.2), (0.745, 0.2, 3.4), (0.70, 0.14, 2.8), (0.785, 0.13, 2.6),
                              (0.76, 0.165, 1.8)):
                rr = r * ss
                dl.polygon([(sx * W, sy * H - rr * 2), (sx * W + rr * 0.5, sy * H), (sx * W, sy * H + rr * 2),
                            (sx * W - rr * 0.5, sy * H)], fill=(246, 244, 224, 255))
                dl.polygon([(sx * W - rr * 2, sy * H), (sx * W, sy * H - rr * 0.5), (sx * W + rr * 2, sy * H),
                            (sx * W, sy * H + rr * 0.5)], fill=(246, 244, 224, 255))
        la = np.asarray(lay).copy()
        la[~skym] = 0
        lay = Image.fromarray(la)
        img = mo.mark("cumulus" if not is_night else "milky-way", lay, img,
                      dict(kind="drift", period_s=90, path=dict(dx=0.03)) if not is_night else
                      dict(kind="twinkle", period_s=5), depth="sky")
        dr = ImageDraw.Draw(img)

        # (b) mid ground: granite boulders strewn over the bowl, graded by distance (none under 4 app px wide)
        for k in range(320):
            x = rng.uniform(0, W)
            dist = rng.uniform(1200, 3400)
            y = ground_at(x, dist)
            if y > 0.9 * H:
                continue
            pxm = sc.ppx * 57.2958 / dist
            w = pxm * rng.uniform(2.5, 5.0) * 1.3
            if w < 4 * ss:
                continue
            boulder(dr, x, y + w * 0.1, w, w * 0.6, ik, seed=k)
        # c2 polish (weakest region: the flat straw bowl): mid-ground granite tors on the bowl's swells (ref-1:
        # the tor field in front of the dome), sized at their row's scale
        for k, (tx, ty, ts) in enumerate(((0.38, 0.66, 0.055), (0.71, 0.615, 0.045), (0.92, 0.645, 0.06),
                                          (0.3, 0.615, 0.04))):
            tor(dr, tx * W, ty * H, ts * H, ik, seed=40 + k)
        # the young Snowy River: a slim meandering creek on the bowl floor (frame coords; widening toward us),
        # a dark bank under it and two glints (marked)
        us = np.linspace(0, 1, 40)
        cxs = (0.26 + 0.36 * us) * W
        cys = (0.598 + 0.03 * us + 0.008 * np.sin(us * 11)) * H
        th = (0.0025 + 0.004 * us) * H
        dr.polygon([(x, y - t) for x, y, t in zip(cxs, cys, th)] +
                   [(x, y + t * 1.8) for x, y, t in zip(cxs[::-1], cys[::-1], th[::-1])], fill=ik["bowl"][0])
        dr.polygon([(x, y - t) for x, y, t in zip(cxs, cys, th)] +
                   [(x, y + t) for x, y, t in zip(cxs[::-1], cys[::-1], th[::-1])], fill=ik["creek"])
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        for u in (0.55, 0.85):
            i = int(u * 39)
            dl.rectangle([cxs[i] - th[i] * 2, cys[i] - th[i] * 0.4, cxs[i] + th[i] * 2, cys[i] + th[i] * 0.3],
                         fill=(255, 255, 250, 255))
        img = mo.mark("creek-glints", lay, img, dict(kind="glint", period_s=4), depth="water")
        dr = ImageDraw.Draw(img)
        # Seaman's Hut on the slope toward Rawson Pass (mid ground right)
        hx = 0.82 * W
        hy = ground_at(hx, 1600)
        hw = sc.ppx * 57.2958 / 1600 * 9 * 2.4
        lit = seamans_hut(dr, hx, hy, hw, ik, is_night)
        # the walkway across the bowl toward Rawson Pass: a thin dark ribbon at its distance
        # (frame coordinates on the bowl floor: angled bends, narrowing with distance, toward Rawson Pass)
        wk = [(0.47, 0.76, 0.012), (0.55, 0.70, 0.009), (0.5, 0.655, 0.007), (0.62, 0.62, 0.0055),
              (0.74, 0.59, 0.0045), (0.86, 0.565, 0.0035)]
        wp = [(cx * W, cy * H, max(2.0 * ss, w * H)) for cx, cy, w in wk]
        walkway(dr, wp, 0, ik, 0.3)
        # c3 (lead: 'bare bowl needs life'): small walkers strung along the bowl ribbon, a mob of grazing
        # kangaroos and a wombat on the straw bowl (poster licence: bigger than true at their row)
        for k, (u, hh) in enumerate(((0.15, 0.03), (0.32, 0.026), (0.55, 0.022), (0.7, 0.019), (0.86, 0.016))):
            i = min(len(wp) - 2, int(u * (len(wp) - 1)))
            t = u * (len(wp) - 1) - i
            px = wp[i][0] + (wp[i + 1][0] - wp[i][0]) * t
            py = wp[i][1] + (wp[i + 1][1] - wp[i][1]) * t - wp[i][2] * 0.4
            life.person(img, px, py, hh * H, ik["coat"][k % 2], pack=ik["coat"][(k + 1) % 2], face=1)
        for k, (u, v, s, fc) in enumerate(((0.33, 0.70, 0.04, 1), (0.37, 0.705, 0.034, -1), (0.31, 0.71, 0.028, 1),
                                          (0.8, 0.66, 0.03, -1), (0.66, 0.685, 0.032, 1))):
            kangaroo(dr, u * W, v * H, s * H, ik, face=fc)
        wombat(dr, 0.6 * W, 0.735 * H, 0.025 * H, ik, face=-1)
        dr = ImageDraw.Draw(img)
        # (c) the near knoll (foreground brought up): olive snow grass, lit top band, tors, snow gums at the left
        def top(x):
            u = x / W
            return H * (0.83 - 0.12 * np.exp(-((u - 0.04) / 0.16) ** 2) + 0.012 * np.sin(u * 9))
        xs = np.linspace(0, W, 80)
        poly = [(x, top(x)) for x in xs] + [(W, H), (0, H)]
        kn = ik["knoll"]
        dr.polygon(poly, fill=kn[1])
        dr.polygon([(x, top(x)) for x in xs] + [(x, top(x) + 0.018 * H) for x in xs[::-1]], fill=kn[2])
        dr.polygon([(x, top(x) + 0.09 * H + 0.01 * H * np.sin(x / W * 13)) for x in xs] + [(W, H), (0, H)], fill=kn[0])
        # snow gums on the knoll's left crown
        snow_gum(dr, 0.05 * W, top(0.05 * W) + 0.01 * H, 0.42 * H, ik, seed=3, lean=1)
        snow_gum(dr, 0.17 * W, top(0.17 * W) + 0.012 * H, 0.3 * H, ik, seed=5, lean=1)
        # tors and boulders on the knoll
        tor(dr, 0.3 * W, top(0.3 * W) + 0.02 * H, 0.09 * H, ik, seed=2)
        tor(dr, 0.9 * W, top(0.9 * W) + 0.03 * H, 0.12 * H, ik, seed=4)
        for k, (bx, bw) in enumerate(((0.37, 0.04), (0.72, 0.03), (0.78, 0.05), (0.98, 0.04), (0.24, 0.03))):
            boulder(dr, bx * W, top(bx * W) + 0.03 * H, bw * W, bw * W * 0.6, ik, seed=20 + k)
        herbs(dr, 0.2 * W, W, lambda x: top(x) + 0.02 * H, 2.0 * ss, ik, rng, 46)
        # the walkway on the knoll: in from the bottom edge, angled bends, onto the ribbon across the bowl
        near = [(0.62 * W, 1.02 * H, 0.06 * H), (0.58 * W, 0.93 * H, 0.04 * H), (0.53 * W, top(0.53 * W) + 0.03 * H,
                0.022 * H), (0.5 * W, top(0.5 * W) + 0.012 * H, 0.016 * H)]
        walkway(dr, near, 0, ik, 0.35)
        # the lookout flag on the knoll's crown
        au_flag(dr, 0.24 * W, top(0.24 * W) + 0.02 * H, 0.16 * H, ik)
        # (d) life (moving ones marked): walkers on the walkway; wombat; kangaroo on the knoll; rosellas
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        heads = []
        for k, (t, hh) in enumerate(((0.35, 0.07), (0.7, 0.045))):
            px = near[1][0] + (near[2][0] - near[1][0]) * t
            py = near[1][1] + (near[2][1] - near[1][1]) * t - near[1][2] * 0.3
            life.person(lay, px, py, hh * H, ik["coat"][k], pack=ik["coat"][1 - k], face=1)
            heads.append((px, py - hh * H * 0.92))
        img = mo.mark("walkers", lay, img, dict(kind="cross", period_s=40, path=[[0.6, 0.93], [0.52, 0.8]]),
                      depth="foreground")
        dr = ImageDraw.Draw(img)
        wombat(dr, 0.42 * W, 0.955 * H, 0.045 * H, ik, face=1)
        kangaroo(dr, 0.79 * W, top(0.79 * W) + 0.01 * H, 0.085 * H, ik, face=-1)
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        rosella(dl, 0.11 * W, top(0.05 * W) - 0.29 * H, 0.012 * H, ik, face=1)
        rosella(dl, 0.155 * W, top(0.17 * W) - 0.22 * H, 0.011 * H, ik, face=-1)
        img = mo.mark("rosellas", lay, img, dict(kind="bob", period_s=6, amplitude_px=3), depth="foreground")
        dr = ImageDraw.Draw(img)
        if not is_night:
            lay = mo.layer(img)
            for bx, by, bs in ((0.84, 0.12, 14), (0.89, 0.15, 10)):            # wedge-tailed eagles
                life.bird(lay, bx * W, by * H, bs * ss, (44, 40, 40))
            img = mo.mark("eagles", lay, img, dict(kind="cross", period_s=30, path=[[0.75, 0.2], [1.05, 0.1]]),
                          depth="sky")
        else:
            # headlamps of the walkers and the hut's window: warm points with flat glows
            lay = mo.layer(img)
            dl = ImageDraw.Draw(lay)
            for (px, py) in heads:
                r = 0.006 * H
                dl.ellipse([px - 3 * r, py - 2 * r, px + 3 * r, py + 2 * r], fill=night.GLOW + (150,)
                           if len(night.GLOW) == 3 else night.GLOW)
                dl.ellipse([px - r, py - r, px + r, py + r], fill=night.WINDOW + (255,)
                           if len(night.WINDOW) == 3 else night.WINDOW)
            img = mo.mark("headlamps", lay, img, dict(kind="twinkle", period_s=3), depth="foreground")
            if lit:
                night.glows(img, lit)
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
            T.render(sc, st, LAND, (1280, 820), 1, f"{out}/{PEAK}-fast-{hour}.png", extras(st, motion.Motion(PEAK, hour)))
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
