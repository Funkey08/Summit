"""Kilimanjaro from the Moshi plains as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python kilimanjaro.py [app] [wall]
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402

# farmland and savanna greens, montane forest, heath olive, alpine-desert ochre and rust, violet lava, white ice
HYPS_DAY = [(700, (150, 170, 92)), (1400, (110, 150, 80)), (2000, (62, 120, 74)), (2800, (56, 108, 76)),
            (3300, (150, 160, 94)), (3800, (206, 176, 102)), (4300, (214, 148, 88)), (4800, (184, 110, 92)),
            (5300, (146, 116, 146)), (5700, (176, 168, 200)), (5900, (236, 238, 246))]
HYPS_NIGHT = [(700, (34, 50, 62)), (2000, (24, 50, 66)), (3300, (44, 62, 82)), (4300, (70, 66, 100)),
              (5300, (88, 84, 132)), (5900, (150, 156, 200))]

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=80, sun_alt=50, sub=True, occ_ratio=1.6, occ_add=2000,
    shade=(96, 92, 150), light=(255, 244, 214), shade_amt=0.4, light_amt=0.25,
    snowrule=(5450, 30, (248, 250, 252), 0.9),
    haze=(200, 214, 226), haze_km=[8, 20, 40], haze_amt=[0.0, 0.06, 0.14, 0.24],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(96, 150, 210), (114, 164, 216), (136, 180, 222), (160, 196, 226), (186, 210, 228), (210, 222, 226),
         (232, 230, 216)], sky_bot=0.55,
    g_window=(60, 50, 50), g_trunk=(70, 52, 40), g_acacia=(92, 120, 60), g_elephant=(118, 112, 116),
    g_giraffe=(204, 150, 70), g_mud=(160, 104, 70), g_thatch=(200, 166, 96), g_shuka=(204, 40, 36),
    g_shadow=(40, 40, 30, 70), g_size=16,
    cloud_lit=(252, 252, 248), cloud_shade=(206, 214, 230), cloud_line=(176, 186, 206),
    bank_hi=(204, 178, 104), bank_lo=(150, 116, 70), bank_line=(160, 132, 80), bank_ridge=(130, 108, 64),
    g_tin=(150, 158, 168), g_wall_tz=[(230, 220, 196), (178, 122, 86)], g_banana=(62, 132, 58),
    g_banana2=(98, 160, 66), g_banana_stem=(104, 112, 58))

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=250, sun_alt=35,
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.45, light_amt=0.3,
             snowrule=(5450, 30, (196, 206, 240), 0.9),
             haze=(52, 60, 108), haze_amt=[0.0, 0.06, 0.14, 0.22],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(12, 16, 44), (16, 22, 56), (22, 28, 68), (28, 36, 82), (38, 46, 96), (50, 58, 110), (64, 72, 122)],
             stars=520, moon=(0.86, 0.12, 14), moon_col=(252, 244, 214), moon_rings=[(36, 44, 92), (46, 54, 104)],
             g_window=(255, 200, 110), g_trunk=(26, 24, 36), g_acacia=(22, 34, 46), g_elephant=(40, 40, 58),
             g_giraffe=(60, 50, 60), g_mud=(54, 44, 60), g_thatch=(70, 62, 70), g_shuka=(110, 36, 50),
             g_zebra=(110, 110, 130), g_zebra_stripe=(20, 20, 30), g_shadow=(0, 0, 20, 70),
             cloud_lit=(150, 160, 206), cloud_shade=(84, 92, 144), cloud_line=(110, 120, 176),
             bank_hi=(40, 46, 64), bank_lo=(14, 16, 28), bank_line=(30, 34, 52), bank_ridge=(60, 68, 100),
             g_tin=(70, 76, 100), g_wall_tz=[(80, 82, 104), (60, 52, 66)], g_banana=(22, 40, 44),
             g_banana2=(30, 52, 54), g_banana_stem=(24, 34, 36))

DAWN = dict(DAY, sun_az=95, sun_alt=10, shade=(110, 90, 150), light=(255, 210, 170), light_amt=0.4, shade_amt=0.35,
            snowrule=(5450, 30, (255, 226, 214), 0.9),
            sky=[(110, 124, 186), (150, 146, 196), (196, 166, 194), (236, 184, 176), (250, 204, 166), (252, 224, 182),
                 (252, 238, 206)], haze=(218, 196, 204),
            cloud_lit=(255, 236, 222), cloud_shade=(214, 190, 208), cloud_line=(196, 168, 190))

# c5: varied tin roofs (new grey, rusted, painted blue and green) and walls (whitewash, mud, ochre)
DAY["g_tins"] = DAWN["g_tins"] = [(150, 158, 168), (160, 92, 64), (84, 120, 150), (96, 132, 96), (176, 180, 186)]
DAY["g_wall_tz"] = DAWN["g_wall_tz"] = [(230, 220, 196), (178, 122, 86), (204, 160, 104), (240, 236, 224)]
NIGHT["g_tins"] = [(70, 76, 100), (78, 56, 64), (52, 66, 96), (60, 76, 80)]
NIGHT["g_wall_tz"] = [(80, 82, 104), (60, 52, 66), (72, 64, 76)]

import numpy as _np

# raised savanna bank in front of the plain (Amboseli/Moshi grassland), its crest at ~0.83 H: it hides the long
# straight plain contour and lifts the herds into the middle of the frame, leaving a calm foot
_CX = [0.0, 0.15, 0.32, 0.5, 0.68, 0.85, 1.0]
_CY = [0.815, 0.825, 0.838, 0.842, 0.835, 0.826, 0.818]


def crest(fx):
    return float(_np.interp(fx, _CX, _CY)) + 0.003 * math.sin(fx * 19.0 + 0.4)


def glyphs():
    g = []
    # the savanna bank: acacias at each edge, an elephant family, a Maasai pair, zebras, giraffes, a boma of huts
    fg = [("acacia", 0.065, 0.05, 3.2), ("acacia", 0.935, 0.045, 2.8), ("hut", 0.135, 0.012, 1.25),
          ("hut", 0.168, 0.018, 1.05), ("elephant", 0.25, 0.04, 1.7), ("elephant", 0.315, 0.035, 1.35),
          ("elephant", 0.355, 0.038, 0.9), ("maasai", 0.455, 0.04, 1.9), ("maasai", 0.478, 0.036, 1.75),
          ("zebra", 0.62, 0.03, 1.4), ("zebra", 0.665, 0.036, 1.3), ("zebra", 0.70, 0.028, 1.2),
          ("giraffe", 0.80, 0.04, 1.9), ("giraffe", 0.845, 0.03, 1.5)]
    for i, (k, fx, dy, s) in enumerate(fg):
        g.append(dict(kind=k, fx=fx, fy=crest(fx) + dy, size=s, check=False, seed=i + 1))
    # farm belt on the lower slopes (Chagga home gardens): banana groves around tin-roofed houses, in clusters
    rng = _np.random.default_rng(11)
    for j, (cx, cy) in enumerate([(0.08, 0.735), (0.27, 0.745), (0.48, 0.755), (0.66, 0.735), (0.86, 0.72),
                                  (0.38, 0.705), (0.76, 0.69)]):
        far = cy < 0.715
        sz = 0.75 if far else 1.0
        items = [("chagga", rng.uniform(-0.012, 0.012), 0.004, sz * 1.0)]
        if rng.random() < 0.5:
            items.append(("chagga", rng.uniform(0.02, 0.03), 0.0, sz * 0.85))
        for k in range(5 if not far else 4):
            items.append(("banana", rng.uniform(-0.045, 0.045), rng.uniform(-0.006, 0.012), sz * rng.uniform(0.9, 1.15)))
        items.sort(key=lambda t: t[2])
        for k, (kind, dx, dy, s) in enumerate(items):
            g.append(dict(kind=kind, fx=cx + dx, fy=cy + dy, size=s, seed=100 + 10 * j + k))
    # far plain under the bank: a few small acacias
    for i, fx in enumerate((0.2, 0.41, 0.58, 0.73)):
        g.append(dict(kind="acacia", fx=fx, fy=crest(fx) - 0.012, size=0.65, seed=60 + i))
    return g


def cloud_belt(img, sc, st, ss, terr):
    """Cycle 3 belt: billowed and uneven, edge to edge in two tiers. A few heaps tower (lobes larger and lifted where a
    heap envelope peaks, tapered lift), low stretches between them; a paler back tier peeks over; the underside hangs in
    broad uneven lobes with a greyer shaded band; a sun-side lit crown on every lobe."""
    from PIL import ImageDraw
    from scipy import ndimage as ndi
    W, H = img.size
    h = _np.nan_to_num(sc.h, nan=-1.0)
    band = terr & (h > 2500) & (h < 3000)
    rows = _np.arange(H)[:, None].repeat(W, 1)
    cnt = band.sum(0)
    yb = _np.where(cnt > 0, (rows * band).sum(0) / _np.maximum(cnt, 1), _np.nan)
    ok = ~_np.isnan(yb)
    if not ok.any():
        return img
    xs = _np.arange(W)
    yb = _np.interp(xs, xs[ok], yb[ok])
    yb = ndi.uniform_filter1d(yb, max(3, int(0.12 * W)), mode="nearest")
    thick = 0.026 * H
    xi = _np.arange(0, W + 1, 2, dtype=float)
    base = _np.interp(xi, xs, yb)

    def heaps(seed):
        r_ = _np.random.default_rng(seed)
        g = _np.zeros(len(xi))
        for _ in range(5):
            c, w, a = r_.uniform(-0.05, 1.05) * W, r_.uniform(0.05, 0.11) * W, r_.uniform(0.5, 1.0)
            # c5: flat-topped (super-Gaussian) heap lifts: rounded heap tops instead of a peaked crown
            g = _np.maximum(g, a * _np.exp(-((xi - c) / (1.15 * w)) ** 4))
        return g

    def tier(seed, gseed, lift, rmul):
        rng = _np.random.default_rng(seed)
        g = heaps(gseed)
        lobes = []
        x = -0.04 * W
        while x < 1.04 * W:
            q = float(_np.interp(x, xi, g))
            r = W * rng.choice([0.011, 0.02, 0.032], p=[0.35, 0.4, 0.25]) * rmul * (0.75 + 0.9 * q)
            lobes.append((x, r, q))
            x += r * rng.uniform(0.55, 0.9)            # step < lobe width: no vertical steps between lobes

        def env(scale, dx, dy):
            top = _np.full(len(xi), _np.inf)
            for cx, r, q in lobes:
                rr = r * scale
                c = cx + dx * r
                m = _np.abs(xi - c) < rr
                yc = _np.interp(c, xi, base) - 0.4 * r + dy * r
                top[m] = _np.minimum(top[m], yc - _np.sqrt(rr * rr - (xi[m] - c) ** 2) * 0.62)
            # heaps lift the envelope as a smooth field (lifting single lobes left vertical steps at their sides)
            return _np.minimum(top - lift * thick * g ** 1.35, base - 0.004 * H)
        return env

    d = ImageDraw.Draw(img)
    lit, shd = _np.array(st["cloud_lit"], float), _np.array(st["cloud_shade"], float)
    # underside: broad hanging lobes of uneven width, depth and spacing (an even cosine read as a scalloped fringe)
    rh = _np.random.default_rng(17)
    hang = _np.zeros(len(xi))
    x_ = -0.05 * W
    while x_ < 1.05 * W:
        w_ = rh.uniform(0.05, 0.13) * W
        a_ = rh.uniform(0.3, 1.0)
        t_ = _np.clip(1 - ((xi - x_) / w_) ** 2, 0, 1)
        hang = _np.maximum(hang, a_ * t_ ** 1.5)
        x_ += w_ * rh.uniform(0.9, 1.6)
    bot = base + thick * (0.3 + 1.0 * hang)
    # back tier: paler (sky-ward) heaps behind
    back = tier(9, 21, 2.6, 1.15)
    b_sh = back(1.0, 0.0, 0.0)
    d.polygon(list(zip(xi, b_sh)) + list(zip(xi[::-1], base[::-1])), fill=tuple(int(v) for v in 0.55 * lit + 0.45 * shd))
    b_lt = back(0.82, -0.16, -0.1)
    d.polygon(list(zip(xi, b_lt)) + list(zip(xi[::-1], base[::-1])), fill=tuple(int(v) for v in 0.85 * lit + 0.15 * shd))
    # front tier
    front = tier(5, 33, 1.6, 1.0)
    t_sh = front(1.0, 0.0, 0.0)
    d.polygon(list(zip(xi, t_sh)) + list(zip(xi[::-1], bot[::-1])), fill=st["cloud_shade"])
    t_lt = front(0.82, -0.16, -0.1)
    lt_bot = _np.minimum(bot - thick * (0.3 + 0.2 * hang), base + 0.004 * H)
    d.polygon(list(zip(xi, t_lt)) + list(zip(xi[::-1], lt_bot[::-1])), fill=st["cloud_lit"])
    # one thin contour-style line along the front crowns, as the map draws cloud edges
    d.line(list(zip(xi, t_sh)), fill=st["cloud_line"], width=max(1, int(0.8 * ss)))
    return img


def cloud_belt_c2(img, sc, st, ss, terr):
    """A calm cloud belt lying on the forest zone under Kibo: lobes in three size classes, a lit crown on each lobe
    (up-left, the sun side) over a shaded body, flat underside."""
    from PIL import ImageDraw
    from scipy import ndimage as ndi
    W, H = img.size
    h = _np.nan_to_num(sc.h, nan=-1.0)
    band = terr & (h > 2500) & (h < 3000)
    rows = _np.arange(H)[:, None].repeat(W, 1)
    cnt = band.sum(0)
    yb = _np.where(cnt > 0, (rows * band).sum(0) / _np.maximum(cnt, 1), _np.nan)
    ok = ~_np.isnan(yb)
    if not ok.any():
        return img
    xs = _np.arange(W)
    yb = _np.interp(xs, xs[ok], yb[ok])
    yb = ndi.uniform_filter1d(yb, max(3, int(0.12 * W)), mode="nearest")
    thick = 0.026 * H
    rng = _np.random.default_rng(5)
    lobes = []
    x = -0.03 * W
    while x < 1.03 * W:
        r = W * rng.choice([0.012, 0.022, 0.036, 0.055], p=[0.34, 0.36, 0.22, 0.08])
        lobes.append((x, r))
        x += r * rng.uniform(0.7, 1.15)
    xi = _np.arange(0, W + 1, 2, dtype=float)

    def env(scale, dx, dy):
        top = _np.full(len(xi), _np.inf)
        for cx, r in lobes:
            rr = r * scale
            c = cx + dx * r
            m = _np.abs(xi - c) < rr
            yc = _np.interp(c, xs, yb) - 0.45 * r + dy * r
            top[m] = _np.minimum(top[m], yc - _np.sqrt(rr * rr - (xi[m] - c) ** 2) * 0.5)
        base = _np.interp(xi, xs, yb)
        return _np.minimum(top, base - 0.004 * H)

    d = ImageDraw.Draw(img)
    base = _np.interp(xi, xs, yb)
    bot = base + thick * (0.5 + 0.12 * _np.sin(xi / (0.05 * W)) + 0.22 * _np.sin(xi / (0.13 * W) + 1.0) ** 2)
    t_sh = env(1.0, 0.0, 0.0)
    d.polygon(list(zip(xi, t_sh)) + list(zip(xi[::-1], bot[::-1])), fill=st["cloud_shade"])
    t_lt = env(0.84, -0.14, -0.1)
    lt_bot = _np.minimum(bot - thick * 0.35, base + 0.002 * H)
    d.polygon(list(zip(xi, t_lt)) + list(zip(xi[::-1], lt_bot[::-1])), fill=st["cloud_lit"])
    # one thin contour-style line along the lit crowns, as the map draws cloud edges
    d.line(list(zip(xi, t_sh)), fill=st["cloud_line"], width=max(1, int(0.8 * ss)))
    return img


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    night = st is NIGHT
    img = cloud_belt(img, sc, st, ss, terr)
    d = ImageDraw.Draw(img)
    xs = list(range(0, W + 8, 4))
    top = [crest(x / W) * H for x in xs]
    u = W / 1280.0
    lines = []
    for k in range(1, 12):
        off = (k ** 1.4) * 3.6 * u
        wob = 1.0 * u * k ** 0.5
        lines.append([(x, t + off + wob * math.sin(x / (70.0 * u) + k * 2.1)) for x, t in zip(xs, top)])
    c_hi, c_lo = st["bank_hi"], st["bank_lo"]
    d.polygon([(0, H)] + list(zip(xs, top)) + [(W, H)], fill=c_hi)
    for k, ln in enumerate(lines):
        v = (k + 1) / len(lines)
        c = tuple(int(c_hi[i] + (c_lo[i] - c_hi[i]) * v ** 0.7) for i in range(3))
        d.polygon([(0, H)] + ln + [(W, H)], fill=c)
    lc = st["bank_line"]
    for ln in lines if lc is not None else []:   # lite lines (c4): bank keeps fills only
        d.line(ln, fill=lc, width=max(1, int(0.9 * ss)))
    d.line(list(zip(xs, top)), fill=st["bank_ridge"], width=max(1, int(1.3 * ss)))
    return img


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    # poster licence: heights x1.3 so Kibo stands as the hero over the plain
    sc = C.F.Scene("kilimanjaro", fov=26.0, exag=1.3, summit_x=0.56, summit_y=0.26, dmax_km=90, d0=25.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/kilimanjaro-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/kilimanjaro-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.27
        sc.cast(3840, 2400)
        C.render(sc, DAWN, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/kilimanjaro.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
