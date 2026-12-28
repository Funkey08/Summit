"""Mt. Fuji from Lake Kawaguchi (north shore) as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402
from glyphs import cluster  # noqa: E402

# Imhof-like hypsometric ramp: rich greens low, ochre and rust mid, violet-grey rock, white snow cap
HYPS_DAY = [(700, (78, 134, 92)), (1000, (104, 156, 96)), (1300, (142, 176, 102)), (1700, (186, 186, 110)),
            (2100, (214, 176, 104)), (2500, (204, 136, 88)), (2850, (170, 112, 104)), (3150, (150, 128, 156)),
            (3300, (214, 214, 230)), (3500, (240, 242, 248)), (3800, (252, 252, 250))]
HYPS_NIGHT = [(700, (30, 58, 74)), (1300, (40, 74, 86)), (1900, (62, 76, 96)), (2500, (84, 74, 108)),
              (3000, (98, 86, 130)), (3300, (150, 160, 204)), (3800, (206, 214, 240))]

GLY_COMMON = dict(g_trunk=(84, 60, 48), g_pampas_stem=(170, 150, 110), g_boat=(150, 60, 44),
                  g_pagoda_roof=(64, 48, 48))

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=120, sun_alt=40,
    shade=(96, 96, 150), light=(255, 244, 214), shade_amt=0.4, light_amt=0.25,
    water=(92, 150, 182), water_line=(196, 226, 236), water_k=9.0, water_alpha=0.7,
    haze=(196, 214, 226), haze_km=[3, 9, 16], haze_amt=[0.0, 0.08, 0.16, 0.26],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(112, 166, 218), (126, 176, 222), (142, 186, 226), (160, 198, 230), (180, 210, 232), (200, 220, 232),
         (220, 228, 228), (238, 234, 220)], sky_bot=0.5,
    g_wall=(240, 232, 216), g_roof_jp=[(186, 56, 44), (156, 52, 48), (70, 96, 120)], g_window=(70, 72, 90),
    g_torii=(210, 58, 40), g_tree=[(64, 120, 70), (90, 140, 74)], g_maple=[(214, 72, 40), (232, 120, 40), (190, 50, 44)],
    g_pampas=(236, 218, 170), g_pine=(50, 100, 70), g_shadow=(30, 40, 60, 70), g_size=18, **GLY_COMMON)

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=230, sun_alt=30,
             shade=(20, 22, 54), light=(170, 190, 230), shade_amt=0.45, light_amt=0.3,
             water=(28, 44, 82), water_line=(120, 140, 200), water_alpha=0.55,
             haze=(52, 60, 108), haze_amt=[0.0, 0.08, 0.16, 0.24],
             # contours glow faintly (lighter than their band)
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(14, 18, 46), (18, 24, 58), (24, 30, 70), (30, 38, 84), (40, 48, 98), (52, 60, 112), (66, 74, 124)],
             stars=420, moon=(0.86, 0.12, 15), moon_col=(252, 244, 214), moon_rings=[(40, 48, 96), (50, 58, 108)],
             g_wall=(70, 70, 100), g_roof_jp=[(110, 44, 50), (90, 46, 60), (44, 58, 88)], g_window=(255, 206, 120),
             g_torii=(108, 42, 54), g_tree=[(22, 44, 56), (30, 54, 60)], g_maple=[(84, 34, 52), (98, 46, 54)],
             g_pampas=(170, 170, 190), g_pine=(20, 40, 52), g_shadow=(0, 0, 20, 70), g_trunk=(30, 26, 40),
             g_boat=(80, 40, 50))

DAWN = dict(DAY, sun_az=80, sun_alt=10, shade=(110, 90, 150), light=(255, 214, 190), light_amt=0.35,
            sky=[(118, 142, 196), (150, 158, 200), (190, 172, 198), (226, 186, 190), (246, 204, 180), (252, 222, 186),
                 (252, 236, 206)], water=(110, 130, 180), water_line=(250, 214, 200), haze=(214, 196, 210))

# cycle 4: a clear white snow cap that reads at thumbnail size. The cap line sits near 3000 m and dips in broad,
# uneven cosine tongues down the gullies (no spikes); the soft second step keeps the edge from reading as a cut-out.
_CAP = dict(h=3060, edge=60, dmin=0.5, amt=0.93, mode="sines",
            waves=[(0.137, 0.10, 170), (0.083, 0.31, 110), (0.051, 0.57, 60)])
DAY["snowcap"] = dict(_CAP, col=(248, 249, 252))
DAY["mirror_k"] = NIGHT["mirror_k"] = DAWN["mirror_k"] = "fit"     # c5: the cone's own mirror, not a squeezed band
DAY["mirror_amt"] = DAWN["mirror_amt"] = 0.8
NIGHT["mirror_amt"] = 0.65
DAY["g_roof_jp"] = [(186, 56, 44), (156, 52, 48), (70, 96, 120), (88, 92, 104), (120, 70, 56), (60, 76, 100)]
NIGHT["g_roof_jp"] = [(110, 44, 50), (90, 46, 60), (44, 58, 88), (52, 54, 72), (70, 48, 56)]
DAY["ridge_hmin"] = NIGHT["ridge_hmin"] = DAWN["ridge_hmin"] = 1000.0
NIGHT["snowcap"] = dict(_CAP, col=(190, 200, 236), amt=0.85)
DAWN["snowcap"] = dict(_CAP, col=(255, 238, 236))


def glyphs():
    import numpy as np
    g = []
    # the south-shore town (Kodachi / Funatsu) as clusters in depth on the shore flat: lanes of red and blue roofs
    # among maples and garden trees, back houses smaller and higher (no evergreens round the lake)
    rng = np.random.default_rng(21)
    for cx, cy, n in [(0.10, 0.85, 7), (0.40, 0.84, 8), (0.705, 0.853, 7), (0.56, 0.805, 5), (0.25, 0.80, 4)]:
        items = []
        # c5: houses strung along one or two lanes per cluster (a lane rises gently away from the shore), uneven gaps
        lean = rng.uniform(-0.12, 0.12)
        xk = cx - 0.06
        for k in range(n):
            xk += rng.uniform(0.011, 0.024)
            lane2 = (k % 3 == 2)
            fy = cy + lean * (xk - cx) + (-0.013 if lane2 else 0.004) + rng.uniform(-0.004, 0.004)
            items.append(("house_jp", xk, fy))
        for k in range(n // 2 + 1):
            items.append((["tree", "maple", "tree"][k % 3], cx + rng.uniform(-0.07, 0.07), cy + rng.uniform(-0.014, 0.016)))
        items.sort(key=lambda t: t[2])
        for j, (kind, fx, fy) in enumerate(items):
            s = 0.5 + (fy - 0.78) * 8.5
            g.append(dict(kind=kind, fx=fx, fy=fy, size=s * (1.0 if kind == "house_jp" else 1.15), seed=300 + j + int(cx * 100)))
    g += [dict(kind="pagoda", fx=0.915, fy=0.80, size=2.0, seed=2)]   # Chureito pagoda on the hill (poster licence)
    # lake shore: a red torii at the water's edge with pampas, rowing boats on the lake
    g += [dict(kind="torii", fx=0.305, fy=0.885, size=1.5, check=False),
          dict(kind="pampas", fx=0.27, fy=0.886, size=0.9, check=False, seed=4),
          dict(kind="pampas", fx=0.345, fy=0.887, size=0.8, check=False, seed=5),
          dict(kind="maple", fx=0.965, fy=0.875, size=2.6, check=False, seed=3),
          dict(kind="maple", fx=0.86, fy=0.88, size=1.6, check=False, seed=6)]
    g += [dict(kind="boat", fx=0.47, fy=0.935, size=1.0), dict(kind="boat", fx=0.62, fy=0.92, size=0.8)]
    return g


def bank(img, sc, st, ss, terr, wat):
    """Near-shore bank: one flat strip at the foot (calm for the plan line); at night a moon path."""
    from PIL import Image, ImageDraw
    import math
    import numpy as np
    W, H = img.size
    if wat.any() and st.get("mirror_amt", 0.32):
        # c4: a soft, squeezed partial reflection of the slopes (one mirror axis at the median shore row; glyphs are
        # drawn later, so houses never reflect as boxes)
        a = np.asarray(img).astype(np.float32)
        first = np.where(wat.any(0), wat.argmax(0), H)
        shore = int(np.median(first[first < H]))
        ys = np.arange(H)
        k = st.get("mirror_k", 0.1)
        if k == "fit":                                # c5: fit the whole cone's mirror into the visible water
            k = max(0.12, (H * 0.95 - shore) / max(1.0, shore - sc.summit_y * H))
        src = np.clip(shore - (ys - shore) / k, 0, H - 1).astype(int)
        m = a[src]                                    # row-wise mirror, same columns
        # c5: only the land mirrors (the sky's mirror stays plain water), so the cone reads as an upside-down shape
        land = terr[src]
        m = np.where(land[..., None], m, a)
        # broken by a few calm wind lanes (rows where the mirror fades to plain water), so it reads as water
        lane = 0.5 + 0.5 * np.cos(2 * np.pi * np.sqrt(np.maximum(ys - shore, 0) / (0.012 * H)))
        t = st.get("mirror_amt", 0.4) * np.clip(1.0 - (ys - shore) / (0.2 * H), 0.5, 1.0) * (0.55 + 0.45 * lane)
        out = a.copy()
        w3 = wat & (ys[:, None] >= shore)
        tt = np.broadcast_to(t[:, None], wat.shape)[w3][:, None]
        out[w3] = a[w3] * (1 - tt) + m[w3] * tt
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    if st is NIGHT and wat.any():
        # c5: the lakeside town's lights fall on the water as a few short, tapering warm streaks (one per lit house
        # near the shore), so the night lake is not a plain band
        first = np.where(wat.any(0), wat.argmax(0), H)
        rl = np.random.default_rng(5)
        for gl in glyphs():
            if gl["kind"] != "house_jp" or gl["fy"] < 0.835:
                continue
            x = gl["fx"] * W
            ix = int(min(W - 1, max(0, x)))
            y = first[ix] + 3 * ss
            if y >= H:
                continue
            # one thin, tapering vertical streak per light (reflections stretch down, not across)
            L = rl.uniform(7, 13) * ss
            w = rl.uniform(1.6, 2.4) * ss
            d.polygon([(x - w / 2, y), (x + w / 2, y), (x + w * 0.15, y + L), (x - w * 0.15, y + L)],
                      fill=(196, 156, 92))
    if st.get("moon") and wat.any():
        rng = np.random.default_rng(11)
        mx = st["moon"][0] * W
        rows = np.nonzero(wat[:, int(mx)])[0]
        for y in rows[::max(1, int(3 * ss))]:
            if rng.random() < 0.22:
                w = rng.uniform(2, 7) * ss * (0.5 + (y - rows[0]) / max(1, rows[-1] - rows[0]))
                x0 = mx + rng.normal(0, 16 * ss)
                d.rectangle([x0 - w / 2, y, x0 + w / 2, y + ss * 0.5], fill=st.get("moon_path", (200, 196, 180)))
    y0 = int(H * 0.975)
    c = (58, 96, 74) if st is not NIGHT else (16, 26, 40)
    pts = [(0, H)] + [(x, y0 + 4 * ss * math.sin(x / (90.0 * ss))) for x in range(0, W + 8, 8)] + [(W, H)]
    d.polygon(pts, fill=c)
    return img


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    sc = C.F.Scene("fuji", fov=28.0, exag=1.3, summit_x=0.62, summit_y=0.20)
    # (an eye lift was tried: the near shore then hides the lake; keep the real eye)
    C.lift_eye(sc, float(os.environ.get("EYE", "0")))
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/fuji-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/fuji-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        C.render(sc, DAWN, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/fuji.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
