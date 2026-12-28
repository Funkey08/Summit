"""Mount Elbrus (5,642 m) from the Peak of Three Seas above Azau (3,479 m), looking NNE (Track T, slot 3, cycle 4).

Composed from references/elbrus (ref-1/2/3: the two broad snow domes of almost equal height with a wide saddle,
small dark rock crowns, white upper half over a dark lava-and-ash lower mountain; ref-4/5: dark grey-brown schist
crest with rusty scree, angular flat slabs and old snow patches, cumulus rising out of the Azau valley) and
_culture/notes.md (Caucasus: Mir station and the Garabashi barrel huts, the cable car, climbers' headlamps at night,
alpine choughs, a cairn of flat slabs on the crest).

- far: the twin domes, white; shade a saddle wedge on the East dome plus one broad face on the West dome (two equally
  lit lobes read as bulbs); late-summer snow line ~3,900 m with rock outcrops; a small banner cloud off the East
  summit (puff);
- middle: dark lava/ash lower slopes with snow streaks; Garabashi barrels + Mir station + the cable-car line;
  afternoon cloud lying in the Azau trough (drift), its foot behind the near crest;
- near: the dark scree crest of the viewpoint: angular flat slabs in two values, old snow patches in hollows, a cairn of
  stacked flat slabs, a climber with poles; choughs (cross).
- night: the indigo house night lit from the noon side; the domes the brightest land; lit barrels/Mir windows;
  a string of climbers' headlamps on the snow slope toward the saddle (the real summit push starts at ~2-3 am).
No villages in this view (Azau's hotels are hidden in the valley below).
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import grain, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "elbrus"
SUN = "right"         # light raked from the right (SE), so the two domes are not lit alike

FRAME = dict(fov=34.0, exag=1.15, summit_x=0.55, summit_y=0.27, dmax_km=40, d0=250.0)

LAND = dict(
    treeline=2500, forest_slope=26, grass_slope=14, grass_below=3000,
    snow=dict(line=3900, amp=170, wavelength_m=520, slope_lo=36, slope_max=55, slope_m_per_deg=26,
              sun_az=200, aspect_m=220, seed=7),
    haze_km=[3.0, 8.0, 16.0], lake_tol=1.0, lake_max_m=1, mode=9, min_area=700,
    forest_smooth=dict(k=0.02, thr=0.6, over=0),
    tone_smooth=dict(k=0.06, mats=[T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.006, lit_area=0.003),
)

R = {tod: dict(P.RAMPS[tod]) for tod in ("noon", "dusk", "night")}
R["noon"]["lava"] = P.ramp("#5e4c4a", 3, step=0.11, hue=0.08)          # black-brown lava and ash
R["noon"]["scree"] = P.ramp("#5c504a", 3, step=0.12, hue=0.08)         # dark grey-brown schist crest
R["noon"]["rust"] = P.ramp("#8a5a44", 3, step=0.11, hue=0.08)          # rusty scree
R["noon"]["ash"] = P.ramp("#7a6e62", 3, step=0.10, hue=0.08)
R["noon"]["snowx"] = P.ramp("#e4ecf6", 3, step=0.09, hue=0.05)
R["dusk"]["lava"] = P.ramp("#5a4250", 3, step=0.11, hue=0.08)
R["dusk"]["scree"] = P.ramp("#544652", 3, step=0.12, hue=0.08)
R["dusk"]["rust"] = P.ramp("#8a5048", 3, step=0.11, hue=0.08)
R["dusk"]["ash"] = P.ramp("#7a6062", 3, step=0.10, hue=0.08)
R["dusk"]["snowx"] = P.ramp("#f2ccc4", 3, step=0.09, hue=0.05)
N = P.RAMPS["night"]
R["night"].update(lava=N["rock_volcanic"], scree=N["rock_gneiss"], rust=N["rock_sandstone"], ash=N["moor"],
                  snowx=N["snow"])


def day_style(tod="noon"):
    r = R[tod]
    return dict(
        sun_az=125 if tod == "noon" else 265, sun_alt=44 if tod == "noon" else 7, tone_edges=[0.5, 0.82],
        sky_grad=[(232, 236, 236), (176, 204, 232), (96, 146, 214), (42, 88, 182)], sky_stops=[0, 0.12, 0.42, 1],
        sky=[(232, 236, 236)] * 8, haze=(178, 194, 218), haze_amt=[0.0, 0.10, 0.18, 0.26], snow_haze=0.03,
        pal=dict(snow=r["snowx"], rock=r["lava"], forest=r["forest_pine"], grass=r["ash"]),
        water=r["water_lake"][1], water_mix=0.5, water_dark=0.95, ripple=(230, 236, 240), tod=tod,
    )


DAY = day_style("noon")
LAND_N = dict(LAND, mode=11, min_area=1400)          # night: calmer label regions (snow/rock edges speckle more)
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=80, moon=(0.0, 20.0, 9.0), moon_xy=(0.88, 0.12)),
                  moon_light=False, tod="night")
# dusk: the domes glow pink-gold at sunset (notes), the crest already in shadow
DUSK = dict(day_style("dusk"),
            sky_grad=[(250, 206, 168), (236, 178, 170), (146, 146, 196), (66, 82, 160)], sky_stops=[0, 0.15, 0.5, 1],
            haze=(200, 170, 184), shadow_below=3700, shadow_amp=60, shadow_tilt=50)

# real places on the south side (approximate; each drawn only if it falls in the frame)
GARABASHI = (43.2985, 42.4680, 3750.0)
MIR = (43.2865, 42.4640, 3500.0)
PRIYUT = (43.3170, 42.4560, 4130.0)
SADDLE = (43.3500, 42.4440, 5300.0)


def project(sc, img, lat, lon, h):
    az, d = T.inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    ang = float(T.elevation_angle(h, float(d), sc.h0))
    k = img.size[0] / sc.W
    X = (sc.W / 2 + (((float(az) - sc.az_c + 180) % 360) - 180) * sc.ppx) * k
    Y = (sc.hy - ang * sc.ppy) * k
    return X, Y, float(d)


def slab(dr, x, yb, w, h, lit, shade, rng, tilt=0.0):
    """An angular flat slab: a low irregular quadrilateral with a lit top face and a shade front (no round buns)."""
    a = rng.uniform(-0.15, 0.15)
    top = [(x - w / 2, yb - h * (0.55 + a)), (x - w * 0.18, yb - h * (1.0 + tilt)),
           (x + w * 0.38, yb - h * (0.92 - tilt)), (x + w / 2, yb - h * (0.5 - a))]
    dr.polygon(top + [(x + w / 2, yb), (x - w / 2, yb)], fill=shade)
    dr.polygon(top + [(x + w * 0.42, yb - h * (0.36 - a)), (x - w * 0.44, yb - h * (0.42 + a))], fill=lit)


def cairn(dr, x, yb, h, ramp, rng):
    """A cairn of stacked flat angular slabs, narrowing upward (ref-4): uneven widths, thicknesses and offsets
    (an even taper reads as a stepped pyramid)."""
    y = yb
    w = h * 0.8
    k = 0
    lit2 = P.snap(P.mix(ramp[1], ramp[2], 0.5))
    while y > yb - h and w > h * 0.14:
        sh = h * rng.uniform(0.11, 0.16)
        cx = x + rng.uniform(-0.035, 0.035) * h
        slab(dr, cx, y, w * rng.uniform(0.92, 1.08), sh, lit2 if k % 2 else ramp[1], ramp[0], rng,
             tilt=rng.uniform(-0.06, 0.06))
        y -= sh * rng.uniform(0.72, 0.85)
        w *= rng.uniform(0.80, 0.9)
        k += 1


def _zig(p, q, n, amp, rng):
    """Points from p to q with a zigzag offset (lit/shade edges drawn straight read as spotlight beams)."""
    (x0, y0), (x1, y1) = p, q
    out = []
    L = max(1.0, np.hypot(x1 - x0, y1 - y0))
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    for i in range(n + 1):
        t = i / n
        a = 0 if i in (0, n) else amp * rng.uniform(-1, 1)
        out.append((x0 + t * (x1 - x0) + nx * a, y0 + t * (y1 - y0) + ny * a))
    return out


def dome_shade(img, lab, col_top, sx, s):
    """Twin domes (STYLE / pitfall: two equally lit lobes read as bulbs): one broad shade face on the West dome
    (its west flank, away from the right-hand sun) and a saddle wedge on the East dome's saddle side. Snow only,
    inks read from the print per haze step (no new inks)."""
    W, H = img.size
    arr = np.asarray(img).copy()
    terr = (lab >= 1) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = (v // T.NH) // 3
    tone = (v // T.NH) % 3
    hz = v % T.NH
    snow = terr & (mat == T.SNOW)
    ink = {}
    for t_ in range(3):
        for z in range(T.NH):
            sel = snow & (tone == t_) & (hz == z)
            if sel.sum() > 30:
                ys, xs = np.nonzero(sel)
                vals, cnt = np.unique(arr[ys, xs, :3].reshape(-1, 3), axis=0, return_counts=True)
                ink[(t_, z)] = vals[cnt.argmax()]
    a, b = int(sx - 0.10 * W), int(sx + 0.08 * W)
    wx = a + int(np.argmin(col_top[a:b]))
    wy = float(col_top[wx])
    c, e = wx + int(0.04 * W), min(W - 1, wx + int(0.36 * W))
    ex = c + int(np.argmin(col_top[c:e]))
    ey = float(col_top[ex])
    gx = wx + int(np.argmax(col_top[wx:ex]))
    gy = float(col_top[gx])
    rng = np.random.default_rng(21)
    from scipy import ndimage as ndi
    asp = np.nan_to_num(_fit(_SC[0].aspect, H, W), nan=0.0)
    yy, xx = np.mgrid[0:H, 0:W]
    # West dome: its broad west-facing flank (aspect SW-NW), taken from the DEM so the edge follows the real
    # spurs (polygon edges drawn by hand read as ruled lines), within a broad zone left of the summit
    zone_w = xx < ex + 0.06 * W
    from scipy.ndimage import zoom as _zoom
    nz = _zoom(np.random.default_rng(4).random((10, 16)).astype(np.float32), (H / 10, W / 16), order=1)[:H, :W]
    zone_w &= ~((xx > gx - 0.01 * W + 0.9 * (yy - gy) + 0.05 * W * (nz - 0.5)) & (yy > gy + (0.12 + 0.08 * nz) * H))
    west_face = ((asp > 195) & (asp < 340)).astype(np.float32)
    k = max(3, int(0.018 * W))
    west_face = ndi.uniform_filter(west_face, k) > 0.5
    # East dome: the saddle wedge = its west-facing flank just above the saddle
    zone_e = (xx > gx - 0.01 * W) & (xx < ex + 0.05 * W) & (yy < gy + 0.14 * H)
    east_face = ((asp > 200) & (asp < 330)).astype(np.float32)
    east_face = ndi.uniform_filter(east_face, k) > 0.5
    sel = snow & zone_w & (west_face | ((xx > gx - 0.01 * W) & east_face))
    sel = ndi.binary_opening(sel, iterations=max(1, int(2 * s)))
    for z in range(T.NH):
        if (0, z) in ink:
            arr[sel & (hz == z) & (tone > 0)] = ink[(0, z)]
    return Image.fromarray(arr), (wx, wy), (gx, gy), (ex, ey)


_SC = [None]


def _fit(a, H, W):
    if a.shape == (H, W):
        return a
    from scipy.ndimage import zoom
    return zoom(a, (H / a.shape[0], W / a.shape[1]), order=0)


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    r = R["dusk" if tod == "dawn" else tod]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        terr = (lab >= 1) & (lab < T.WATER_L)
        d = np.nan_to_num(sc.dist, nan=1e12)
        if d.shape != (H, W):
            from scipy.ndimage import zoom
            d = zoom(d, (H / d.shape[0], W / d.shape[1]), order=0)
        col_top = np.where(terr.any(axis=0), terr.argmax(axis=0), H)
        sx = sc.summit_x * W
        _SC[0] = sc
        img, west, sad, east = dome_shade(img, lab, col_top, sx, s)
        sc.paint_base = np.asarray(img).copy()          # trail exporter: the dome repaint is land, not a motif
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(11)
        lit_rects = []
        # (a) the south-side stations: Garabashi barrels, Mir station, the cable car line between them
        pts = {}
        for nm, (la, lo, h) in dict(garabashi=GARABASHI, mir=MIR, priyut=PRIYUT, saddle=SADDLE).items():
            X, Y, dd = project(sc, img, la, lo, h)
            pts[nm] = (X, Y)
        print("  places:", {k: (round(v[0] / s), round(v[1] / s)) for k, v in pts.items()})
        hut = (196, 64, 52) if not is_night else (70, 56, 96)
        steel = (184, 188, 196) if not is_night else (96, 98, 140)
        gx, gy_ = pts["garabashi"]
        if 0 < gx < W and 0 < gy_ < H:
            for i in range(7):                               # barrel huts: short horizontal cylinders, 2 rows
                bx = gx + (i - 3) * 6 * s + (3 * s if i % 2 else 0)
                by = gy_ + (i % 2) * 4 * s
                dr.rounded_rectangle([bx - 2.6 * s, by - 3 * s, bx + 2.6 * s, by], radius=1.5 * s,
                                     fill=steel if i % 3 else hut)
                if is_night and i % 2 == 0:
                    lit_rects.append([bx - 1 * s, by - 2 * s, bx + 1 * s, by - 0.5 * s])
        mx, my = pts["mir"]
        if 0 < mx < W and 0 < my < H:
            dr.rectangle([mx - 8 * s, my - 6 * s, mx + 8 * s, my], fill=(150, 156, 166) if not is_night else (60, 62, 104))
            dr.rectangle([mx - 8 * s, my - 6 * s, mx + 8 * s, my - 4.5 * s], fill=(90, 98, 120) if not is_night
                         else (40, 40, 76))
            if is_night:
                for wx in (-5, -1, 3):
                    lit_rects.append([mx + wx * s, my - 3.5 * s, mx + (wx + 2) * s, my - 1.5 * s])
            # cable: from Mir up to Garabashi with pylons
            if 0 < gx < W:
                dr.line([(mx + 6 * s, my - 6 * s), (gx, gy_ - 3 * s)], fill=(40, 40, 52) if not is_night
                        else (70, 70, 110), width=max(2, int(1.0 * s)))
                for t in (0.33, 0.66):
                    px_, py_ = mx + 6 * s + t * (gx - mx - 6 * s), my - 6 * s + t * (gy_ - my + 3 * s)
                    dr.rectangle([px_ - 1 * s, py_, px_ + 1 * s, py_ + 7 * s], fill=(50, 50, 60))
        # (b) cloud in the Azau trough: a low belt whose foot hides behind the nearer crest (land < 3 km)
        lay = mo.layer(img)
        cl = r["cloud"] if not is_night else P.RAMPS["night"]["cloud"]
        near = terr & (d < 2500)
        nt = np.where(near.any(axis=0), np.argmax(near, axis=0), H)
        seg = nt[: int(0.40 * W)]
        base = float(np.median(seg[seg < H])) + 14 * s if (seg < H).any() else H * 0.72
        sky.cloud_belt(lay, -0.05 * W, 0.40 * W, base, 30, cl, SUN, seed=4, lobe=38, near=near)
        img = mo.mark("azau_cloud", lay, img, dict(kind="drift", period_s=180, path=dict(dx=0.04)), depth="middle")
        dr = ImageDraw.Draw(img)
        # (d) the near scree crest of the viewpoint (hand-drawn bank, ref-4): dark schist with rusty scree,
        # angular slabs, old snow patches in hollows
        gy = lambda x: H * 0.83 - 0.05 * H * (x / W) + 0.012 * H * np.sin(x / W * 9.0 + 1.0)   # noqa: E731
        xs = np.linspace(0, W, 200)
        crest = [(float(x), float(gy(x) + rng.uniform(-1.5, 1.5) * s)) for x in xs]
        dr.polygon(crest + [(W, H), (0, H)], fill=r["scree"][1])
        dr.polygon([(float(x), float(gy(x) + 0.045 * H + 0.01 * H * np.sin(x / W * 13))) for x in xs] + [(W, H), (0, H)],
                   fill=r["scree"][0])
        # rusty scree: a few broad low fans of rust slabs (ragged hand-drawn aprons read as totems)
        rust_x = (0.10, 0.47, 0.69)
        # old snow patches in hollows (flat angular lenses, a lit top)
        sn = r["snowx"]
        for x0, w0 in ((0.20, 90), (0.58, 60), (0.86, 110)):
            xc = x0 * W
            yb = gy(xc) + 0.06 * H
            w = w0 * s
            dr.polygon([(xc - w / 2, yb), (xc - w * 0.3, yb - 7 * s), (xc + w * 0.25, yb - 9 * s), (xc + w / 2, yb - 2 * s),
                        (xc + w * 0.3, yb + 5 * s), (xc - w * 0.2, yb + 4 * s)], fill=sn[1])
            dr.polygon([(xc - w * 0.3, yb - 7 * s), (xc + w * 0.25, yb - 9 * s), (xc + w * 0.4, yb - 4 * s),
                        (xc - w * 0.35, yb - 3 * s)], fill=sn[2])
        # slabs: far small along the crest, near big at the foot
        for i in range(40):
            if i < 12:                                   # rust slabs clustered in fans below the crest
                xc = rust_x[i % 3] * W
                yb = rng.uniform(gy(xc) + 8 * s, H * 1.01)
                x = xc + rng.normal(0, 0.02 * W + 0.06 * W * (yb - gy(xc)) / H)
            else:
                x = rng.uniform(-0.02, 1.02) * W
                yb = rng.uniform(gy(x) + 6 * s, H * 1.01)
            near_ = (yb - gy(x)) / max(1.0, H - gy(x))
            w = (16 + 80 * near_ ** 1.3) * s * rng.uniform(0.7, 1.3)
            ramp_ = r["rust"] if i < 12 else r["scree"]
            slab(dr, x, yb, w, w * rng.uniform(0.28, 0.42), P.snap(P.mix(ramp_[1], ramp_[2], 0.5)), ramp_[0], rng,
                 tilt=rng.uniform(-0.1, 0.1))
        # the cairn in the near ground, right (ref-4: ~1.3 m of stacked flat slabs a few metres away)
        cx_ = 0.87 * W
        cairn(dr, cx_, H * 0.975, 125 * s, r["scree"], np.random.default_rng(5))
        # a small Russian tricolour climbers left wedged in the cairn (flat stripes; flutters)
        lay = mo.layer(img)
        fc = [(244, 244, 240), (40, 84, 170), (206, 44, 44)] if not is_night else [(150, 152, 200), (40, 46, 110),
                                                                                   (110, 40, 80)]
        life.flag(lay, cx_ + 4 * s, H * 0.975 - 112 * s, 64 * s, fc, pole=(50, 46, 50) if not is_night else (30, 28, 56))
        img = mo.mark("cairn_flag", lay, img, dict(kind="flutter", period_s=2), depth="foreground")
        dr = ImageDraw.Draw(img)
        # a climber with poles on the crest left of the cairn
        if not is_night:
            px_ = 0.70 * W
            life.person(img, px_, gy(px_) + 2 * s, 26 * s, (200, 60, 44), pack=(40, 70, 120), face=1)
            dr = ImageDraw.Draw(img)
            dr.line([(px_ + 5 * s, gy(px_) - 12 * s), (px_ + 8 * s, gy(px_) + 2 * s)], fill=(60, 60, 70), width=max(2, int(s)))
        # (e) life in the sky: alpine choughs (noon)
        if not is_night:
            lay = mo.layer(img)
            for bx, by, sp in ((0.22, 0.30, 12), (0.26, 0.27, 10), (0.30, 0.31, 9), (0.80, 0.42, 14)):
                life.bird(lay, bx * W, by * H, sp * s, (24, 22, 28, 255))
            img = mo.mark("choughs", lay, img, dict(kind="cross", period_s=40, path=dict(dx=0.2)), depth="sky")
        # (f) night: lit windows, a string of headlamps from Priyut toward the saddle
        if is_night:
            for rc in lit_rects:
                ImageDraw.Draw(img).rectangle(rc, fill=P.ACCENT["window_lit"])
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            (ax, ay), (bx, by) = pts["priyut"], pts["saddle"]
            for i, t in enumerate(np.linspace(0.30, 0.75, 7)):
                hx = ax + t * (bx - ax) + 6 * s * np.sin(t * 20)
                hy = ay + t * (by - ay)
                if 2 < hx < W - 2 and 2 < hy < H - 2 and terr[int(hy), int(hx)]:
                    ld.ellipse([hx - 2.2 * s, hy - 2.2 * s, hx + 2.2 * s, hy + 2.2 * s],
                               fill=tuple(P.ACCENT["headlamp"]) + (255,))
            img = mo.mark("headlamps", lay, img, dict(kind="blink", period_s=6), depth="hero")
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
                T.render(sc, NIGHT, LAND, (1280, 820), 1, f"{T.OUT}/{PEAK}-h21.00-app.png",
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
