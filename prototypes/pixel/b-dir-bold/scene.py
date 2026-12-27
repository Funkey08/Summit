"""Mt. Fuji from Lake Kawaguchi -- b-dir-bold pixel direction.

Chunky native canvas 256x164 (x5 = 1280x820), one strict 16-entry palette shared by noon and
night (time of day = palette swap of the same index image, plus a small night overlay of stars,
moon and its glitter), ordered (Bayer) dithering as a deliberate texture on sky, treeline and
water, selective 1px ink outlines on near objects only, and the Sakasa-Fuji composition: the
horizon sits near mid-frame and the full-height mirror of the cone fills the lower half.

Run:  uv run --with pillow --with numpy python scene.py OUTDIR [--loop FRAMESDIR]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

W, H, S = 256, 164, 5          # native canvas, integer scale -> 1280x820
HY = 88                        # waterline row (far shore meets the lake)
BANK = 151                     # top of the near bank (lowest water row is BANK-1)
FPS, SECONDS = 12, 8
NFR = FPS * SECONDS            # 96 frames, loop period

# ---- palette: 16 indices, two keyframes (same pixels, swapped colours) ----------------------
#  0 ink        1 deep/forest  2 cone scoria  3 cone light   4 snow shade   5 snow / cloud
#  6 sky deep   7 sky mid      8 sky low      9 water deep  10 water mid   11 shore hill
# 12 straw      13 straw light 14 maple       15 lamp/window
NOON = ["#1a1730", "#303a70", "#4b589a", "#6a7bb8", "#a8b7e2", "#f6f3ea",
        "#1f4fc0", "#3a78dc", "#86b6f0", "#173a7a", "#2c63ad", "#22343a",
        "#b9813a", "#e7c17a", "#c63c2c", "#efe2c4"]
NIGHT = ["#06070e", "#141936", "#20284f", "#2f3a6a", "#6f7aa6", "#d8ddef",
         "#070b22", "#0e1638", "#1b2756", "#060a1e", "#111b42", "#0b111c",
         "#3d3550", "#5f5878", "#3a1a2a", "#ffc65a"]


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


PAL = {"noon": [hexrgb(c) for c in NOON], "night": [hexrgb(c) for c in NIGHT]}

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
BAY = np.tile(BAYER4, (H // 4 + 1, W // 4 + 1))[:H, :W]
YY, XX = np.mgrid[0:H, 0:W]
TAU = 2 * math.pi


def h01(*a):
    """Deterministic hash -> [0,1)."""
    v = 0
    for x in a:
        v = (v * 1103515245 + int(x) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 0x5bd1e995) & 0xFFFFFFFF
    v ^= v >> 15
    return (v & 0xFFFFFF) / float(0x1000000)


# ---- geometry from extension/data/mountains/fuji.json -------------------------------------
M = json.load(open(os.path.join(REPO, "extension/data/mountains/fuji.json")))
P = M["projection"]


def frame_x(nx):
    # native column centre -> 1600-wide frame x (app crop = frame * 0.911, centred, /5 native)
    return ((nx + 0.5) * S + (1600 * 0.911 - 1280) / 2) / 0.911


def native_y(fy):
    return HY - (P["horizonY"] - fy) * 0.911 / S


def sample(arr, nx):
    fx = frame_x(nx) / 4.0
    i = max(0, min(399, int(fx)))
    f = fx - i
    a, b = arr[i], arr[i + 1]
    if a is None or b is None:
        return None
    return a * (1 - f) + b * f


RIDGE = np.array([native_y(sample(M["layers"][M["peakLayer"]]["ridge"], x)) for x in range(W)])
HILL = np.array([native_y(sample(M["layers"][3]["ridge"], x)) for x in range(W)])
SUMMIT_X = int(np.argmin(RIDGE))
SUMMIT_Y = RIDGE.min()
CONE_H = HY - SUMMIT_Y                 # rows for 2946 m of relief


def elev_row(m):
    return HY - (m - 830) / (3776 - 830) * CONE_H


# fuji.json has no snow block; late-November cap (ref-5: top third, to ~2,650 m), which is a
# near-level line on the cone seen from 18 km, frayed below
SNOWL = np.array([elev_row(2650) if RIDGE[x] < elev_row(2650) else -1 for x in range(W)])


# ---- static upper scene (sky excluded) ----------------------------------------------------
def build_land():
    """Index image of everything above the waterline except sky and clouds; -1 = sky."""
    img = -np.ones((H, W), dtype=np.int16)
    top = np.ceil(RIDGE).astype(int)
    # a lone 1px spike on the rim reads as an antenna at this scale: level it into the rim
    for x in range(1, W - 1):
        if top[x] < top[x - 1] and top[x] < top[x + 1]:
            top[x] = min(top[x - 1], top[x + 1])
    tree_y = elev_row(2500)
    for x in range(W):
        for y in range(top[x], HY):
            # treeline: ordered dither from scoria (2) into forest (1), ragged by column
            t = (y - (tree_y + 3 * (h01(x // 3, 7) - 0.5))) / 6.0
            img[y, x] = 1 if t > BAY[y, x] else 2
            # haze at the cone's foot: the forest skirt lifts back towards scoria blue (ref-2)
            hz = (y - (HY - 14)) / 16.0
            if img[y, x] == 1 and hz > BAY[y, x]:
                img[y, x] = 2
        # ridge line catches a little light on the west (right) flank
        if x > SUMMIT_X + 2:
            img[top[x], x] = 3
    # radial ridges on the scoria: faint 3 lines (calm, few)
    for k, ang in enumerate([-0.62, -0.30, 0.22, 0.48, 0.80]):
        x0 = SUMMIT_X + (k - 2) * 2
        for y in range(int(SUMMIT_Y) + 6, int(tree_y) - 2):
            x = int(round(x0 + ang * (y - SUMMIT_Y) * 1.6))
            if 0 <= x < W and img[y, x] == 2 and h01(x, y, 3) > 0.25:
                img[y, x] = 3
    # snow cap: from the ridge down to a frayed lower edge; gullies run radially from the rim
    # (ref-2, ref-5): a few shade lines inside the cap, continued below it as thin white fingers
    for x in range(W):
        if SNOWL[x] < 0:
            continue
        low = SNOWL[x] + 2.0 * (h01(x // 2, 11) - 0.5) + 1.5 * (h01(x // 4, 12) - 0.5)
        for y in range(top[x], int(round(low)) + 1):
            if y < HY:
                img[y, x] = 5
    gullies = [(-19, 7), (-6, 4), (8, 8), (24, 4)]
    for (off, flen) in gullies:
        x0, y0 = SUMMIT_X + off * 0.3, SUMMIT_Y + 7
        cx = SUMMIT_X + off
        y1 = SNOWL[int(min(W - 1, max(0, cx)))] if SNOWL[int(min(W - 1, max(0, cx)))] > 0 else elev_row(2650)
        y2 = y1 + flen
        n = int(y2 - y0) + 1
        for i in range(n + 1):
            y = int(round(y0 + (y2 - y0) * i / n))
            x = int(round(x0 + (cx + (y2 - y1) * off / 60.0 - x0) * i / n))
            if not (0 <= x < W and top[x] < y < HY):
                continue
            if y <= y1 - 1:
                if img[y, x] == 5 and y > top[x] + 2 and h01(off, y // 2) > 0.3:
                    img[y, x] = 4
            else:
                img[y, x] = 5
                if x + 1 < W and img[y, x + 1] in (1, 2, 3) and y < y2 - 1:
                    img[y, x + 1] = 4
    # snow shading: the cap's lowest pixel per column is shade (it sits in the gully shadow)
    for x in range(W):
        ys = np.where(img[:, x] == 5)[0]
        if len(ys) and ys[-1] - top[x] > 3 and h01(x, 13) > 0.4:
            img[ys[-1], x] = 4
    # rim: the flat top reads as a short level line with tiny bumps (crater peaks)
    for x in range(SUMMIT_X - 4, SUMMIT_X + 5):
        if img[top[x], x] == 5 and h01(x, 99) > 0.6:
            img[top[x], x] = 4
    # far-shore wooded knolls (layer 3) with deciduous crown bumps, dark
    for x in range(W):
        hy = HY - 0.5 * (HY - HILL[x]) - (1 if h01(x // 2, 5) > 0.55 else 0) - (1 if h01(x // 3, 6) > 0.8 else 0)
        for y in range(int(math.ceil(hy)), HY):
            img[y, x] = 11
    # shoreline: a low embankment row and lakeside trees in the gaps
    img[HY - 1, :] = 1
    for x in range(W):
        if h01(x // 2, 21) > 0.62:
            img[HY - 2, x] = 11
            if h01(x, 22) > 0.5:
                img[HY - 3, x] = 11
    # town: clusters (denser east = left, the onsen town), hotels among houses
    clusters = [(4, 20, 0), (26, 56, 2), (62, 80, 1), (86, 96, 0), (178, 192, 1), (210, 222, 0), (236, 244, 0)]
    for (a, b, hot) in clusters:
        x = a
        while x < b:
            r = h01(x, 31)
            if hot and r > 0.5:           # hotel: 3-5 wide, 4-6 rows, windows in rows
                w = 3 + int(h01(x, 32) * 3)
                hgt = 4 + int(h01(x, 33) * 3)
                hot -= 1
                for xx in range(x, min(x + w, W)):
                    for yy in range(HY - 1 - hgt, HY - 1):
                        rel = yy - (HY - 1 - hgt)
                        if rel == 0:
                            img[yy, xx] = 1
                        else:
                            win = (rel % 2 == 0) and (xx - x) % 2 == 0 and h01(xx, yy) > 0.25
                            img[yy, xx] = 15 if win else 4
                x += w + 1 + int(h01(x, 34) * 2)
            else:                         # house: 2-3 wide, roof + wall
                w = 2 + int(h01(x, 35) * 2)
                for xx in range(x, min(x + w, W)):
                    img[HY - 3, xx] = 2
                    img[HY - 2, xx] = 15 if h01(xx, 36) > 0.55 else 3
                x += w + 1 + int(h01(x, 37) * 3)
    # Natural Living Center clock tower is on the near shore (behind the viewer); not drawn.
    return img


LAND = build_land()


# ---- sky -------------------------------------------------------------------------------------
def sky():
    v = YY / float(HY)                                    # 0 top .. 1 horizon
    lvl = np.clip(v * 2.6 - 0.35, 0, 2)                   # 6 -> 7 -> 8
    base = np.floor(lvl).astype(int)
    frac = np.clip((lvl - base - 0.3) * 2.6, 0, 1)        # flat bands, narrow dithered seams
    out = 6 + base + (frac > BAY)
    return np.clip(out, 6, 8)


SKY = sky()


# ---- clouds (hard-edged, seamless) ------------------------------------------------------------
def puff(img, cx, cy, blobs, t, seed):
    """Cumulus puff: union of discs, flat shaded underside; edges boil with the loop."""
    m = np.zeros((H, W), bool)
    for i, (dx, dy, r) in enumerate(blobs):
        rr = r + 0.7 * math.sin(TAU * t + h01(seed, i) * TAU)
        m |= (XX - (cx + dx)) ** 2 + ((YY - (cy + dy)) * 1.35) ** 2 <= rr * rr
    m &= YY <= cy + 2
    shade = m & ~np.roll(m, 2, axis=0) | (m & (YY >= cy + 1))
    img[m] = 5
    img[m & (YY >= cy + 1)] = 4
    return m


def drift_band(img, t):
    """High altocumulus cloudlets drifting west->east... no: east wind is rare; they drift
    right->left (westerlies push them east = screen left). Period 64 px per loop, envelope
    makes them form at one end and dissolve at the other (hard threshold, no blending)."""
    xs = (XX + 64 * t) % 64
    d = np.zeros((H, W))
    for (px, py, rx, ry) in [(8, 7, 9, 1.8), (27, 4, 6, 1.5), (42, 9, 10, 2.0), (57, 5, 5, 1.4),
                             (5, 5.6, 4, 1.3), (45, 7.4, 4.5, 1.4), (39, 8, 3, 1.2), (29, 2.8, 2.5, 1.0)]:
        d = np.maximum(d, 1 - ((xs - px) / rx) ** 2 - ((YY - py) / ry) ** 2)
    env = np.clip(1 - np.abs(XX - 52) / 54.0, 0, 1)
    m = (d * env > 0.18) & (YY < 14)
    img[m] = 5
    under = m & ~np.roll(m, -1, axis=0)
    img[under] = 4


# ---- near objects -------------------------------------------------------------------------
def maple(img, ox, oy, scale, seed, flip=False):
    """Japanese maple: wide layered umbrella of scarlet leaf pads on a dark trunk, 1px ink outline
    (outlines on near objects only)."""
    m = np.zeros((H, W), np.int16)  # 0 none, 1 trunk, 2 leaf dark, 3 leaf mid, 4 leaf light
    sgn = -1 if flip else 1
    # trunk + 3 boughs
    def line(x0, y0, x1, y1, w):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            y = y0 + (y1 - y0) * i / n
            for k in range(w):
                xi, yi = int(round(x)) + k, int(round(y))
                if 0 <= xi < W and 0 <= yi < H:
                    m[yi, xi] = 1
    line(ox, oy, ox + sgn * 2 * scale, oy - 14 * scale, 2)
    tops = []
    for i, (bx, by) in enumerate([(-10, -20), (6, -24), (14, -16), (-2, -28)]):
        tx, ty = ox + sgn * (2 + bx) * scale, oy + by * scale
        line(ox + sgn * 2 * scale, oy - 12 * scale, tx, ty, 1)
        tops.append((tx, ty))
    # layered pads: flat-bottomed ellipses (umbrella tiers)
    pads = []
    for i, (tx, ty) in enumerate(tops):
        for j in range(3):
            px = tx + (h01(seed, i, j) - 0.5) * 12 * scale
            py = ty + (h01(seed, j, i, 2) - 0.7) * 5 * scale
            rx = (7 + 5 * h01(seed, i, j, 3)) * scale
            ry = (2.6 + 1.2 * h01(seed, i, j, 4)) * scale
            pads.append((px, py, rx, ry))
    for (px, py, rx, ry) in pads:
        # each tier is a cluster of small leaf clumps (not one disc): lit top-left, dark under
        for c in range(int(5 + rx / 2)):
            cx = px + (h01(seed, px, c) - 0.5) * 2 * rx * 0.85
            cy = py + (h01(seed, py, c, 5) - 0.5) * 2 * ry * 0.6
            r = (1.6 + 1.6 * h01(seed, c, 6)) * scale
            e = ((XX - cx) ** 2 + ((YY - cy) * 1.5) ** 2) <= r * r
            m[e & (m == 0)] = 3
            m[e & (m == 1)] = 3
            lit = e & ((XX - cx + r * 0.5) ** 2 + ((YY - cy + r * 0.55) * 1.5) ** 2 <= (r * 0.32) ** 2)
            if h01(seed, c, px) > 0.45:
                m[lit] = 4
            dark = e & (YY >= cy + r / 1.5 - 1) & (m != 4)
            m[dark] = 2
    region = m > 0
    # selective outline: ink around the whole tree silhouette
    ring = np.zeros_like(region)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring |= np.roll(np.roll(region, dy, 0), dx, 1)
    ring &= ~region
    img[ring] = 0
    img[m == 1] = 0
    img[m == 2] = 1
    img[m == 3] = 14
    img[m == 4] = 13
    return ring


def bank(img):
    """Near bank: low grassy promenade edge, darkest band, with an ink lip at the water."""
    edge = BANK + np.round(1.2 * np.sin(XX[0] / 9.0) + 0.8 * np.sin(XX[0] / 3.7 + 1)).astype(int)
    for x in range(W):
        e = edge[x]
        img[e, x] = 0                                     # ink lip (near object outline)
        img[e + 1:, x] = 1
        for y in range(e + 1, H):
            if (y - e) > 4 and BAY[y, x] > 0.85:
                img[y, x] = 0
    return edge


REEDS = []
# susuki / reed clumps: denser at the corners and right of centre (ref-4, ref-5), each clump a
# fan of blades of different heights, so the bank never reads as a fence
for c in range(34):
    cx = h01(c, 40) * W
    side = abs(cx - 128) / 128.0
    if h01(c, 46) > 0.35 + 0.65 * side:
        continue
    nb = 3 + int(h01(c, 47) * 4)
    tall = 9 + 13 * h01(c, 43) * (0.5 + 0.5 * side)
    for b in range(nb):
        x = cx + (b - nb / 2.0) * 2.2 + (h01(c, b, 41) - 0.5) * 2
        lean = (b - nb / 2.0) * 1.4
        REEDS.append((x, tall * (0.55 + 0.45 * h01(c, b, 42)), h01(c, 44), h01(c, b, 45) > 0.35, lean))
for i in range(60):                                      # short grass along the whole bank
    REEDS.append((h01(i, 48) * W, 2 + 3 * h01(i, 49), h01(i, 50), False, 0.0))


def reeds(img, edge, t):
    for (x0, hgt, ph, plume, lean) in REEDS:
        base_x = int(x0)
        by = edge[min(W - 1, base_x)] + 2
        sway = lean + 1.8 * math.sin(TAU * (t + ph * 0.35) + x0 / 24.0) + 0.6 * math.sin(TAU * 2 * t + ph * 6)
        sway *= min(1.0, hgt / 12.0)
        n = int(hgt)
        for k in range(n + 1):
            f = k / max(n, 1)
            x = int(round(x0 + sway * f * f))
            y = by - k
            if 0 <= x < W and 0 <= y < H:
                img[y, x] = 13 if (plume and k >= n - 3) else 12
        if plume:                                         # buff plume leans with the wind
            tx = int(round(x0 + sway)); ty = by - n
            for (dx, dy) in ((1, 1),):
                xx = tx + (dx if sway >= 0 else -dx)
                if 0 <= xx < W and 0 <= ty + dy < H:
                    img[ty + dy, xx] = 13


def birds(img, t, night):
    if night:
        return
    for k, (dx, dy) in enumerate([(0, 0), (-5, -2), (-9, 1)]):
        x = int(round(-20 + (W + 40) * t)) + dx
        y = 30 + dy + int(round(1.5 * math.sin(TAU * t * 2 + k)))
        up = ((int(t * NFR) + k * 2) // 3) % 2 == 0
        pts = [(0, 0), (-1, -1 if up else 0), (1, -1 if up else 0), (-2, -1 if up else 1), (2, -1 if up else 1)]
        for (px, py) in pts:
            if 0 <= x + px < W and 0 <= y + py < H:
                img[y + py, x + px] = 0


# ---- compose ------------------------------------------------------------------------------
OUTLINE = {}
DARKER = {5: 4, 4: 3, 3: 2, 2: 1, 1: 9, 0: 0, 6: 9, 7: 10, 8: 7, 11: 1, 15: 15, 13: 12, 12: 1,
          14: 1, 9: 9, 10: 9}


def compose(t, night):
    img = SKY.copy()
    drift_band(img, t)
    # one cumulus on the east (left) flank at ~2,000-3,000 m straddling the skyline (ref-2),
    # one small puff over the west flank
    puff(img, 56, 52, [(-11, 1, 4), (-5, -2, 5), (2, -4, 6), (9, -2, 5), (15, 1, 3.5)], t, 1)
    puff(img, 226, 46, [(-5, 0, 3), (0, -2, 4), (5, -1, 3)], t, 3)
    if night:
        img[(img == 5) | (img == 4)] = 7                  # no daytime puffs at night (clear sky)
        stars(img, t)
    land = LAND >= 0
    # puffs sit on the flanks: in front of the cone (2,000-3,000 m), behind the far-shore hills
    cl = (img == 5) | (img == 4)
    upper = np.where(land, LAND, img)
    cone = (LAND >= 1) & (LAND <= 5) & (YY < HY - 6)
    upper[cl & cone] = img[cl & cone]
    if night:
        moon(upper)
    # water: full-height mirror, darkened one ramp step on a checker (ordered texture),
    # broken by integer ripple shifts that grow towards the viewer
    out = upper.copy()
    for y in range(HY, BANK + 3):
        d = y - HY
        src = HY - 1 - d
        if src < 0:
            src = 0
        amp = 0.25 + 1.6 * (d / float(BANK - HY)) ** 1.3
        if d < 6:
            amp = 0.0                                     # glassy strip under the far shore
        row = upper[src].copy()
        shift = np.round(amp * np.sin(TAU * (t * 2) + d * 0.85 + XX[0] / 31.0)).astype(int)
        cols = np.clip(XX[0] + shift, 0, W - 1)
        row = row[cols]
        dk = np.vectorize(DARKER.get)(row)
        chk = np.full(W, (y % 2 == 1) and d > 2)        # scanline texture: every other row darker
        row = np.where(chk | (row >= 6) & (row <= 8) | (row == 11), dk, row)
        out[y] = row
    # wind lines and shimmer: short horizontal dashes travelling along some rows (period 32)
    for y in range(HY + 2, BANK + 2):
        r = h01(y, 51)
        if r < 0.45:
            continue
        per = 32
        vel = 1 if r > 0.7 else -1
        ph = (XX[0] - vel * per * t + h01(y, 52) * per) % per
        ln = 2 + int(h01(y, 53) * 5)
        dash = ph < ln
        col = 8 if (y - HY) > 18 and r > 0.8 else (10 if not night else 10)
        out[y][dash & (out[y] != 15)] = col
    if night:
        glitter(out, t)
    else:
        sparkle(out, t)
    edge = bank(out)
    ring = np.zeros((H, W), bool)
    ring[edge, XX[0]] = True                              # bank lip
    ring |= maple(out, 10, 160, 1.15, 7)
    ring |= maple(out, 247, 162, 0.85, 3, flip=True)
    OUTLINE["mask"] = ring
    reeds(out, edge, t)
    birds(out, t, night)
    return out


def stars(img, t):
    for i in range(70):
        x = int(h01(i, 61) * W); y = int(h01(i, 62) * (HY - 20))
        if img[y, x] not in (6, 7):
            continue
        tw = math.sin(TAU * (t * (1 + i % 3)) + i)
        img[y, x] = 5 if tw > -0.3 else 4


MOON = (44, 12)


def moon(img):
    cx, cy = MOON
    m = (XX - cx) ** 2 + (YY - cy) ** 2 <= 6.5
    img[m & (img >= 6) & (img <= 8)] = 5
    img[m & ((XX - cx + 1) ** 2 + (YY - cy + 1) ** 2 <= 1)] = 4


def glitter(out, t):
    cx = MOON[0]
    for y in range(HY + 1, BANK + 1):
        d = y - HY
        half = 1 + d // 9
        for x in range(cx - half, cx + half + 1):
            if 0 <= x < W:
                v = h01(x, y, (int(round(t * NFR)) % NFR) // 3 + (x * 7 + y) % 4)
                if v > 0.68 + 0.2 * (1 - d / float(BANK - HY)):
                    out[y, x] = 5 if v > 0.85 else 4


def sparkle(out, t):
    # sun is above the frame (low winter noon sun stands ~31 deg up, due south): only scattered
    # chop sparkles in the near water, blinking on a 4-frame cycle
    f = int(t * NFR)
    for i in range(36):
        x = int(h01(i, 71) * W); y = BANK - 2 - int(h01(i, 72) * 22)
        if ((f // 3) + i) % 4 == 0:
            out[y, x] = 5


# ---- output -------------------------------------------------------------------------------
def save(idx, pal, path, scale=S):
    im = Image.fromarray(idx.astype(np.uint8), "P")
    flat = []
    for c in pal:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    if scale != 1:
        im = im.resize((W * scale, H * scale), Image.NEAREST)
    im.save(path)
    return im


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    noon = compose(0.0, False)
    night = compose(0.0, True)
    save(noon, PAL["noon"], os.path.join(out, "fuji-h12.00-app.png"))
    save(night, PAL["night"], os.path.join(out, "fuji-h21.00-app.png"))
    save(noon, PAL["noon"], os.path.join(out, "fuji-h12.00-native.png"), 1)
    save(night, PAL["night"], os.path.join(out, "fuji-h21.00-native.png"), 1)
    if "--loop" in sys.argv:
        fd = sys.argv[sys.argv.index("--loop") + 1]
        os.makedirs(fd, exist_ok=True)
        which = "night" if "--night" in sys.argv else "noon"
        for f in range(NFR):
            fr = compose(f / NFR, which == "night")
            save(fr, PAL[which], os.path.join(fd, "%04d.png" % f), S)
    print("summit", SUMMIT_X, round(SUMMIT_Y, 1), "hill", round(HILL.min(), 1), "tree", round(elev_row(2500), 1))


if __name__ == "__main__":
    main()
