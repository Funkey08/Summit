"""Rucu Pichincha (4,698 m) from the Bellavista lookout, Quito (2,858 m), looking WNW (Track T, slot 3, cycle 3).

Composed from references/rucu-pichincha (ref-1: the same direction from the Parque Metropolitano; ref-2/3: the
city's texture and barrios climbing the foot; ref-4: the González Suárez towers rising out of eucalyptus; ref-5:
the dark andesite summit crag; ref-6: sodium-orange night) and _culture/notes.md (Quito barrios: flat-roofed
concrete 2-4 storeys in white/cream/ochre/peach or bare brick; eucalyptus + pine plantation as a dark blue-green
band; golden páramo above ~3,600 m; TelefériQo and antennas at Cruz Loma).

- far: the long páramo wall in straw gold, the dark andesite crag of Rucu (rock above ~4,450 m), quebradas cut
  by the DEM's own light; one afternoon cloud wisp line over the ridge (drift);
- middle: the eucalyptus/pine plantation band up to ~3,500 m (dark blue-green, stands voted by the light), and
  QUITO: a carpet of flat-roofed blocks painted at label level over the valley floor and the mountain's foot up
  to ~3,050-3,150 m in fingers (one block grain by distance, white/cream/peach/brick, shade on the side away from
  the sun, trees in the gaps), with a cluster of 15-30-storey towers on the right (González Suárez / La Carolina);
- near: the park's grass bank with tall Eucalyptus globulus (pale trunks, blue-green crowns), agave (penco),
  people walking, a dog, the Ecuador flag on a pole; an Andean condor over the ridge.
- night: the indigo house night; the city as a dense field of sodium-orange lights in street rows (twinkle),
  red lights on the Cruz Loma antennas (blink).
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, grain, kit, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "rucu-pichincha"
CULTURE = "andean"
SUN = "right"          # August/equatorial late-morning sun from the north-east: the view looks WNW, light from the right

FRAME = dict(fov=24.0, exag=1.2, summit_x=0.60, summit_y=0.25, dmax_km=40, d0=1400.0)   # metres: skip the park's own hill

LAND = dict(
    treeline=3500, forest_slope=62, grass_slope=0, grass_below=0,
    grass_above=[3500, 4430, 52],                    # páramo pajonal (straw gold) up to the crag
    snow=None,
    haze_km=[3.0, 8.0, 16.0], lake_tol=1.0, lake_max_m=1, mode=9, min_area=700,
    forest_smooth=dict(k=0.025, thr=0.5, over=120),
    tone_smooth=dict(k=0.05, mats=[T.GRASS, T.ROCK, T.FOREST]),
    shade_clean=dict(area=0.006, lit_area=0.002),
)


def _snap(c):
    """Centre an ink in check.py's 12-level bins (12k+6) (slot-3 cycle-2 finding: bin-edge inks inflate specks)."""
    return tuple(int(min(246, (v // 12) * 12 + 6)) for v in c)


R = {tod: dict(P.RAMPS[tod]) for tod in ("noon", "dusk", "night")}
R["noon"]["paramo"] = P.ramp("#b49a56", 3, step=0.10, hue=0.08)          # golden-olive pajonal
R["noon"]["eucalyptus"] = P.ramp("#3a5a52", 3, step=0.09, hue=0.10)      # blue-green plantation
R["noon"]["andesite"] = P.ramp("#5a5458", 3, step=0.12, hue=0.06)        # dark grey-black crag
R["noon"]["park"] = P.ramp("#7a9a48", 3, step=0.09, hue=0.08)            # kikuyu grass
R["noon"]["agave"] = P.ramp("#6a8a84", 3, step=0.10, hue=0.06)
R["dusk"]["paramo"] = P.ramp("#b48660", 3, step=0.10, hue=0.08)
R["dusk"]["eucalyptus"] = P.ramp("#3a4852", 3, step=0.09, hue=0.10)
R["dusk"]["andesite"] = P.ramp("#5a4654", 3, step=0.12, hue=0.06)
R["dusk"]["park"] = P.ramp("#6a784c", 3, step=0.09, hue=0.08)
R["dusk"]["agave"] = P.ramp("#5e6a74", 3, step=0.10, hue=0.06)
R["night"]["paramo"] = P.RAMPS["night"]["meadow_dry"]
R["night"]["eucalyptus"] = P.RAMPS["night"]["forest_pine"]
R["night"]["andesite"] = P.RAMPS["night"]["rock_volcanic"]
R["night"]["park"] = P.RAMPS["night"]["meadow_alpine"]
R["night"]["agave"] = P.RAMPS["night"]["lane"]
for _tod in R:
    for _k in ("paramo", "eucalyptus", "andesite", "park", "agave"):
        R[_tod][_k] = [_snap(c) for c in R[_tod][_k]]

# Quito's concrete: white, cream, peach, ochre, bare brick (flat roofs); one shade step each
CITY = dict(
    noon=[_snap(c) for c in [(240, 236, 226), (230, 214, 184), (226, 182, 146), (208, 170, 110), (176, 96, 70),
                             (170, 168, 160)]],
    dusk=[_snap(c) for c in [(236, 206, 190), (226, 188, 160), (220, 160, 130), (200, 148, 100), (164, 84, 70),
                             (160, 144, 150)]],
)
SODIUM = (255, 176, 84)
SODIUM_HOT = (255, 214, 150)


def day_style(tod="noon"):
    r = R[tod]
    return dict(
        sun_az=15 if tod == "noon" else 250, sun_alt=42 if tod == "noon" else 5, tone_edges=[0.5, 0.8],
        sky_grad=[(232, 236, 230), (180, 208, 232), (104, 156, 216), (52, 104, 190)], sky_stops=[0, 0.12, 0.42, 1],
        sky=[(232, 236, 230)] * 8, haze=(178, 196, 214), haze_amt=[0.0, 0.10, 0.2, 0.3], snow_haze=0.05,
        pal=dict(snow=r["snow"], rock=r["andesite"], forest=r["eucalyptus"], grass=r["paramo"]),
        water=r["water_lake"][1], water_mix=0.5, water_dark=0.95, ripple=(230, 236, 240), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=70, moon=(0.0, 20.0, 9.0), moon_xy=(0.88, 0.12)),
                  moon_light=False, tod="night")
DUSK = dict(day_style("dusk"),
            sky_grad=[(250, 206, 170), (236, 170, 160), (150, 140, 190), (70, 84, 160)], sky_stops=[0, 0.15, 0.5, 1],
            haze=(200, 170, 186), shadow_below=3300, shadow_amp=60, shadow_tilt=-80)


# ------------------------------------------------------------------ helpers
def _vnoise(H, W, cell_y, cell_x, seed):
    from scipy.ndimage import zoom
    rng = np.random.default_rng(seed)
    g = rng.random((int(H / cell_y) + 3, int(W / cell_x) + 3)).astype(np.float32)
    z = zoom(g, (cell_y, cell_x), order=1)[:H, :W]
    return z * z * (3 - 2 * z)


def _hash(a, b, seed):
    v = (a.astype(np.int64) * 73856093) ^ (b.astype(np.int64) * 19349663) ^ (seed * 83492791)
    return ((v % 10007) / 10007.0).astype(np.float32)


def city(img, sc, lab, tod, s, W, H):
    """Quito as a carpet of flat-roofed blocks at label level: cells in (distance, angle) space so one block is
    ~70 m deep x ~45 m wide wherever it lies (grain by distance), never smaller than 3 app px wide / 2 tall.
    Returns (city mask, list of night light points)."""
    terr = (lab >= 1) & (lab < T.WATER_L)
    d = np.nan_to_num(sc.dist, nan=1e12)
    h = np.nan_to_num(sc.h, nan=9999)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    fing = _vnoise(H, W, 30 * s, 22 * s, 31)                          # barrios climbing the foot in fingers
    top_h = 2990 + 190 * fing
    cm = terr & (d > 700) & (d < 9500) & (h < top_h)
    ppr = W / np.radians(FRAME["fov"])                                # canvas px per radian
    # c3 v2: a clean screen-space block grid per distance band (one block size per band, so blocks never smear
    # into contour streaks): a block ~45 m wide at the band's distance, >= 3 app px wide and >= 2 app px tall
    band = np.floor(np.log(np.clip(d, 1, None)) / 0.22)
    dband = np.exp((band + 0.5) * 0.22)
    cw = np.maximum(3.0 * s, np.round(13.0 / dband * ppr / s) * s)            # ~13 m: a house or two
    ch = np.maximum(2.0 * s, np.round(cw * 0.55 / s) * s)
    col = np.floor(xx / cw)
    row = np.floor(yy / ch)
    db = band * 1000 + row
    hsh = _hash(db, col, 5)
    hsh2 = _hash(db, col, 9)
    fr = xx / cw - col
    arr = np.asarray(img).copy()
    if tod == "night":
        base = np.array(P.RAMPS["night"]["lane"][0])
        arr[cm] = base
    else:
        inks = np.array(CITY["noon" if tod == "noon" else "dusk"])
        share = np.array([0.50, 0.38, 0.03, 0.02, 0.05, 0.02]).cumsum()   # c3 polish: calmer plaster band
        k = np.searchsorted(share, hsh)
        k = np.clip(k, 0, len(inks) - 1)
        tree_ink = np.array(R[tod]["eucalyptus"][1])
        lit = inks[k]
        sh = (lit * 0.9).astype(np.int32)
        # shade side of every block (away from the sun: left) = the first ~35 % of the cell
        side = fr < 0.35 if SUN == "right" else fr > 0.65
        out = np.where(side[..., None], sh, lit)
        # trees in the gaps (park trees, ravines): ~16 % of cells, more toward the city's upper edge
        tree = (_vnoise(H, W, 9 * s, 12 * s, 41) > 0.90 - 0.10 * np.clip((h - 2950) / 200, 0, 1))   # parks, ravines
        out = np.where(tree[..., None], tree_ink, out)
        arr[cm] = out[cm].astype(np.uint8)
    lights = []
    if tod == "night":
        # sodium street rows: one light per lit cell centre, rows along distance bands -> lines up the slopes
        ys, xs = np.nonzero(cm & ((yy.astype(np.int32) % max(2, int(3 * s))) == 0))
        if len(xs):
            key = db[ys, xs] * 100000 + col[ys, xs]
            _, first = np.unique(key, return_index=True)
            rng = np.random.default_rng(3)
            for i in first:
                if hsh[ys[i], xs[i]] < 0.78 and rng.random() < 0.85:
                    lights.append((float(xs[i]), float(ys[i]), float(d[ys[i], xs[i]])))
    return Image.fromarray(arr), cm, lights


def quebradas(img, sc, lab, s):
    """The páramo wall's vertical ravines (notes: 'deep ravines cut the face vertically'; the photos' vertical gully
    shading) instead of the DEM's broad light blobs: at label level, the grass tone is voted with a tall, narrow
    fall-line field (x quantised to 2 app px), inks read from the print (no new inks), box-voted to the grain."""
    from scipy import ndimage as ndi
    W, H = img.size
    arr = np.asarray(img).copy()
    terr = (lab >= 1) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = (v // T.NH) // 3
    tone = (v // T.NH) % 3
    hz = v % T.NH
    gr = terr & (mat == T.GRASS)
    ink = {}
    for t_ in range(3):
        for z in range(T.NH):
            sel = gr & (tone == t_) & (hz == z)
            if sel.sum() > 30:
                ys, xs = np.nonzero(sel)
                vals, cnt = np.unique(arr[ys, xs, :3].reshape(-1, 3), axis=0, return_counts=True)
                ink[(t_, z)] = vals[cnt.argmax()]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xq = np.floor((xx - 0.12 * yy) / (2 * s)) * 2 * s
    rib = _vnoise(H, W, 110 * s, 11 * s, 23)
    rib = rib[np.clip(yy.astype(np.int32), 0, H - 1), np.clip((xq - xq.min()).astype(np.int32), 0, W - 1)]
    rt = np.where(rib > 0.66, 2, np.where(rib < 0.28, 0, 1))
    nt = np.clip(np.round(0.5 * tone + 0.5 * rt), 0, 2).astype(np.int32)
    k = max(3, int(7 * s))
    votes = np.stack([ndi.uniform_filter(((nt == q) & gr).astype(np.float32), k) for q in range(3)])
    nv = np.argmax(votes, axis=0)
    for z in range(T.NH):
        for q in range(3):
            if (q, z) in ink:
                arr[gr & (nv == q) & (hz == z)] = ink[(q, z)]
    return Image.fromarray(arr)


def towers(img, base_y, x0, x1, tod, s, is_night, seed=8):
    """The González Suárez / La Carolina towers: 15-32 storeys, slab blocks with lit/shade faces and balcony bands
    (flat calm facades, Victoria-Peak level of detail), rising out of the eucalyptus."""
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    walls = [(236, 232, 222), (222, 210, 190), (186, 104, 78), (200, 204, 206)]
    if tod == "dusk":
        walls = [P.mix(c, (236, 140, 90), 0.22) for c in walls]
    out = []
    x = x0
    while x < x1:
        w = rng.uniform(16, 30) * s
        hh = rng.uniform(60, 120) * s
        c = _snap(walls[int(rng.integers(0, len(walls)))])
        if is_night:
            c = (34, 36, 78)
        sh = tuple(int(v * 0.74) for v in c)
        b = base_y(x + w / 2)
        dr.rectangle([x, b - hh, x + w, b], fill=c)
        sw = w * 0.34                                     # the shade side (away from the sun: left)
        dr.rectangle([x, b - hh, x + sw, b], fill=sh)
        dr.rectangle([x - 1, b - hh - 3 * s, x + w + 1, b - hh], fill=sh)          # parapet
        fl = 3.2 * s                                      # floor pitch (app ~3 px)
        y = b - hh + 4 * s
        k = 0
        while y < b - 3 * s:
            if is_night:
                for xx in np.arange(x + 2 * s, x + w - 3 * s, 4 * s):
                    if rng.random() < 0.55:
                        dr.rectangle([xx, y, xx + 2 * s, y + 2 * s], fill=P.ACCENT["window_lit"])
                        out.append([xx, y, xx + 2 * s, y + 2 * s])
            elif k % 2 == 0:                               # one balcony band every second floor
                dr.rectangle([x + sw, y, x + w, y + 1.4 * s], fill=tuple(int(v * 0.86) for v in c))
                dr.rectangle([x, y, x + sw, y + 1.4 * s], fill=tuple(int(v * 0.64) for v in c))
            y += fl
            k += 1
        x += w + rng.uniform(4, 30) * s
    return out


def eucalyptus(dr, x, yb, h, ramp, trunk, s, rng):
    """Eucalyptus globulus: a tall pale, slightly leaning trunk with a few forks and an open, clumped crown of
    drooping blue-green masses (never a round lollipop)."""
    lean = rng.uniform(-0.06, 0.06) * h
    tw = max(3 * s, h * 0.035)
    top = (x + lean, yb - h * 0.62)
    dr.polygon([(x - tw, yb), (x + tw, yb), (top[0] + tw * 0.5, top[1]), (top[0] - tw * 0.5, top[1])], fill=trunk[1])
    dr.polygon([(x - tw, yb), (x - tw * 0.2, yb), (top[0] - tw * 0.1, top[1]), (top[0] - tw * 0.5, top[1])],
               fill=trunk[0])
    for j in range(int(rng.integers(5, 8))):
        cx = top[0] + rng.uniform(-0.22, 0.22) * h
        cy = yb - h * rng.uniform(0.55, 0.98)
        rw, rh = h * rng.uniform(0.11, 0.17), h * rng.uniform(0.045, 0.07)
        dr.line([(top[0], top[1] + h * 0.1), (cx, cy + rh * 0.6)], fill=trunk[0], width=max(2, int(tw * 0.5)))
        dr.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=ramp[1])
        dr.ellipse([cx - rw * 0.8 + (rw * 0.25 if SUN == "right" else -rw * 0.25), cy - rh, cx + rw * 0.6
                    + (rw * 0.25 if SUN == "right" else -rw * 0.25), cy + rh * 0.35], fill=ramp[2])


def agave(dr, x, yb, h, ramp, s, rng):
    """Agave americana (penco): a rosette of stiff, pointed blue-grey leaves."""
    for j in range(9):
        a = -np.pi / 2 + (j - 4) * 0.32 + rng.uniform(-0.05, 0.05)
        L = h * (1.0 - abs(j - 4) * 0.12)
        tx, ty = x + np.cos(a) * L, yb + np.sin(a) * L
        w = h * 0.09
        c = ramp[2] if (j > 4) == (SUN == "right") else ramp[1]
        dr.polygon([(x - w, yb), (x + w, yb), (tx, ty)], fill=c)


def ec_flag(layer, x, yb, h, s, is_night):
    """Ecuador flag: yellow (double height), blue, red; flat, on a pole (no emblem: no lettering/tiny detail)."""
    dr = ImageDraw.Draw(layer)
    pole = (60, 60, 70, 255) if not is_night else (30, 30, 60, 255)
    dr.rectangle([x, yb - h, x + 2 * s, yb], fill=pole)
    fw, fh = h * 0.42, h * 0.28
    y0 = yb - h + 2 * s
    cols = [(244, 200, 40), (34, 72, 156), (204, 40, 46)] if not is_night else [(120, 104, 60), (24, 30, 80),
                                                                                  (90, 30, 60)]
    dr.rectangle([x + 2 * s, y0, x + 2 * s + fw, y0 + fh * 0.5], fill=cols[0] + (255,))
    dr.rectangle([x + 2 * s, y0 + fh * 0.5, x + 2 * s + fw, y0 + fh * 0.75], fill=cols[1] + (255,))
    dr.rectangle([x + 2 * s, y0 + fh * 0.75, x + 2 * s + fw, y0 + fh], fill=cols[2] + (255,))


def condor(img, x, y, span, ink):
    """Andean condor gliding: long flat plank wings with fingered tips and a white ruff."""
    dr = ImageDraw.Draw(img)
    hw = span / 2
    dr.polygon([(x - hw, y - span * 0.02), (x - hw * 0.15, y - span * 0.05), (x + hw * 0.15, y - span * 0.05),
                (x + hw, y - span * 0.02), (x + hw * 0.9, y + span * 0.04), (x + hw * 0.15, y + span * 0.03),
                (x, y + span * 0.08), (x - hw * 0.15, y + span * 0.03), (x - hw * 0.9, y + span * 0.04)], fill=ink)
    dr.ellipse([x - span * 0.04, y - span * 0.06, x + span * 0.04, y - span * 0.01], fill=(236, 232, 224))


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    r = R[tod]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        img = quebradas(img, sc, lab, s)
        sc.paint_base = np.asarray(img).copy()          # trail exporter: the ravine repaint is land, not a motif
        # (a) Quito, painted over the valley floor and the mountain's foot
        img, cm, lights = city(img, sc, lab, tod, s, W, H)
        if is_night:                    # the city's sodium-orange carpet, under every nearer layer
            lay = mo.layer(img)
            dl = ImageDraw.Draw(lay)
            rng_l = np.random.default_rng(21)
            for (x, y, d) in lights:
                rr = (2.6 if d < 3500 else 2.0) * s
                x += rng_l.uniform(-1.5, 1.5) * s
                c = SODIUM_HOT if rng_l.random() < 0.25 else SODIUM
                dl.rectangle([x - rr * 0.5, y - rr * 0.5, x + rr * 0.5, y + rr * 0.5], fill=c + (255,))
            img = mo.mark("city_lights", lay, img, dict(kind="twinkle", period_s=3), depth="hero")
        # (b) the afternoon cloud on the ridge: wisps over the skyline right of the summit, away from the title
        sx = sc.summit_x * W
        terr = (lab >= 1) & (lab < T.WATER_L)
        col_top = np.where(terr.any(axis=0), terr.argmax(axis=0), H)
        sy = float(col_top[int(sx)])
        lay = mo.layer(img)
        cl = r["cloud"] if not is_night else P.RAMPS["night"]["cloud"]
        sky.wisps(lay, sx + 60 * s, W * 1.02, sy - 40 * s, cl, n=3, length=(140, 260), thick=(6, 10), seed=4,
                  sun=SUN)
        img = mo.mark("cloud_wisps", lay, img, dict(kind="drift", period_s=160, path=dict(dx=0.03)), depth="sky")
        # (c) the Cruz Loma antennas on the ridge left of the summit (red lights at night)
        ax = int(0.03 * W)                     # Cruz Loma: the route's start lies just off the left edge (trail_export)
        ay = float(col_top[ax])
        dr = ImageDraw.Draw(img)
        for i, (ox, hh) in enumerate(((0, 14), (6, 10), (11, 12))):
            x = ax + ox * s
            yb = float(col_top[min(W - 1, int(x))]) + 1 * s
            c = (226, 226, 222) if not is_night else (60, 60, 96)
            dr.rectangle([x, yb - hh * s, x + 1.6 * s, yb], fill=c)
        if is_night:
            lay = mo.layer(img)
            dl = ImageDraw.Draw(lay)
            for ox, hh in ((0, 14), (6, 10), (11, 12)):
                x = ax + ox * s
                yb = float(col_top[min(W - 1, int(x))]) + 1 * s
                dl.ellipse([x - 1.2 * s, yb - hh * s - 1.6 * s, x + 2.8 * s, yb - hh * s + 2.4 * s],
                           fill=(240, 60, 50, 255))
            img = mo.mark("antenna_lights", lay, img, dict(kind="blink", period_s=2), depth="hero")
        # (d) towers on the right, rising out of the eucalyptus (their feet hidden by the near grove)
        gy = lambda x: H * 0.935 + 0.018 * H * np.sin(x / W * 3.3 + 0.4) - 0.03 * H * (x / W)   # noqa: E731
        tower_base = lambda x: gy(x) - 46 * s                                                  # noqa: E731
        lit_rects = towers(img, tower_base, 0.74 * W, 0.98 * W, tod, s, is_night)
        # (e) the near eucalyptus grove line behind the park (a stand of blue-green masses) + grass bank
        dr = ImageDraw.Draw(img)
        forests.stand(img, 0.0, W, lambda x: gy(x) - 58 * s, lambda x: gy(x) + 4 * s, "broadleaf",
                      r["eucalyptus"], sun=SUN, tree_h=18, seed=6, clearings=0.22, gullies=0)
        xs = np.linspace(0, W, 160)
        dr = ImageDraw.Draw(img)
        dr.polygon([(float(x), float(gy(x))) for x in xs] + [(W, H), (0, H)], fill=r["park"][1])
        dr.polygon([(float(x), float(gy(x) + 0.05 * H)) for x in xs] + [(W, H), (0, H)], fill=r["park"][0])
        rng = np.random.default_rng(12)
        trunk = [_snap(c) for c in ([(170, 160, 146), (214, 206, 190)] if not is_night
                                    else [(44, 44, 84), (70, 70, 110)])]
        # tall eucalyptus framing (left, and one right of the towers), never over the summit
        for x, hh in ((0.04, 360), (0.13, 300), (0.30, 210), (0.965, 330)):
            eucalyptus(dr, x * W, gy(x * W) + 6 * s, hh * s, r["eucalyptus"], trunk, s, rng)
        for x in (0.20, 0.47, 0.70, 0.86):
            agave(dr, x * W, gy(x * W) + 26 * s, rng.uniform(16, 24) * s, r["agave"], s, rng)
        # (f) life: walkers in the park, a dog, the flag, a condor
        coats = [(200, 48, 46), (40, 80, 150), (230, 180, 60), (60, 120, 90)]
        if not is_night:
            for i, x in enumerate((0.38, 0.41, 0.57, 0.78)):
                life.person(img, x * W, gy(x * W) + 30 * s, 22 * s, coats[i], face=-1 if i % 2 else 1)
            life.cow(img, 0.43 * W, gy(0.43 * W) + 31 * s, 9 * s, (110, 80, 60), face=1)     # a dog, small
            condor(img, 0.47 * W, sy + 70 * s, 34 * s, (34, 32, 36))
        lay = mo.layer(img)
        ec_flag(lay, 0.52 * W, gy(0.52 * W) + 24 * s, 80 * s, s, is_night)
        img = mo.mark("flag", lay, img, dict(kind="flutter", period_s=2), depth="foreground")
        if is_night and lit_rects:
            night.glows(img, lit_rects)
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
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "app" in which:
        if probe:
            sc.cast(1280, 820)
            T.render(sc, DAY, LAND, (1280, 820), 1, f"{T.OUT}/{PEAK}-h12.00-app.png", extras(DAY, motion.Motion(PEAK, "p")))
            if "night" in args:
                T.render(sc, NIGHT, LAND, (1280, 820), 1, f"{T.OUT}/{PEAK}-h21.00-app.png",
                         extras(NIGHT, motion.Motion(PEAK, "p")))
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
