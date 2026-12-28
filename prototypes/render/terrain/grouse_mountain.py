"""Grouse Mountain from Brockton Point, Stanley Park, Vancouver, on the terrain set's library (STYLE.md).

references/grouse-mountain/notes.md + ref-1..6: the North Shore mountains as one dark blue-green conifer wall
rising straight out of Burrard Inlet; Grouse a broad rounded dome in the middle with pale ski-run stripes and the
Skyride gondola line, Crown Mountain's jagged top to the left, Mount Fromme's flat ridge to the right; in winter
the top 400-600 m white with snow on the trees; the lower slopes a speckle of two-storey timber houses among
Douglas-firs and redcedars up to ~400 m; a low industrial waterfront (Vancouver Wharves' yellow sulphur piles,
warehouses, St Paul's twin white spires); the inlet steel-blue with freighters, the SeaBus, a float plane and
sailboats; in front, the Stanley Park seawall, a mown lawn, the Brockton Point lighthouse (white square tower,
red lantern: the one hero landmark) and redcedars, a carved totem pole.

Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \
     --with scipy --with tifffile --with imagecodecs --with pyproj python grouse_mountain.py [app] [wall] [probe]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, sky, water  # noqa: E402,F401
from tlib import grain  # noqa: E402

PEAK = "grouse-mountain"
CULTURE = "north_american"
SUN = "left"                   # winter noon sun from the south-south-west, behind-left of the viewer (rakes the faces)

FRAME = dict(fov=27.0, exag=1.15, summit_x=0.68, summit_y=0.30, dmax_km=40, d0=40.0)

LAND = dict(
    treeline=1600, forest_slope=60, grass_slope=0, grass_below=0,
    # winter (the ski season, Dec-Apr): the top ~400 m white with snow on the trees (ref-1, ref-2)
    snow=dict(line=1040, amp=150, wavelength_m=700, slope_lo=30, slope_max=58, slope_m_per_deg=14,
              sun_az=200, aspect_m=80, seed=11),
    haze_km=[6.0, 11.0, 16.0], lake_tol=1.5, lake_max_m=9000, mode=9, min_area=900,
    forest_smooth=dict(k=0.02, thr=0.5),
    shade_clean=dict(area=0.006, lit_area=0.003),
)
MATS = dict(snow="snow", rock="rock_granite", forest="forest_cedar", grass="forest_cedar")


def day_style(tod="noon"):
    return dict(
        sun_az=205, sun_alt=22 if tod == "noon" else 6, tone_edges=[0.5, 0.82],
        sky_grad=[(232, 234, 228), (186, 210, 230), (120, 164, 212), (70, 116, 188)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(232, 234, 228)] * 8, haze=(170, 190, 214), haze_amt=[0.0, 0.16, 0.3, 0.46], snow_haze=0.15,
        pal=P.style_pal(tod, **MATS),
        water=P.RAMPS[tod]["water_sea"][1], water_mix=0.8, water_dark=0.96, ripple=(214, 228, 238),
        ripple_every=70, tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=70, moon=(0.0, 20.0, 10.0), moon_xy=(0.86, 0.13),
                       moon_path_style="shimmer"), moon_light=False, tod="night")
DUSK = dict(day_style("dusk"),
            sky_grad=[(250, 206, 168), (236, 172, 168), (160, 146, 190), (84, 96, 168)], sky_stops=[0, 0.15, 0.5, 1],
            haze=(200, 166, 184), sun_az=235, shadow_below=700, shadow_amp=60, shadow_tilt=-120)
# the valley in the earth's shadow under the pink snow: violet-blue conifer slopes, not a grey slab
DUSK["pal"] = dict(DUSK["pal"], forest=[(56, 56, 92), (76, 74, 110), (102, 96, 124)],
                   grass=[(56, 56, 92), (76, 74, 110), (102, 96, 124)])


# ------------------------------------------------------------------ helpers
def far_shore(lab):
    wat = lab == T.WATER_L
    H, W = wat.shape
    has = wat.any(axis=0)
    top = np.where(has, wat.argmax(axis=0), -1)
    med = int(np.median(top[has])) if has.any() else int(0.7 * H)
    top = np.where(top < 0, med, top)
    from scipy.ndimage import median_filter, uniform_filter1d
    top = median_filter(top, size=41, mode="nearest")
    return uniform_filter1d(top.astype(float), size=25, mode="nearest"), med


def _vnoise(H, W, cell_y, cell_x, seed):
    """2-D value noise (grid + bilinear, smoothstep), values 0..1, shape (H, W)."""
    from scipy.ndimage import zoom
    rng = np.random.default_rng(seed)
    gy, gx = int(H / cell_y) + 3, int(W / cell_x) + 3
    g = rng.random((gy, gx)).astype(np.float32)
    z = zoom(g, (cell_y, cell_x), order=1)[:H, :W]
    return z * z * (3 - 2 * z)


def mountain_structure(img, sc, lab, tod, s):
    """Cycle 2 (fault: 'the mid mountain is a broad flat forest, the snow cap one flat band'). Repaint at label
    level, with inks read from the print (no new inks):
    - forest: Douglas-fir / western hemlock STANDS (middle band: stands, never single trees): lit stands on the
      sun side of each fall-line rib, shade stands in the hollows, dark gullies down the fall lines from the
      summit (fan, converging up), all in the cedar ramp's three tones;
    - snow: the ski area is snowy forest with white runs between (ref-1/2): frosted stands (the snow's shade ink)
      in strips down the lower half of the cap, real runs left white (The Cut under the summit, Peak/Blueberry
      runs on the dome), and a ragged frosted edge where forest spires rise into the snow.
    Tones are box-voted afterwards so no shape falls under the grain."""
    W, H = img.size
    arr = np.asarray(img).copy()
    terr = (lab >= 1) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = (v // T.NH) // 3
    tone = (v // T.NH) % 3
    hz = v % T.NH
    d = np.nan_to_num(sc.dist, nan=1e12)
    h = np.nan_to_num(sc.h, nan=0)
    ink = {}
    for m_ in (T.SNOW, T.FOREST):
        for t in range(3):
            for z in range(T.NH):
                sel = terr & (mat == m_) & (tone == t) & (hz == z)
                if sel.sum() > 40:
                    ys, xs = np.nonzero(sel)
                    vals, cnt = np.unique(arr[ys, xs, :3].reshape(-1, 3), axis=0, return_counts=True)
                    ink[(m_, t, z)] = vals[cnt.argmax()]
    sx = sc.summit_x * W
    sy = float(np.argmax(terr[:, int(sx)])) if terr[:, int(sx)].any() else 0.25 * H
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dy = np.clip(yy - sy, 1, None)
    Lf = 260 * s
    xr = sx + (xx - sx) / (1 + dy / Lf)
    xq = np.floor(xr / (2 * s)) * 2 * s                               # 2-px quantized: no 1-px combing
    n1 = _vnoise(H, W, 26 * s, 40 * s, 7)                              # stand patches
    nf = _vnoise(H, W, 60 * s, 14 * s, 9)                              # fall-line strips (tall cells)
    # sample the strip noise in fan coordinates so strips follow the fall lines
    xi = np.clip((xq - xq.min()).astype(np.int32), 0, W - 1)
    yi = np.clip(yy.astype(np.int32), 0, H - 1)
    strip = nf[yi, xi]
    forest = terr & (mat == T.FOREST) & (d > 3000)
    snow = terr & (mat == T.SNOW)
    t2 = tone.copy()
    # forest stands: lit on the ribs, shade in the hollows, dark gullies
    near = np.abs(xx - sx) < (250 + 220 * n1) * s                    # the Grouse face only; ragged by stand noise
    f_lit = forest & near & (strip > 0.62) & (n1 > 0.35)
    f_sh = forest & near & ((strip < 0.30) | (n1 < 0.18))
    t2[f_lit] = 2
    t2[f_sh] = 0
    rng = np.random.default_rng(12)
    x = sx - 300 * s
    while x < sx + 300 * s:
        w = rng.uniform(2.6, 4.4) * s
        d0 = rng.uniform(60, 140) * s
        taper = np.clip((dy - d0) / (50 * s), 0, 1)              # gullies start as a point, never a flat bar
        t2[forest & near & (np.abs(xr - x) < w * taper)] = 0
        x += rng.uniform(30, 60) * s
    # snow: frosted stands in the lower part of the cap, white runs between; ragged frosted edge
    snow_line = 1040.0
    low_cap = snow & (h < snow_line + 260)
    frost = low_cap & (strip > 0.55) & (n1 > 0.4) & (np.abs(xx - sx) < 380 * s)
    runs = np.zeros_like(frost)
    for off, wid, tilt in ((-30, 7, 0.10), (34, 6, -0.05), (95, 6, -0.22)):   # The Cut, Peak, Blueberry
        runs |= np.abs(xx - (sx + off * s + (yy - sy) * tilt)) < wid * s
    frost &= ~runs
    t_snow_frost = np.full((H, W), -1, np.int16)
    t_snow_frost[frost] = 0
    # spires: forest pixels poke up into the snow edge in groups (ragged edge)
    spire = snow & near & (h < snow_line + 70) & (_vnoise(H, W, 9 * s, 5 * s, 21) > 0.55) & ~runs
    # box-vote the forest tones (grain)
    from scipy import ndimage as ndi
    k = max(3, int(5 * s))
    votes = np.stack([ndi.uniform_filter(((t2 == q) & forest).astype(np.float32), k) for q in range(3)])
    t2v = np.argmax(votes, axis=0)
    fr = ndi.uniform_filter(frost.astype(np.float32), k) > 0.5
    sp = ndi.uniform_filter(spire.astype(np.float32), k) > 0.5
    for z in range(T.NH):
        for q in range(3):
            if (T.FOREST, q, z) in ink:
                arr[forest & (t2v == q) & (hz == z)] = ink[(T.FOREST, q, z)]
        if (T.SNOW, 0, z) in ink:
            arr[snow & fr & (hz == z)] = ink[(T.SNOW, 0, z)]
        if (T.FOREST, 1, z) in ink:
            arr[snow & sp & (hz == z)] = ink[(T.FOREST, 1, z)]
    from PIL import Image as _I
    return _I.fromarray(arr)


def slope_houses(img, sc, lab, tod, rng_seed=4, n=200):
    """The North Shore's lower slopes: two-storey timber houses among the conifers up to ~400 m, as small roofs
    (kit grain: >= 5 app px wide) in clusters along contour streets, thinning upward. Returns window points."""
    W, H = img.size
    s = grain.scale_of(img)
    rng = np.random.default_rng(rng_seed)
    terr = (lab >= 1) & (lab < T.WATER_L)
    h = np.nan_to_num(sc.h, nan=1e9)
    d = np.nan_to_num(sc.dist, nan=1e12)
    ok = terr & (h > 8) & (h < 420) & (d > 2500) & (d < 9000) & (np.nan_to_num(sc.slope, nan=90) < 24)
    from scipy import ndimage
    ok = ndimage.binary_erosion(ok, iterations=int(3 * s))
    ys, xs = np.nonzero(ok)
    if not len(ys):
        return []
    inks = P.culture_inks(CULTURE, tod)
    walls, roofs = inks["wall"], inks["roof"]
    dr = ImageDraw.Draw(img)
    pts = []
    # streets: houses fall on rows of ~contour lines (height bands of 30 m) so they read as streets, not noise
    hb = (h[ys, xs] // 28).astype(int)
    keep = (hb % 2 == 0)
    ys, xs = ys[keep], xs[keep]
    hh = h[ys, xs]
    # clusters: houses gather around a few neighbourhood centres (Edgemont, Upper Lonsdale, Capilano Highlands),
    # thinning out between them, so the slope reads as grown streets among firs, not an even speckle
    rng_c = np.random.default_rng(rng_seed + 1)
    cxs = rng_c.uniform(0.05, 0.95, 9) * W
    near_c = np.min(np.abs(xs[:, None] - cxs[None, :]), axis=1) / (0.06 * W)
    p = np.clip(1.15 - hh / 420.0, 0.05, 1.0) * np.exp(-near_c ** 2)
    pick = rng.random(len(ys)) < p * min(1.0, n * 6 / max(1, len(ys)))
    idx = np.nonzero(pick)[0]
    rng.shuffle(idx)
    cy_, cx_ = max(1, int(9 * s)), max(1, int(30 * s))                # one cluster per cell (grain: groups)
    taken = np.zeros((H // cy_ + 2, W // cx_ + 2), bool)
    cnt = 0
    for i in idx:
        y, x = ys[i], xs[i]
        gy, gx = y // cy_, x // cx_
        if taken[gy, gx]:
            continue
        taken[gy, gx] = True
        w = (5.0 + 1.0 * (1 - hh[i] / 420.0)) * s
        wh = 3.0 * s
        nh = int(rng.integers(2, 5))                                     # a cluster of 2-4 along one street
        roof = roofs[int(rng.random() < 0.5)]
        x0c = x - nh * (w + 1.0 * s) / 2
        dr.rectangle([x0c - 1 * s, y - 0.5 * s, x0c + nh * (w + 1.0 * s), y + 1.5 * s], fill=walls[0])   # yard/foot
        for j in range(nh):
            xc = x0c + j * (w + 1.0 * s) + w / 2
            yj = y - (j % 2) * 1.0 * s
            dr.rectangle([xc - w / 2, yj - wh, xc + w / 2, yj], fill=walls[1])
            dr.polygon([(xc - w / 2 - 0.6 * s, yj - wh), (xc, yj - wh - 2.8 * s), (xc + w / 2 + 0.6 * s, yj - wh)],
                       fill=roof)
            pts.append((xc, yj - wh * 0.5))
        cnt += nh
        if cnt >= n:
            break
    return pts


def waterfront(img, shore, tod, s):
    """The low industrial North Vancouver waterfront: Vancouver Wharves' sulphur piles and conveyors on the left,
    warehouses and St Paul's Church (two white spires) along the shore."""
    W, H = img.size
    dr = ImageDraw.Draw(img)
    nightm = tod == "night"
    sulphur = (226, 204, 92) if not nightm else (92, 88, 80)
    sulphur_sh = (196, 168, 70) if not nightm else (64, 62, 74)
    grey = (150, 156, 166) if not nightm else (48, 50, 82)
    grey_sh = (118, 124, 138) if not nightm else (34, 36, 66)
    roof = (96, 102, 112) if not nightm else (28, 30, 58)
    # sulphur piles (20-30 m at ~1.4 km): low cones
    for xc, w, hgt in [(0.035, 70, 16), (0.095, 54, 12)]:
        x, yb = xc * W, shore[int(xc * W)]
        dr.polygon([(x - w / 2 * s, yb), (x - w * 0.08 * s, yb - hgt * s), (x + w * 0.1 * s, yb - hgt * s),
                    (x + w / 2 * s, yb)], fill=sulphur)
        dr.polygon([(x + w * 0.1 * s, yb - hgt * s), (x + w / 2 * s, yb), (x + w * 0.15 * s, yb)], fill=sulphur_sh)
    # conveyor gallery on trestles + loading tower
    x0, x1 = 0.0 * W, 0.16 * W
    yb = shore[int(0.08 * W)]
    dr.rectangle([x0, yb - 22 * s, x1, yb - 19 * s], fill=grey_sh)
    for xx in np.arange(x0 + 8 * s, x1, 22 * s):
        dr.rectangle([xx, yb - 19 * s, xx + 2 * s, yb], fill=grey_sh)
    dr.rectangle([0.15 * W, yb - 34 * s, 0.15 * W + 8 * s, yb], fill=grey)
    dr.rectangle([0.15 * W + 5 * s, yb - 34 * s, 0.15 * W + 8 * s, yb], fill=grey_sh)
    # warehouses along the shore (long low boxes, flat roofs)
    rng = np.random.default_rng(31)
    x = 0.18 * W
    while x < 0.98 * W:
        w = rng.uniform(24, 60) * s
        hgt = rng.uniform(6, 10) * s
        yb = shore[int(min(W - 1, x + w / 2))]
        if rng.random() < 0.75:
            dr.rectangle([x, yb - hgt, x + w, yb], fill=grey)
            dr.rectangle([x + w * 0.7, yb - hgt, x + w, yb], fill=grey_sh)
            dr.rectangle([x, yb - hgt - 1.5 * s, x + w, yb - hgt], fill=roof)
        x += w + rng.uniform(6, 30) * s
    # St Paul's Church, Ustlawn: white gable with two spires
    cx = 0.37 * W
    yb = shore[int(cx)] - 1 * s
    white = (244, 242, 234) if not nightm else (110, 112, 160)
    dr.rectangle([cx - 9 * s, yb - 10 * s, cx + 9 * s, yb], fill=white)
    dr.polygon([(cx - 10 * s, yb - 10 * s), (cx, yb - 16 * s), (cx + 10 * s, yb - 10 * s)], fill=(150, 60, 50) if not nightm else (50, 36, 66))
    for sx in (-7, 7):
        dr.rectangle([cx + sx * s - 2 * s, yb - 22 * s, cx + sx * s + 2 * s, yb - 8 * s], fill=white)
        dr.polygon([(cx + sx * s - 2.5 * s, yb - 22 * s), (cx + sx * s, yb - 31 * s), (cx + sx * s + 2.5 * s, yb - 22 * s)],
                   fill=white)


def ships(layer, shore, tod, s):
    """Freighter at anchor and a tug (bob), drawn into a moving layer."""
    W, H = layer.size
    dr = ImageDraw.Draw(layer)
    nightm = tod == "night"
    red = (178, 52, 44, 255) if not nightm else (40, 30, 56, 255)
    black = (40, 42, 50, 255) if not nightm else (16, 16, 34, 255)
    white = (238, 238, 232, 255) if not nightm else (90, 92, 136, 255)
    med = float(np.median(shore))
    # bulk carrier, ~190 m long at ~1.3 km -> ~250 px at this fov; drawn 0.25-0.6 W
    x0, x1, yw = 0.44 * W, 0.74 * W, med + 18 * s
    dr.polygon([(x0, yw - 13 * s), (x1, yw - 15 * s), (x1 - 8 * s, yw), (x0 + 5 * s, yw)], fill=black)
    dr.rectangle([x0 + 2 * s, yw - 5 * s, x1 - 6 * s, yw], fill=red)
    dr.rectangle([x1 - 42 * s, yw - 34 * s, x1 - 16 * s, yw - 14 * s], fill=white)      # bridge house aft
    dr.rectangle([x1 - 36 * s, yw - 40 * s, x1 - 30 * s, yw - 34 * s], fill=black)      # funnel
    for k in range(4):                                                                 # deck cranes
        cx = x0 + (40 + k * 52) * s
        dr.rectangle([cx, yw - 30 * s, cx + 2.5 * s, yw - 13 * s], fill=(214, 160, 60, 255) if not nightm else (60, 50, 70, 255))
        dr.line([(cx + 1 * s, yw - 30 * s), (cx + 22 * s, yw - 18 * s)], fill=(214, 160, 60, 255) if not nightm else (60, 50, 70, 255),
                width=max(2, int(2 * s)))
    lights = []
    if nightm:
        for xx in np.linspace(x0 + 10 * s, x1 - 12 * s, 9):
            dr.rectangle([xx, yw - 16 * s, xx + 2 * s, yw - 14 * s], fill=(255, 214, 150, 255))
            lights.append((xx, yw - 15 * s))
        dr.rectangle([x1 - 40 * s, yw - 30 * s, x1 - 18 * s, yw - 27 * s], fill=(255, 214, 150, 255))
    # sailboat (near the left, nearer the viewer)
    bx, by = 0.31 * W, med + 54 * s
    dr.polygon([(bx - 20 * s, by - 6 * s), (bx + 22 * s, by - 6 * s), (bx + 16 * s, by), (bx - 16 * s, by)], fill=white)
    dr.rectangle([bx - 1 * s, by - 62 * s, bx + 1 * s, by - 6 * s], fill=black)
    dr.polygon([(bx + 2 * s, by - 60 * s), (bx + 2 * s, by - 9 * s), (bx + 26 * s, by - 9 * s)], fill=white)
    dr.polygon([(bx - 2 * s, by - 52 * s), (bx - 2 * s, by - 9 * s), (bx - 18 * s, by - 9 * s)],
               fill=(220, 84, 70, 255) if not nightm else (60, 50, 80, 255))
    return lights


def seabus(layer, shore, tod, s):
    """The SeaBus catamaran ferry (white/black with a yellow-red band) crossing the inlet on the right."""
    W, H = layer.size
    dr = ImageDraw.Draw(layer)
    nightm = tod == "night"
    med = float(np.median(shore))
    x0, yw = 0.80 * W, med + 34 * s
    L = 92 * s
    dr.rectangle([x0, yw - 6 * s, x0 + L, yw], fill=(30, 32, 40, 255) if not nightm else (14, 14, 30, 255))
    dr.polygon([(x0 + 8 * s, yw - 6 * s), (x0 + 14 * s, yw - 18 * s), (x0 + L - 14 * s, yw - 18 * s), (x0 + L - 8 * s, yw - 6 * s)],
               fill=(240, 240, 236, 255) if not nightm else (80, 84, 128, 255))
    dr.rectangle([x0 + 12 * s, yw - 10 * s, x0 + L - 12 * s, yw - 7 * s], fill=(242, 190, 50, 255) if not nightm else (255, 214, 150, 255))
    for xx in np.arange(x0 + 18 * s, x0 + L - 18 * s, 7 * s):
        dr.rectangle([xx, yw - 16 * s, xx + 4 * s, yw - 12 * s],
                     fill=(60, 80, 110, 255) if not nightm else (255, 220, 160, 255))
    return [(x0 + L * f, yw - 12 * s) for f in (0.3, 0.5, 0.7)] if nightm else []


def floatplane(layer, tod, s):
    """A Harbour Air float plane (white with a red stripe) descending toward Coal Harbour, upper right."""
    W, H = layer.size
    dr = ImageDraw.Draw(layer)
    nightm = tod == "night"
    if nightm:
        return
    x, y = 0.83 * W, 0.42 * H
    body = (246, 246, 240, 255)
    dr.polygon([(x - 26 * s, y), (x + 20 * s, y - 2 * s), (x + 26 * s, y + 1 * s), (x + 18 * s, y + 4 * s), (x - 24 * s, y + 4 * s)], fill=body)
    dr.rectangle([x - 22 * s, y + 1 * s, x + 18 * s, y + 2.5 * s], fill=(200, 50, 44, 255))
    dr.rectangle([x - 4 * s, y - 4 * s, x + 12 * s, y - 2 * s], fill=body)                 # wing
    dr.polygon([(x - 26 * s, y), (x - 30 * s, y - 9 * s), (x - 24 * s, y - 9 * s), (x - 20 * s, y)], fill=body)
    for fx in (-10, 8):
        dr.line([(x + fx * s, y + 4 * s), (x + fx * s, y + 9 * s)], fill=(80, 80, 90, 255), width=max(2, int(2 * s)))
    dr.rectangle([x - 18 * s, y + 9 * s, x + 16 * s, y + 11 * s], fill=(230, 230, 226, 255))


def ski_runs(img, sc, lab, tod, s):
    """Grouse's lit ski runs at night: rows of run lights falling from the summit dome (the brightest marks on
    the dark mountain, notes). By day the runs are white within the snowy forest and are not drawn (painted
    stripes read as letters at app size)."""
    W, H = img.size
    if tod != "night":
        return img
    sx = sc.summit_x * W
    terr = (lab >= 1) & (lab < T.WATER_L)
    h = np.nan_to_num(sc.h, nan=0)
    d = np.nan_to_num(sc.dist, nan=1e12)
    dr = ImageDraw.Draw(img)
    for off, tilt in [(-40, 0.3), (20, 0.05), (70, -0.25)]:
        x0 = sx + off * s
        col = np.nonzero(terr[:, int(np.clip(x0, 0, W - 1))])[0]
        if not len(col):
            continue
        y = col[0] + 6 * s
        for k in range(9):
            x = x0 + (y - col[0]) * tilt
            xi, yi = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, H - 1))
            if terr[yi, xi] and 700 < h[yi, xi] < 1240 and abs(d[yi, xi] - sc.d_s) < 2000:
                dr.rectangle([x - 1.2 * s, y - 1.2 * s, x + 1.2 * s, y + 1.2 * s], fill=(255, 244, 214))
            y += 7 * s
    return img


def _unused_ski_stripes(img, sc, lab, tod, s):
    W, H = img.size
    sx = sc.summit_x * W
    terr = (lab >= 1) & (lab < T.WATER_L)
    h = np.nan_to_num(sc.h, nan=0)
    rng = np.random.default_rng(12)
    arr = np.asarray(img).copy()
    nightm = tod == "night"
    col = np.array((246, 248, 250) if not nightm else (236, 236, 255))
    d = np.nan_to_num(sc.dist, nan=1e12)
    yy, xx = np.mgrid[0:H, 0:W]
    on = terr & (h > 760) & (h < 1240) & (np.abs(d - sc.d_s) < 1500)
    for off, wd, tilt in [(-48, 9, 0.22), (8, 10, 0.02), (62, 8, -0.2)]:
        x0 = sx + off * s
        top = np.nonzero(terr[:, int(np.clip(x0, 0, W - 1))])[0]
        if not len(top):
            continue
        yt = top[0]
        band = np.abs(xx - (x0 + (yy - yt) * tilt)) < wd * s * 0.5
        arr[band & on & (yy > yt + 3 * s)] = col
    return Image.fromarray(arr)


def gondola(img, sc, lab, tod, s, pts_out):
    """The Skyride: a cable line from the base station to the Peak Chalet with two red cabins (cross motion)."""
    W, H = img.size
    nightm = tod == "night"
    sx = sc.summit_x * W
    terr = (lab >= 1) & (lab < T.WATER_L)
    top_x = sx - 40 * s
    col = np.nonzero(terr[:, int(top_x)])[0]
    ty = col[0] + 30 * s if len(col) else 0.35 * H
    bx, by = sx - 150 * s, ty + 150 * s
    return (bx, by, top_x, ty)


def foreground(img, tod, s, mo):
    """Brockton Point: the seawall, a mown lawn with redcedars, a totem pole and the lighthouse (hero landmark)."""
    W, H = img.size
    dr = ImageDraw.Draw(img)
    nightm = tod == "night"
    R = P.RAMPS[tod]
    lawn = R["meadow_alpine"]
    stone = R["rock_granite"]
    cedar = R["forest_cedar"]
    ysea = 0.925 * H
    # seawall: granite blocks, then the path, then the lawn rising slightly to the right
    xs = np.linspace(0, W, 60)
    wall_top = ysea + 4 * s * np.sin(xs / W * 3.1)
    dr.polygon([(0, H)] + [(float(a), float(b)) for a, b in zip(xs, wall_top)] + [(W, H)], fill=stone[1])
    for x in np.arange(0, W, 26 * s):
        dr.rectangle([x, float(np.interp(x, xs, wall_top)) + 3 * s, x + 2 * s, float(np.interp(x, xs, wall_top)) + 12 * s],
                     fill=stone[0])
    path_top = wall_top + 12 * s
    dr.polygon([(0, H)] + [(float(a), float(b)) for a, b in zip(xs, path_top)] + [(W, H)], fill=R["lane"][1])
    lawn_top = path_top + 12 * s
    dr.polygon([(0, H)] + [(float(a), float(b)) for a, b in zip(xs, lawn_top)] + [(W, H)], fill=lawn[0])
    gy = lambda x: float(np.interp(x, xs, lawn_top))  # noqa: E731
    # redcedars on the left (near: individual trees 40-60 px... drawn big as framing trees)
    for x, h in [(0.03 * W, 300), (0.10 * W, 230)]:
        forests.tree(dr, x, gy(x) + 6 * s, h * s, "cedar", cedar, SUN, np.random.default_rng(int(x)), s)
    # bigleaf maple, right edge
    forests.tree(dr, 0.97 * W, gy(0.97 * W) + 6 * s, 170 * s, "broadleaf", R["forest_broadleaf"], SUN,
                 np.random.default_rng(9), s)
    # totem pole: carved red cedar, three stacked crest figures (bear, frog, raven) in black/red/turquoise
    # formline: each figure a broad face (wider than the pole) with ovoid eyes, a red mouth and a brow; the
    # thunderbird on top with spread wings
    tx, tb, th = 0.2 * W, gy(0.2 * W) + 6 * s, 130 * s
    wood = (150, 84, 58) if not nightm else (46, 34, 56)
    black, red, teal = [(28, 34, 40), (180, 52, 44), (40, 150, 150)] if not nightm else [(14, 14, 30), (54, 30, 56), (30, 50, 70)]
    eye = (240, 236, 220) if not nightm else (90, 90, 130)
    dr.rectangle([tx - 7 * s, tb - th, tx + 7 * s, tb], fill=wood)
    for i, (f, hd) in enumerate([(0.0, 34), (0.3, 30), (0.56, 28)]):
        y0 = tb - th * f
        y1 = y0 - hd * s
        hw = (11 - i) * s
        dr.rectangle([tx - hw, y1, tx + hw, y0], fill=wood)                          # the figure's head/body
        dr.rectangle([tx - hw, y1, tx + hw, y1 + 5 * s], fill=black)                 # brow
        for sx in (-1, 1):                                                           # ovoid eyes
            dr.ellipse([tx + sx * hw * 0.55 - 3.5 * s, y1 + 6 * s, tx + sx * hw * 0.55 + 3.5 * s, y1 + 12 * s], fill=black)
            dr.ellipse([tx + sx * hw * 0.55 - 1.5 * s, y1 + 7.5 * s, tx + sx * hw * 0.55 + 1.5 * s, y1 + 10.5 * s], fill=eye)
        dr.rectangle([tx - hw * 0.6, y1 + hd * s * 0.62, tx + hw * 0.6, y1 + hd * s * 0.62 + 4 * s], fill=red)   # mouth
        dr.rectangle([tx - 2 * s, y1 + 12 * s, tx + 2 * s, y1 + hd * s * 0.55], fill=teal)                      # nose/beak
        dr.rectangle([tx - hw - 3 * s, y0 - 8 * s, tx - hw, y0 - 2 * s], fill=teal if i % 2 else red)          # paws
        dr.rectangle([tx + hw, y0 - 8 * s, tx + hw + 3 * s, y0 - 2 * s], fill=teal if i % 2 else red)
    # thunderbird on top: spread wings (black with red and turquoise feather bands), head with a curved beak
    yt = tb - th
    for sx in (-1, 1):
        dr.polygon([(tx, yt + 6 * s), (tx + sx * 34 * s, yt - 4 * s), (tx + sx * 34 * s, yt + 4 * s), (tx + sx * 8 * s, yt + 14 * s)],
                   fill=black)
        dr.polygon([(tx + sx * 12 * s, yt + 7 * s), (tx + sx * 30 * s, yt + 1 * s), (tx + sx * 30 * s, yt + 4 * s),
                    (tx + sx * 14 * s, yt + 10 * s)], fill=red)
        dr.rectangle([tx + sx * 30 * s - (4 * s if sx > 0 else 0), yt - 3 * s, tx + sx * 30 * s + (0 if sx > 0 else 4 * s), yt + 4 * s],
                     fill=teal)
    dr.rectangle([tx - 6 * s, yt - 4 * s, tx + 6 * s, yt + 16 * s], fill=wood)
    dr.ellipse([tx - 2 * s, yt, tx + 2 * s, yt + 4 * s], fill=eye)
    dr.polygon([(tx - 2 * s, yt + 6 * s), (tx + 2 * s, yt + 6 * s), (tx, yt + 14 * s)], fill=red)
    # Brockton Point lighthouse on the seawall: square white tower on an arch, red lantern + gallery
    lx, lb = 0.8 * W, float(np.interp(0.8 * W, xs, path_top))
    white = (244, 242, 236) if not nightm else (124, 126, 176)
    shade = (206, 206, 204) if not nightm else (84, 86, 136)
    red = (196, 50, 42) if not nightm else (90, 40, 60)
    dr.rectangle([lx - 22 * s, lb - 34 * s, lx + 22 * s, lb], fill=white)
    dr.rectangle([lx + 8 * s, lb - 34 * s, lx + 22 * s, lb], fill=shade)
    dr.chord([lx - 12 * s, lb - 26 * s, lx + 12 * s, lb + 12 * s], 180, 360, fill=R["lane"][0])
    dr.rectangle([lx - 12 * s, lb - 7 * s, lx + 12 * s, lb], fill=R["lane"][0])
    dr.rectangle([lx - 12 * s, lb - 110 * s, lx + 12 * s, lb - 34 * s], fill=white)
    dr.rectangle([lx + 4 * s, lb - 110 * s, lx + 12 * s, lb - 34 * s], fill=shade)
    dr.rectangle([lx - 16 * s, lb - 116 * s, lx + 16 * s, lb - 110 * s], fill=red)
    dr.rectangle([lx - 8 * s, lb - 132 * s, lx + 8 * s, lb - 116 * s], fill=red if not nightm else (255, 226, 160))
    dr.polygon([(lx - 10 * s, lb - 132 * s), (lx, lb - 140 * s), (lx + 10 * s, lb - 132 * s)], fill=red)
    dr.rectangle([lx - 3 * s, lb - 80 * s, lx + 1 * s, lb - 72 * s], fill=R["lane"][0])
    # walkers / cyclists on the seawall path (near: people 10-14 px)
    if not nightm:
        coats = [(200, 60, 52), (40, 90, 150), (230, 180, 60), (60, 120, 80)]
        for i, xf in enumerate([0.33, 0.47, 0.58, 0.66]):
            x = xf * W
            yb = float(np.interp(x, xs, path_top)) + 9 * s
            life.person(img, x, yb, 13 * s, coats[i], face=1 if i % 2 else -1)
        # a cyclist
        x, yb = 0.52 * W, float(np.interp(0.52 * W, xs, path_top)) + 10 * s
        for wx in (-6, 6):
            dr.ellipse([x + wx * s - 4 * s, yb - 8 * s, x + wx * s + 4 * s, yb], outline=(40, 40, 50), width=max(2, int(1.5 * s)))
        life.person(img, x, yb - 5 * s, 10 * s, (240, 120, 40), face=1)
    else:
        for x in (0.3 * W, 0.6 * W):
            night.lamp(img, x, float(np.interp(x, xs, path_top)) + 8 * s, 30 * s)
    return gy


def extras(style, mo):
    tod = style.get("tod", "noon")
    nightm = tod == "night"

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        shore, med = far_shore(lab)
        img = mountain_structure(img, sc, lab, tod, s)
        img = ski_runs(img, sc, lab, tod, s)
        R = P.RAMPS[tod]
        # the lower slopes' Douglas-fir / redcedar stands along the waterfront (middle band: stands, 6-14 px trees),
        # mixed with bigleaf maple/alder along the creeks; houses are grown among them afterwards
        sf = lambda x: float(shore[int(np.clip(x, 0, W - 1))])  # noqa: E731
        forests.stand(img, 0, W, lambda x: sf(x) - 34 * s - 10 * s * np.sin(x / W * 9.0), lambda x: sf(x) - 2 * s,
                      "cedar", R["forest_cedar"], sun=SUN, tree_h=15, seed=3, clearings=0.22, gullies=3,
                      density=0.55, rows=2, mix=[("spruce", R["forest_spruce"], 0.3)])
        pts = slope_houses(img, sc, lab, tod)
        waterfront(img, shore, tod, s)
        if nightm and pts:
            rng = np.random.default_rng(3)
            lit = [p for p in pts if rng.random() < 0.7]
            dr = ImageDraw.Draw(img)
            for x, y in lit:
                dr.rectangle([x - 1.2 * s, y - 1 * s, x + 1.2 * s, y + 1 * s], fill=night.WINDOW)
        wat = lab == T.WATER_L
        # broken waterline under the far shore
        lay = mo.layer(img)
        R = P.RAMPS[tod]
        water.waterline(lay, wat, R["water_sea"][2], R["water_sea"][0], seed=3, calm=0.3)
        img = mo.mark("waterline", lay, img, dict(kind="shimmer", period_s=5), depth="water")
        # ships (bob) and the SeaBus (cross)
        lay = mo.layer(img)
        sl = ships(lay, shore, tod, s)
        img = mo.mark("ships", lay, img, dict(kind="bob", period_s=6, path=dict(dy=0.002)), depth="water")
        lay = mo.layer(img)
        bl = seabus(lay, shore, tod, s)
        img = mo.mark("seabus", lay, img, dict(kind="cross", period_s=180, path=dict(dx=-0.35)), depth="water")
        if nightm:
            lay = mo.layer(img)
            water.streaks(lay, wat, sl + bl, night.WINDOW)
            img = mo.mark("light-streaks", lay, img, dict(kind="shimmer", period_s=4), depth="water")
        lay = mo.layer(img)
        floatplane(lay, tod, s)
        if lay.getbbox():
            img = mo.mark("floatplane", lay, img, dict(kind="cross", period_s=40, path=dict(dx=-0.3, dy=0.12)),
                          depth="sky")
        # birds: a bald eagle and gulls
        if not nightm:
            lay = mo.layer(img)
            life.bird(lay, 0.72 * W, 0.2 * H, 26 * s, (40, 36, 34))
            life.bird(lay, 0.52 * W, 0.62 * H, 12 * s, (250, 250, 246))
            life.bird(lay, 0.56 * W, 0.6 * H, 10 * s, (250, 250, 246))
            img = mo.mark("birds", lay, img, dict(kind="cross", period_s=30, path=dict(dx=0.2)), depth="sky")
        foreground(img, tod, s, mo)
        return img
    return f


def scene():
    T.PEAKS[PEAK]["water"] = dict(T.PEAKS[PEAK]["water"], probe=(49.305, -123.11))     # Burrard Inlet
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    args = sys.argv[1:]
    probe = "probe" in args
    which = [a for a in args if a != "probe"] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "app" in which:
        if probe:
            sc.cast(1280, 820)
            T.render(sc, DAY, LAND, (1280, 820), 1, f"{T.OUT}/{PEAK}-h12.00-app.png", extras(DAY, motion.Motion(PEAK, "p")))
        else:
            sc.cast(2560, 1640)
            for hour, st in shots:
                mo = motion.Motion(PEAK, hour)
                T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
                if mo.items:                    # trail_export replays main() without rendering the night
                    mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DUSK, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
