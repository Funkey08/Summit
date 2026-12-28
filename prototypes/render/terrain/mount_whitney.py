"""Mount Whitney (4,421 m) from Movie Road, Alabama Hills (1,473 m), looking WSW (Track T, slot 3, cycle 3).

Composed from references/mount-whitney (ref-2: Lone Pine Peak left, Whitney and the needles centre, first light;
ref-3/5: late-summer granite, cottonwoods, the brown Alabama Hills; ref-1/4/6: rounded orange boulder piles,
Movie Road, a camper van for scale) and _culture/notes.md (Alabama Hills boulders and arches, sagebrush,
rabbitbrush, Movie Road; western-film heritage: a rider; ravens, red-tailed hawk; WPA/railway posters of a sharp
blue crest over warm desert).

- far: the Sierra escarpment as one granite wall (cool pale grey, light raked from the left), the serrated crest
  of needles with Whitney's flat-topped block, Lone Pine Peak's pyramid left; late-summer snow only as streaks in
  the steep chutes; a lenticular Sierra wave cloud standing over the crest (drift);
- middle: the sagebrush fan (bajada) rising to the wall, Lone Pine Creek's cottonwood ribbon, the brown rough
  ridges of the Alabama Hills;
- near: Movie Road (pale tan dirt) winding between piles of rounded orange-tan granite boulders with dark desert
  varnish, sagebrush mounds and rabbitbrush; a camper van on the road, a rider on a horse, ravens and a hawk.
- night: the indigo house night lit from the noon side; the crest a pale moonlit wall; the van's lit window.
No buildings in this view (Lone Pine is behind the camera).
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import grain, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "mount-whitney"
SUN = "left"          # noon sun due south, 70 deg left of the WSW view axis: the wall is raked from the left

FRAME = dict(fov=26.0, exag=1.15, summit_x=0.60, summit_y=0.30, dmax_km=40, d0=900.0)

LAND = dict(
    treeline=2600, forest_slope=26, grass_slope=14, grass_below=2300,
    snow=dict(line=3950, amp=160, wavelength_m=600, slope_lo=34, slope_max=52, slope_m_per_deg=30,
              sun_az=180, aspect_m=260, seed=5),
    haze_km=[4.0, 10.0, 18.0], lake_tol=1.0, lake_max_m=1, mode=9, min_area=700,
    forest_smooth=dict(k=0.02, thr=0.6, over=0),
    tone_smooth=dict(k=0.05, mats=[T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.004, lit_area=0.002),
)


def _snap(c):
    return tuple(int(min(246, (v // 12) * 12 + 6)) for v in c)


R = {tod: dict(P.RAMPS[tod]) for tod in ("noon", "dusk", "night")}
R["noon"]["granite"] = P.ramp("#a4a8b0", 3, step=0.14, hue=0.06)          # cool pale grey Sierra granite
R["noon"]["sage"] = P.ramp("#a89a74", 3, step=0.10, hue=0.08)             # sagebrush fan, tan-sage
R["noon"]["pinyon"] = P.ramp("#5a6a52", 3, step=0.09, hue=0.10)
R["noon"]["boulder"] = P.ramp("#c88a56", 3, step=0.13, hue=0.08)          # orange-tan Alabama Hills granite
R["noon"]["shrub"] = P.ramp("#8a9470", 3, step=0.10, hue=0.08)            # sagebrush grey-green
R["noon"]["rabbit"] = P.ramp("#b4a850", 3, step=0.10, hue=0.08)           # rabbitbrush yellow-green
R["noon"]["cotton"] = P.ramp("#4e6e3a", 3, step=0.10, hue=0.10)           # cottonwood ribbon
R["noon"]["road"] = P.ramp("#dcc8a0", 3, step=0.07, hue=0.06)
R["dusk"]["granite"] = P.ramp("#9a8aa4", 3, step=0.14, hue=0.06)
R["dusk"]["sage"] = P.ramp("#a07e74", 3, step=0.10, hue=0.08)
R["dusk"]["pinyon"] = P.ramp("#4e5260", 3, step=0.09, hue=0.10)
R["dusk"]["boulder"] = P.ramp("#d07a56", 3, step=0.13, hue=0.08)
R["dusk"]["shrub"] = P.ramp("#7a7a74", 3, step=0.10, hue=0.08)
R["dusk"]["rabbit"] = P.ramp("#a88c5a", 3, step=0.10, hue=0.08)
R["dusk"]["cotton"] = P.ramp("#46544a", 3, step=0.10, hue=0.10)
R["dusk"]["road"] = P.ramp("#d4ae98", 3, step=0.07, hue=0.06)
N = P.RAMPS["night"]
R["night"].update(granite=N["rock_granite"], sage=N["meadow_dry"], pinyon=N["forest_pine"], boulder=N["rock_sandstone"],
                  shrub=N["moor"], rabbit=N["field_gold"], cotton=N["forest_broadleaf"], road=N["lane"])
for _tod in R:
    for _k in ("granite", "sage", "pinyon", "boulder", "shrub", "rabbit", "cotton", "road"):
        R[_tod][_k] = [_snap(c) for c in R[_tod][_k]]
# the night wall a step lighter so the moonlit crest is the brightest land
R["night"]["granite"] = [_snap(P.mix(c, (150, 156, 214), 0.25)) for c in R["night"]["granite"]]


def day_style(tod="noon"):
    r = R[tod]
    return dict(
        sun_az=185 if tod == "noon" else 95, sun_alt=48 if tod == "noon" else 6, tone_edges=[0.48, 0.80],
        sky_grad=[(236, 234, 222), (186, 210, 232), (110, 162, 222), (56, 108, 196)], sky_stops=[0, 0.12, 0.42, 1],
        sky=[(236, 234, 222)] * 8, haze=(186, 198, 216), haze_amt=[0.0, 0.08, 0.16, 0.24], snow_haze=0.04,
        pal=dict(snow=r["snow"], rock=r["granite"], forest=r["pinyon"], grass=r["sage"]),
        water=r["water_lake"][1], water_mix=0.5, water_dark=0.95, ripple=(230, 236, 240), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=110, moon=(0.0, 20.0, 9.0), moon_xy=(0.86, 0.13)),
                  moon_light=False, tod="night")
NIGHT["pal"] = dict(NIGHT["pal"], rock=R["night"]["granite"])
# dawn: the famous first light on the east face (ref-2): pink-gold granite, the desert still in shadow
DAWN = dict(day_style("dusk"),
            sky_grad=[(250, 214, 178), (238, 186, 170), (150, 150, 196), (74, 92, 168)], sky_stops=[0, 0.15, 0.5, 1],
            haze=(204, 176, 186), shadow_below=2350, shadow_amp=40, shadow_tilt=60)


# ------------------------------------------------------------------ the near desert
def boulder_pile(dr, cx, yb, w, h, ramp, varnish, rng, s, night_=False):
    """A pile of rounded, weathered granite blocks (Alabama Hills, ref-2/4/6): a few big base blocks and smaller
    pillows on top, each a matte two-tone body (shade ink, lit body shifted toward the sun) over a varnish crack
    line along its lower edge; no gloss highlights (those read as fruit), no angular faces."""
    blocks = []
    nb = int(rng.integers(2, 4))                            # base blocks resting on the ground line
    xs = np.sort(rng.uniform(-0.45, 0.45, nb))
    for u in xs:
        bw = w * rng.uniform(0.42, 0.62)
        bh = bw * rng.uniform(0.62, 0.8)
        blocks.append((cx + u * w * 0.7, yb, bw, bh))
    top = yb - max(b[3] for b in blocks) * 0.75
    for i in range(int(rng.integers(2, 5))):              # pillows stacked on the base, narrowing upward
        k = i + 1
        bw = w * rng.uniform(0.22, 0.4) * (1 - 0.12 * k)
        bh = bw * rng.uniform(0.66, 0.86)
        u = rng.uniform(-0.3, 0.3) * (1 - 0.15 * k)
        y = top - (k - 1) * bh * 0.7
        if yb - y + bh > h:
            break
        blocks.append((cx + u * w * 0.7, y, bw, bh))
    for (x, y, bw, bh) in blocks:
        dr.ellipse([x - bw / 2, y - bh * 1.05, x + bw / 2, y + bh * 0.06 + 1.5 * s], fill=varnish)
        dr.ellipse([x - bw / 2 + 1 * s, y - bh, x + bw / 2 - 1 * s, y], fill=ramp[0])
        dr.ellipse([x - bw / 2 + 1 * s, y - bh, x + bw * 0.22, y - bh * 0.16], fill=ramp[1])


def sagebrush(dr, x, yb, w, ramp, s):
    """Big sagebrush: a low round grey-green mound, wider than tall, no trunk; lit on the sun side."""
    h = w * 0.55
    dr.ellipse([x - w / 2, yb - h, x + w / 2, yb + h * 0.2], fill=ramp[0])
    dr.ellipse([x - w / 2 + 1 * s, yb - h, x + w * 0.15, yb - h * 0.2], fill=ramp[1])


def van(img, x, yb, L, body, is_night, s):
    """A camper van on the road (ref-2): boxy body, dark windows, roof box; a lit window at night."""
    dr = ImageDraw.Draw(img)
    h = L * 0.42
    dr.rectangle([x, yb - h, x + L, yb - h * 0.2], fill=body)
    dr.rectangle([x + L * 0.1, yb - h * 1.15, x + L * 0.55, yb - h], fill=tuple(int(c * 0.8) for c in body))
    win = (60, 70, 90) if not is_night else P.ACCENT["window_lit"]
    dr.rectangle([x + L * 0.62, yb - h * 0.85, x + L * 0.9, yb - h * 0.5], fill=(60, 70, 90) if not is_night
                 else (40, 40, 70))
    dr.rectangle([x + L * 0.15, yb - h * 0.8, x + L * 0.45, yb - h * 0.5], fill=win)
    for wx in (x + L * 0.2, x + L * 0.78):
        dr.ellipse([wx - h * 0.2, yb - h * 0.38, wx + h * 0.2, yb + h * 0.02], fill=(36, 34, 40))
    return [[x + L * 0.15, yb - h * 0.8, x + L * 0.45, yb - h * 0.5]] if is_night else []


def rider(img, x, yb, h, coat, horse, s):
    """A rider on a horse (the Alabama Hills' western-film heritage), side view, facing left."""
    dr = ImageDraw.Draw(img)
    bw, bh = h * 0.62, h * 0.26
    by = yb - h * 0.5
    dr.ellipse([x - bw / 2, by - bh / 2, x + bw / 2, by + bh / 2], fill=horse)
    for lx in (-0.24, -0.14, 0.16, 0.26):                    # legs
        dr.rectangle([x + lx * bw - h * 0.025, by, x + lx * bw + h * 0.025, yb], fill=horse)
    dr.polygon([(x - bw * 0.42, by - bh * 0.2), (x - bw * 0.62, by - h * 0.34), (x - bw * 0.76, by - h * 0.28),
                (x - bw * 0.5, by + bh * 0.1)], fill=horse)                    # neck + head
    dr.polygon([(x + bw * 0.48, by - bh * 0.2), (x + bw * 0.62, by + h * 0.2), (x + bw * 0.52, by + h * 0.22)],
               fill=tuple(int(c * 0.7) for c in horse))                         # tail
    dr.rectangle([x - h * 0.05, by - h * 0.42, x + h * 0.07, by - bh * 0.3], fill=coat)   # rider body
    dr.ellipse([x - h * 0.05, by - h * 0.53, x + h * 0.06, by - h * 0.42], fill=(200, 160, 128))
    dr.rectangle([x - h * 0.11, by - h * 0.55, x + h * 0.12, by - h * 0.52], fill=(110, 80, 50))   # hat brim
    dr.rectangle([x - h * 0.05, by - h * 0.61, x + h * 0.06, by - h * 0.53], fill=(110, 80, 50))


def lenticular(layer, cx, cy, w, h, inks):
    """A Sierra wave cloud: one long smooth lens tapering to points at both ends (no stacked plates: those read
    as a UFO), a lit upper half and a slightly shaded belly; nearly still (slow drift)."""
    dr = ImageDraw.Draw(layer)
    xs = np.linspace(-1, 1, 60)
    top = [(cx + u * w / 2, cy - h * (1 - u * u) ** 0.8 * (1 + 0.15 * u)) for u in xs]
    bot = [(cx + u * w / 2, cy + h * 0.45 * (1 - u * u) ** 1.2) for u in xs[::-1]]
    dr.polygon(top + bot, fill=tuple(inks[1][:3]) + (255,))
    mid = [(cx + u * w / 2, cy + h * 0.05 * (1 - u * u)) for u in xs[::-1]]
    dr.polygon(top[3:-3] + mid[3:-3], fill=tuple(inks[-1][:3]) + (255,))


def _vnoise(H, W, cell_y, cell_x, seed):
    from scipy.ndimage import zoom
    rng = np.random.default_rng(seed)
    g = rng.random((int(H / cell_y) + 3, int(W / cell_x) + 3)).astype(np.float32)
    z = zoom(g, (cell_y, cell_x), order=1)[:H, :W]
    return z * z * (3 - 2 * z)


def wall_ribs(img, sc, lab, s):
    """The escarpment as vertical granite buttresses and gullies (notes: 'the texture is vertical: long parallel
    buttresses and gullies running from the crest down to the fan'), instead of the DEM's round light blobs:
    at label level, the far rock's tone = the DEM light voted with a tall, narrow rib field (x quantised to 2 app
    px), inks read from the print (no new inks), then box-voted to the grain."""
    from scipy import ndimage as ndi
    W, H = img.size
    arr = np.asarray(img).copy()
    terr = (lab >= 1) & (lab < T.WATER_L)
    v = lab.astype(np.int32) - 1
    mat = (v // T.NH) // 3
    tone = (v // T.NH) % 3
    hz = v % T.NH
    d = np.nan_to_num(sc.dist, nan=0)
    rock = terr & (mat == T.ROCK) & (d > 8000)
    ink = {}
    for t_ in range(3):
        for z in range(T.NH):
            sel = rock & (tone == t_) & (hz == z)
            if sel.sum() > 30:
                ys, xs = np.nonzero(sel)
                vals, cnt = np.unique(arr[ys, xs, :3].reshape(-1, 3), axis=0, return_counts=True)
                ink[(t_, z)] = vals[cnt.argmax()]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xq = np.floor((xx + 0.08 * yy) / (2 * s)) * 2 * s                  # slight lean, 2-px quantised
    rib = _vnoise(H, W, 150 * s, 9 * s, 17)
    rib = rib[np.clip(yy.astype(np.int32), 0, H - 1), np.clip((xq - xq.min()).astype(np.int32), 0, W - 1)]
    rt = np.where(rib > 0.62, 2, np.where(rib < 0.32, 0, 1))
    nt = np.clip(np.round(0.55 * tone + 0.45 * rt), 0, 2).astype(np.int32)
    k = max(3, int(4 * s))
    votes = np.stack([ndi.uniform_filter(((nt == q) & rock).astype(np.float32), k) for q in range(3)])
    nv = np.argmax(votes, axis=0)
    for z in range(T.NH):
        for q in range(3):
            if (q, z) in ink:
                arr[rock & (nv == q) & (hz == z)] = ink[(q, z)]
    return Image.fromarray(arr)


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    r = R["dusk" if tod == "dawn" else tod]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        img = wall_ribs(img, sc, lab, s)
        sc.paint_base = np.asarray(img).copy()          # trail exporter: the rib repaint is land, not a motif
        terr = (lab >= 1) & (lab < T.WATER_L)
        col_top = np.where(terr.any(axis=0), terr.argmax(axis=0), H)
        sx = sc.summit_x * W
        sy = float(col_top[int(sx)])
        # (a) the wave cloud over the crest, right of the summit (out of the title's sky)
        lay = mo.layer(img)
        cl = r["cloud"] if not is_night else P.RAMPS["night"]["cloud"]
        lenticular(lay, sx + 0.16 * W, sy - 64 * s, 330 * s, 14 * s, cl)
        img = mo.mark("wave_cloud", lay, img, dict(kind="drift", period_s=240, path=dict(dx=0.01)), depth="sky")
        # (b) the cottonwood ribbon of Lone Pine Creek across the fan: one dark wavy band of round crowns
        d = np.nan_to_num(sc.dist, nan=1e12)
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(7)
        # row of the fan at ~6.5 km (from the label: first terrain row at that distance per column)
        rows = np.argmax(terr & (d < 6500) & (d > 6000), axis=0)
        has = (terr & (d < 6500) & (d > 6000)).any(axis=0)
        x = 0.30 * W
        while x < 0.86 * W:
            xi = int(x)
            if has[xi]:
                yb = rows[xi] + 2 * s
                cw = rng.uniform(7, 12) * s
                dr.ellipse([x - cw, yb - cw * 0.9, x + cw, yb + cw * 0.3], fill=r["cotton"][0])
                dr.ellipse([x - cw * 0.9, yb - cw * 0.9, x + cw * 0.2, yb - cw * 0.2], fill=r["cotton"][1])
            x += rng.uniform(5, 10) * s
        # (c) the near desert: a ground bank, Movie Road winding, boulder piles, sagebrush, rabbitbrush
        gy = lambda x: H * 0.80 + 0.03 * H * np.sin(x / W * 3.0 + 1.0)            # noqa: E731
        xs = np.linspace(0, W, 160)
        dr.polygon([(float(x), float(gy(x))) for x in xs] + [(W, H), (0, H)], fill=r["sage"][1])
        dr.polygon([(float(x), float(gy(x) + 0.07 * H)) for x in xs] + [(W, H), (0, H)], fill=r["sage"][0])
        # the road: from the frame foot (wide) winding up to a vanishing point on the bank
        road = []
        for t in np.linspace(0, 1, 40):
            cx_ = W * (0.42 + 0.16 * np.sin(t * 2.6) * (1 - t) + 0.05 * t)
            cy_ = H * 1.02 - (H * 1.02 - gy(W * 0.5) - 4 * s) * t
            hw = (0.11 * W) * (1 - t) ** 1.4 + 2 * s
            road.append((cx_, cy_, hw))
        dr.polygon([(c - w, y) for c, y, w in road] + [(c + w, y) for c, y, w in road[::-1]], fill=r["road"][1])
        dr.polygon([(c + w * 0.55, y) for c, y, w in road] + [(c + w, y) for c, y, w in road[::-1]],
                   fill=r["road"][2])                                         # the sunlit berm side
        for i in range(26):
            x = rng.uniform(0, W)
            yb = rng.uniform(gy(x) + 10 * s, H * 0.99)
            near = (yb - gy(x)) / (H - gy(x))
            wd = (10 + 34 * near) * s
            if any(abs(x - c) < w + wd for c, y_, w in road if abs(y_ - yb) < 8 * s):
                continue
            sagebrush(dr, x, yb, wd, r["rabbit"] if i % 5 == 0 else r["shrub"], s)
        varnish = _snap(tuple(int(c * 0.62) for c in r["boulder"][0]))
        # far piles (the brown Alabama Hills ridges) then near piles, back to front
        for x, w, h in ((0.07, 150, 120), (0.24, 110, 70), (0.80, 130, 90), (0.95, 120, 140)):
            boulder_pile(dr, x * W, gy(x * W) + 4 * s, w * s, h * s, r["boulder"], varnish, rng, s, is_night)
        for x, w, h in ((0.04, 300, 300), (0.90, 330, 330)):
            boulder_pile(dr, x * W, H * 0.98, w * s, h * s, r["boulder"], varnish, rng, s, is_night)
        # (d) life: the camper van on the road, a rider, ravens and a hawk
        lit_rects = []
        c, y_, w = road[24]
        lit_rects += van(img, c - 20 * s, y_, 40 * s, _snap((222, 214, 196)) if not is_night else (60, 60, 100),
                         is_night, s)
        if not is_night:
            c2, y2, w2 = road[12]
            rider(img, c2 + w2 * 0.2, y2, 44 * s, (160, 60, 46), (120, 76, 48), s)
            lay = mo.layer(img)
            for bx, by, sp in ((0.30, 0.20, 16), (0.34, 0.24, 12), (0.80, 0.14, 22)):
                life.bird(lay, bx * W, by * H, sp * s, (30, 28, 34, 255))
            img = mo.mark("ravens_hawk", lay, img, dict(kind="cross", period_s=40, path=dict(dx=0.2)), depth="sky")
        # (no night.glows on the van: at this size the glow reads as a brown blob; the lit window alone reads)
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
                T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
                if mo.items:                    # trail_export replays main() without rendering the night
                    mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
