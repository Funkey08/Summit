"""Mount Stanley / Margherita Peak (5,109 m) from John Matte Hut (3,416 m), looking W up the Bujuku valley
(Track T, slot 3, cycle 4).

Composed from references/mount-stanley (ref-1/3: a crown of black rock summits with a white ice plateau and short
glaciers ending in ice cliffs; ref-2/4/5/6: Lower Bigo Bog with mop-head sedge tussocks, giant lobelia columns,
giant groundsels, the tea-tinted Bujuku stream, moss-hung giant-heather forest on the valley walls, mist) and
_culture/notes.md (Rwenzori "Mountains of the Moon": boardwalk across the bog, porters/climbers, turacos).

- far: the Stanley crown: black wet gneiss with a white ice plateau and glacier tongues (DEM snow above ~4,700 m);
  torn mist banks lying along the valley walls (drift);
- middle: the valley walls as dark rounded giant-heather forest (DEM forest), the bog floor straw/olive;
- near: Lower Bigo Bog: mop-head tussocks (straw tops, dark skirts) in rows, the winding peat-brown Bujuku with a
  sky glint, the boardwalk, giant lobelia columns and shaggy giant groundsels with cabbage rosettes, a climber on
  the boardwalk; a pair of birds.
- night: the indigo house night; the ice crown is the brightest land; a headlamp on the boardwalk (blink).
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import grain, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "mount-stanley"
SUN = "left"

FRAME = dict(fov=19.0, exag=1.1, summit_x=0.68, summit_y=0.24, dmax_km=30, d0=600.0)

LAND = dict(
    treeline=3950, forest_slope=42, grass_slope=8, grass_below=3700,
    snow=dict(line=4650, amp=120, wavelength_m=400, slope_lo=38, slope_max=58, slope_m_per_deg=22,
              sun_az=120, aspect_m=120, seed=3),
    haze_km=[2.0, 5.0, 9.0], lake_tol=1.0, lake_max_m=1, mode=9, min_area=700,
    forest_smooth=dict(k=0.03, thr=0.5, over=0),
    tone_smooth=dict(k=0.05, mats=[T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.006, lit_area=0.003),
)

R = {tod: dict(P.RAMPS[tod]) for tod in ("noon", "night")}
R["noon"]["gneiss"] = P.ramp("#4a4648", 3, step=0.12, hue=0.08)        # black wet gneiss
R["noon"]["heather"] = P.ramp("#36502e", 3, step=0.09, hue=0.12)       # moss-hung giant heather
R["noon"]["bog"] = P.ramp("#8a8a48", 3, step=0.11, hue=0.10)           # olive-gold bog
R["noon"]["tussock"] = P.ramp("#b4a050", 3, step=0.12, hue=0.10)       # straw tussock tops
R["noon"]["peat"] = P.ramp("#5a4030", 3, step=0.10, hue=0.08)
R["noon"]["lobelia"] = P.ramp("#4e6a50", 3, step=0.10, hue=0.10)
R["noon"]["groundsel"] = P.ramp("#6a5a40", 3, step=0.10, hue=0.08)
R["noon"]["ice"] = P.ramp("#e6eef6", 3, step=0.09, hue=0.05)
N = P.RAMPS["night"]
R["night"].update(gneiss=N["rock_gneiss"], heather=N["forest_broadleaf"], bog=N["moor"], tussock=N["field_gold"],
                  peat=N["rock_volcanic"], lobelia=N["forest_spruce"], groundsel=N["rock_sandstone"], ice=N["snow"])


def day_style(tod="noon"):
    r = R[tod]
    return dict(
        sun_az=200, sun_alt=50, tone_edges=[0.5, 0.82],
        sky_grad=[(234, 236, 232), (196, 212, 226), (140, 172, 206), (96, 134, 186)], sky_stops=[0, 0.15, 0.5, 1],
        sky=[(234, 236, 232)] * 8, haze=(184, 196, 206), haze_amt=[0.0, 0.12, 0.22, 0.32], snow_haze=0.03,
        pal=dict(snow=r["ice"], rock=r["gneiss"], forest=r["heather"], grass=r["bog"]),
        water=r["water_lake"][1], water_mix=0.5, water_dark=0.95, ripple=(230, 236, 240), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=70, moon=(0.0, 20.0, 9.0), moon_xy=(0.86, 0.12)),
                  moon_light=False, tod="night")
LAND_N = dict(LAND, mode=11, min_area=1400)


def tussock(dr, x, yb, w, top, skirt, s):
    """A mop-head sedge tussock: a dark narrow pedestal of dead leaves under a big straw mop that droops over it."""
    h = w * 0.75
    dr.ellipse([x - w * 0.36, yb - h * 0.62, x + w * 0.36, yb + h * 0.08], fill=skirt)
    dr.ellipse([x - w * 0.54, yb - h * 1.12, x + w * 0.54, yb - h * 0.36], fill=top[0])
    dr.ellipse([x - w * 0.5, yb - h * 1.14, x + w * 0.5, yb - h * 0.48], fill=top[1])
    dr.ellipse([x - w * 0.42, yb - h * 1.12, x + w * 0.06, yb - h * 0.70], fill=top[2])


def lobelia(dr, x, yb, h, ramp, s):
    """A giant lobelia (L. wollastonii): a tall tapering column of bracts on a leaf rosette, lit on the sun side."""
    w = h * 0.16
    dr.ellipse([x - w * 1.3, yb - w * 0.8, x + w * 1.3, yb + w * 0.2], fill=ramp[0])          # basal rosette
    pts = [(x - w / 2, yb - w * 0.4), (x - w * 0.42, yb - h * 0.7), (x, yb - h), (x + w * 0.42, yb - h * 0.7),
           (x + w / 2, yb - w * 0.4)]
    dr.polygon(pts, fill=ramp[1])
    dr.polygon([(x - w / 2, yb - w * 0.4), (x - w * 0.42, yb - h * 0.7), (x, yb - h), (x, yb - w * 0.4)], fill=ramp[2])


def groundsel(dr, x, yb, h, stem, rosette, s, rng):
    """A giant groundsel (Dendrosenecio adnivalis): a fat shaggy brown column, one or two branches, each topped by
    an upright domed cabbage rosette ~2x the stem width (a round crown on a thin trunk reads as an acacia)."""
    sw = h * 0.16
    arms = [(0.0, 1.0)] + ([(rng.choice([-1, 1]) * h * 0.24, 0.8)] if rng.random() < 0.6 else [])
    for dx, fh in arms:
        top = yb - h * fh
        if dx:
            dr.polygon([(x - sw * 0.45, yb - h * 0.45), (x + dx - sw * 0.45, top + sw * 0.6),
                        (x + dx + sw * 0.45, top + sw * 0.6), (x + sw * 0.45, yb - h * 0.36)], fill=stem[0])
        else:
            # shaggy column: ragged sides (dead leaves hanging on the trunk)
            ys = np.linspace(top + sw * 0.6, yb, 9)
            lft = [(x - sw / 2 - (1.5 * s if i % 2 else 0), float(y)) for i, y in enumerate(ys)]
            rgt = [(x + sw / 2 + (1.5 * s if i % 2 == 0 else 0), float(y)) for i, y in enumerate(ys)][::-1]
            dr.polygon(lft + rgt, fill=stem[0])
            dr.rectangle([x - sw / 2, top + sw * 0.6, x - sw * 0.1, yb], fill=stem[1])
        # upright cabbage rosette: a fan of pointed leaves, wider than the stem, lit on the sun side
        rw = sw * 2.2
        cx, cy = x + dx, top + rw * 0.35
        pts = []
        for k in range(11):
            a = np.pi * (1.05 + 0.9 * k / 10)
            rad = rw * (0.62 if k % 2 else 0.42)
            pts.append((cx + rad * np.cos(a), cy + rad * np.sin(a) * 1.1))
        pts.append((cx + rw * 0.3, cy + rw * 0.2))
        pts.append((cx - rw * 0.3, cy + rw * 0.2))
        dr.polygon(pts, fill=rosette[1])
        dr.polygon(pts[:6] + [(cx, cy + rw * 0.2), (cx - rw * 0.3, cy + rw * 0.2)], fill=rosette[2])


def crown_rock(img, sc, lab, s):
    """The Stanley crown (ref-1/3): black wet gneiss on every steep face of the summit massif, ice only on the
    gentler plateau, ridges and glacier tongues. Steep snow pixels (DEM slope, box-voted so the edges follow the
    real ribs) are repainted with the print's own rock inks (lit side by DEM aspect), far band only."""
    from scipy import ndimage as ndi
    W, H = img.size
    arr = np.asarray(img).copy()
    terr = (lab >= 1) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = (v // T.NH) // 3
    tone = (v // T.NH) % 3
    hz = v % T.NH
    snow = terr & (mat == T.SNOW)
    rock = terr & (mat == T.ROCK)

    def fit(a):
        if a.shape == (H, W):
            return a
        from scipy.ndimage import zoom
        return zoom(a, (H / a.shape[0], W / a.shape[1]), order=0)
    slope = np.nan_to_num(fit(sc.slope), nan=0.0)
    asp = np.nan_to_num(fit(sc.aspect), nan=0.0)
    d = np.nan_to_num(fit(sc.dist), nan=0.0)
    ink = {}
    for t_ in range(3):
        for z in range(T.NH):
            sel = rock & (tone == t_) & (hz == z) & (d > 3000)
            if sel.sum() > 30:
                ys, xs = np.nonzero(sel)
                vals, cnt = np.unique(arr[ys, xs, :3].reshape(-1, 3), axis=0, return_counts=True)
                ink[(t_, z)] = vals[cnt.argmax()]
    k = max(3, int(0.008 * W))
    steep = ndi.uniform_filter((slope > 33).astype(np.float32), k) > 0.5
    sel = snow & steep & (d > 3000)
    sel = ndi.binary_opening(sel, iterations=max(1, int(1.5 * s)))
    lit = ((asp > 60) & (asp < 200))                    # faces toward the morning sun (left/east side) lit
    for z in range(T.NH):
        for t_, m_ in ((2, lit), (0, ~lit)):
            key = (t_, z) if (t_, z) in ink else ((1, z) if (1, z) in ink else None)
            if key:
                arr[sel & m_ & (hz == z)] = ink[key]
    return Image.fromarray(arr)


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    r = R[tod]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        terr = (lab >= 1) & (lab < T.WATER_L)
        # crown_rock(img, sc, lab, s) is NOT applied: slope > 33 strips nearly all ice off the crown (the hero then
        # loses its white focal point); needs a gentler rule (rock only on the steepest ribs) before use
        sc.paint_base = np.asarray(img).copy()
        col_top = np.where(terr.any(axis=0), terr.argmax(axis=0), H)
        rng = np.random.default_rng(13)
        # (a) mist banks lying along the valley walls, below the crown (drift); feet behind nearer land
        d = np.nan_to_num(sc.dist, nan=1e12)
        if d.shape != (H, W):
            from scipy.ndimage import zoom
            d = zoom(d, (H / d.shape[0], W / d.shape[1]), order=0)
        cl = r["cloud"]
        lay = mo.layer(img)
        sx = int(sc.summit_x * W)
        sy = float(col_top[sx])
        sky.wisps(lay, 0.02 * W, 0.42 * W, sy + 0.20 * H, cl, n=2, length=(220, 360), thick=(8, 13), slope=-0.03,
                  seed=5, sun=SUN)
        sky.wisps(lay, 0.66 * W, 0.98 * W, sy + 0.26 * H, cl, n=2, length=(180, 300), thick=(7, 11), slope=0.02,
                  seed=8, sun=SUN)
        a = np.asarray(lay).copy()
        a[..., 3][terr & (d < 1500)] = 0
        lay = Image.fromarray(a, "RGBA")
        img = mo.mark("mist_banks", lay, img, dict(kind="drift", period_s=150, path=dict(dx=0.03)), depth="middle")
        dr = ImageDraw.Draw(img)
        # (b) the bog: a hand-drawn near floor (olive-gold), the winding Bujuku, the boardwalk
        gy = lambda x: H * 0.74 + 0.012 * H * np.sin(x / W * 5.0 + 0.6)          # noqa: E731
        xs = np.linspace(0, W, 200)
        dr.polygon([(float(x), float(gy(x))) for x in xs] + [(W, H), (0, H)], fill=r["bog"][1])
        dr.polygon([(float(x), float(gy(x) + 0.08 * H)) for x in xs] + [(W, H), (0, H)], fill=r["bog"][0])
        # the stream: from a far bend at the bog's top to a wide near reach, tea-brown with a pale sky glint
        river = []
        for t in np.linspace(0, 1, 50):
            cx_ = W * (0.56 + 0.10 * np.sin(t * 7.0) * t - 0.30 * t)
            cy_ = gy(W * 0.56) + 4 * s + (H * 1.02 - gy(W * 0.56)) * t ** 1.5
            hw = (2 + 34 * t ** 1.6) * s
            river.append((cx_, cy_, hw))
        dr.polygon([(c - w, y) for c, y, w in river] + [(c + w, y) for c, y, w in river[::-1]], fill=r["peat"][0])
        glint = (198, 210, 222) if not is_night else (96, 100, 160)
        dr.polygon([(c - w * 0.5, y) for c, y, w in river[20:]] + [(c - w * 0.1, y) for c, y, w in river[20:][::-1]],
                   fill=glint)
        # boardwalk: two planks wide, across the bog from lower right toward the valley
        bw = []
        for t in np.linspace(0, 1, 30):
            bx = W * (0.98 - 0.30 * t)
            by = H * 1.02 - (H * 1.02 - gy(bx) - 6 * s) * t
            hw = (22 * (1 - t) ** 1.3 + 2) * s
            bw.append((bx, by, hw))
        plank = (150, 120, 84) if not is_night else (58, 52, 96)
        dr.polygon([(c - w, y) for c, y, w in bw] + [(c + w, y) for c, y, w in bw[::-1]], fill=plank)
        for i in range(0, 30, 2):                                             # plank joints
            c, y, w = bw[i]
            dr.line([(c - w, y), (c + w, y)], fill=tuple(int(v * 0.7) for v in plank), width=max(2, int(s)))
        # tussocks in loose rows, small far, big near (skip the river and the boardwalk)
        skirt = r["peat"][1]
        items = []
        for i in range(150):
            x = rng.uniform(-0.02, 1.02) * W
            yb = gy(x) + (H - gy(x)) * rng.random() ** 1.3
            near = (yb - gy(x)) / (H - gy(x))
            w = (7 + 70 * near ** 1.5) * s
            if any(abs(y_ - yb) < 10 * s and abs(c - x) < hw + w * 0.6 for c, y_, hw in river + bw):
                continue
            items.append((yb, "t", x, w))
        for i in range(9):                                                    # lobelia columns
            x = rng.uniform(0.02, 0.6) * W if i % 3 else rng.uniform(0.62, 0.8) * W
            yb = gy(x) + (H - gy(x)) * rng.uniform(0.05, 0.7)
            near = (yb - gy(x)) / (H - gy(x))
            items.append((yb, "l", x, (22 + 120 * near) * s))
        for i, (x0, sz) in enumerate(((0.06, 230), (0.20, 120), (0.38, 70), (0.80, 90), (0.93, 200))):
            x = x0 * W
            yb = gy(x) + (H - gy(x)) * (0.85 if sz > 150 else 0.25)
            items.append((yb, "g", x, sz * s))
        for yb, kind, x, w in sorted(items):
            if kind == "t":
                tussock(dr, x, yb, w, r["tussock"], skirt, s)
            elif kind == "l":
                lobelia(dr, x, yb, w, r["lobelia"], s)
            else:
                groundsel(dr, x, yb, w, r["groundsel"], r["lobelia"], s, rng)
        # (c) life: a climber on the boardwalk; two birds (noon); a headlamp at night
        c, y_, w = bw[18]
        if not is_night:
            life.person(img, c, y_, 22 * s, (230, 140, 40), pack=(60, 80, 120), face=-1)
            lay = mo.layer(img)
            for bx, by, sp in ((0.30, 0.35, 13), (0.34, 0.33, 10)):
                life.bird(lay, bx * W, by * H, sp * s, (30, 28, 34, 255))
            img = mo.mark("birds", lay, img, dict(kind="cross", period_s=40, path=dict(dx=0.2)), depth="sky")
        else:
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            ld.ellipse([c - 3 * s, y_ - 20 * s, c + 3 * s, y_ - 14 * s], fill=tuple(P.ACCENT["headlamp"]) + (255,))
            img = mo.mark("headlamp", lay, img, dict(kind="blink", period_s=5), depth="foreground")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    args = sys.argv[1:]
    probe = "probe" in args
    which = [a for a in args if a not in ("probe", "night")] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "app" in which:
        if probe:
            sc.cast(1280, 820)
            T.render(sc, DAY, LAND, (1280, 820), 1, f"{T.OUT}/{PEAK}-h12.00-app.png", extras(DAY, motion.Motion(PEAK, "p")))
            if "night" in args:
                T.render(sc, NIGHT, LAND_N, (1280, 820), 1, f"{T.OUT}/{PEAK}-h21.00-app.png",
                         extras(NIGHT, motion.Motion(PEAK, "p")))
        else:
            sc.cast(2560, 1640)
            for hour, st in shots:
                mo = motion.Motion(PEAK, hour)
                T.render(sc, st, LAND if st is not NIGHT else LAND_N, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png",
                         extras(st, mo))
                if mo.items:
                    mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
