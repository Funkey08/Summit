"""Table Mountain from Bloubergstrand as colour contour-line art (across Table Bay).

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python table_mountain.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402

# city/coast pale, fynbos olive, grey-green upper slopes, pale sandstone cliffs
HYPS_DAY = [(0, (196, 190, 160)), (60, (124, 152, 92)), (250, (88, 122, 78)), (450, (106, 128, 86)),
            (650, (176, 160, 132)), (850, (200, 180, 150)), (1086, (220, 204, 180))]
HYPS_NIGHT = [(0, (40, 46, 70)), (300, (34, 48, 64)), (700, (60, 66, 100)), (1086, (96, 104, 150))]

DAY = dict(
    step=50, hyps=HYPS_DAY, sun_az=40, sun_alt=38, sub=True, occ_ratio=1.3, occ_add=400,
    shade=(62, 70, 130), light=(255, 246, 224), shade_amt=0.68, light_amt=0.3, lam_mid=0.7,
    # c4: Signal Hill / Lion's Head / the city slopes (nearer than the table) one value darker, so the pale
    # sandstone table stands out against them
    calm_near=dict(frac=0.93, h_min=60, col=(58, 88, 64), amt=0.38),
    haze=(196, 212, 232), haze_km=[10, 15, 22], haze_amt=[0.0, 0.08, 0.14, 0.2],
    line_mul=0.7, index_mul=0.58, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(70, 130, 206), (88, 146, 212), (110, 162, 218), (134, 178, 224), (160, 196, 228), (188, 212, 232),
         (212, 226, 234)], sky_bot=0.62,
    water=(64, 140, 170), water_line=(170, 220, 226), water_alpha=0.6, lake_tol=3.0, lake_slope=3.0,
    lake_max_m=20000, water_k=22.0,
    g_window=(60, 60, 70), g_shadow=(30, 40, 60, 60), g_size=16, g_trunk=(70, 52, 40),
    bank_hi=(236, 226, 198), bank_lo=(198, 182, 146), bank_line=(214, 200, 166), bank_ridge=(190, 176, 140),
    city=[(236, 232, 222), (210, 206, 200), (186, 182, 182)], ship=(50, 54, 64), ship_red=(170, 50, 44),
    kite=[(220, 60, 50), (240, 190, 40), (40, 120, 200)], foam=(250, 250, 246),
    g_wall=(246, 244, 238), g_roof_jp=[(150, 150, 156), (176, 92, 64)], g_pampas=(196, 160, 96),
    g_pampas_stem=(150, 120, 70), cloth=(240, 242, 245), cloth_shade=(150, 162, 190))

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=300, sun_alt=35,
             calm_near=dict(frac=0.93, h_min=60, col=(20, 26, 46), amt=0.4), dune_top=(30, 40, 52),
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.5, light_amt=0.3,
             haze=(52, 60, 108), haze_amt=[0.0, 0.06, 0.1, 0.14],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(10, 14, 40), (14, 20, 52), (20, 26, 64), (26, 34, 78), (36, 44, 92), (48, 56, 106), (62, 70, 118)],
             stars=520, moon=(0.86, 0.12, 13), moon_col=(252, 244, 214), moon_rings=[(34, 42, 90), (44, 52, 102)],
             water=(22, 34, 70), water_line=(80, 100, 160),
             bank_hi=(60, 62, 86), bank_lo=(24, 26, 42), bank_line=(44, 46, 68), bank_ridge=(80, 84, 112),
             city=[(255, 214, 130), (240, 190, 110), (255, 236, 180)], ship=(16, 18, 30), ship_red=(60, 30, 40),
             kite=[(90, 40, 50), (110, 96, 50), (30, 60, 100)], foam=(120, 130, 170),
             g_wall=(120, 124, 150), g_roof_jp=[(50, 52, 70), (70, 44, 50)], g_pampas=(70, 70, 90), g_pampas_stem=(50, 50, 66),
             g_window=(255, 200, 110), cloth=(150, 160, 204), cloth_shade=(96, 104, 150), night=True,
             g_protea=(110, 60, 84), g_protea_leaf=(40, 50, 58), g_protea_core=(130, 122, 140))

DUSK = dict(DAY, sun_az=300, sun_alt=8, shade=(100, 90, 160), light=(255, 196, 150), light_amt=0.45, shade_amt=0.35,
            sky=[(80, 96, 170), (118, 120, 186), (166, 140, 190), (214, 160, 180), (240, 184, 166), (250, 206, 172),
                 (252, 226, 194)], haze=(212, 186, 204), water=(110, 120, 170), water_line=(250, 210, 190),
            cloth=(255, 236, 222), cloth_shade=(220, 190, 206))

_CX = [0.0, 0.2, 0.45, 0.7, 1.0]
_CY = [0.858, 0.866, 0.872, 0.866, 0.855]


def crest(fx):
    return float(np.interp(fx, _CX, _CY)) + 0.002 * math.sin(fx * 17.0)


def shore_row(wat, x):
    rows = np.nonzero(wat[:, x])[0]
    return int(rows[0]) if len(rows) else None


def tablecloth(img, st, terr, W, H, u):
    """The south-easter's 'tablecloth': a white cloud lying on the plateau and spilling a short fringe down the front
    face, tapering at both ends (flat crisp tones, a shaded underside)."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    first = np.where(terr.any(0), terr.argmax(0), H)
    x0, x1 = int(0.375 * W), int(0.735 * W)
    xs = np.arange(x0, x1 + 1, 2)
    t = (xs - x0) / float(x1 - x0)
    taper = np.sin(np.pi * np.clip(t, 0, 1)) ** 0.6
    top_line = np.array([first[x] for x in xs], float)
    from scipy import ndimage as ndi
    top_line = ndi.uniform_filter1d(top_line, 9, mode="nearest")
    lob = np.abs(np.sin(xs / (14.0 * u))) ** 0.5
    top = top_line - (4 + 5 * lob) * u * taper
    fringe = (16 + 26 * (0.5 + 0.5 * np.sin(xs / (29.0 * u) + 0.6)) ** 2 + 8 * (0.5 + 0.5 * np.sin(xs / (11.0 * u)))) * u * taper
    bot = top_line + fringe
    d.polygon(list(zip(xs, bot - 4 * u * taper)) + list(zip(xs[::-1], bot[::-1])), fill=st["cloth_shade"])
    d.polygon(list(zip(xs, top)) + list(zip(xs[::-1], (bot - 4 * u * taper)[::-1])), fill=st["cloth"])
    # flow lines: the cloud drawn like the map, two thin lines following its pour down the face
    for k in (0.45, 0.75):
        d.line(list(zip(xs, top_line + (fringe - 4 * u * taper) * k)), fill=st["cloth_shade"], width=max(1, int(1.2 * u)))
    return img


def tablecloth_pour(img, st, terr, W, H, u):
    """Cycle 3 tablecloth: a cloud LYING on the plateau (low flat top, gentle domes) that POURS over the front edge in
    broad flat lobes with a greyer shaded underside, then a stepped translucent veil sliding further down the face
    (crisp edges, no blur). Ends taper into the plateau's shoulders."""
    from PIL import Image as _I, ImageDraw
    from scipy import ndimage as ndi
    first = np.where(terr.any(0), terr.argmax(0), H).astype(float)
    fs = ndi.uniform_filter1d(first, max(3, int(9 * u)), mode="nearest")
    top_y = fs.min()
    xm = int(np.argmin(fs))
    on = fs < top_y + 0.03 * H                        # the flat table, as one run around the highest point
    x0 = xm
    while x0 > 0 and on[x0 - 1]:
        x0 -= 1
    x1 = xm
    while x1 < W - 1 and on[x1 + 1]:
        x1 += 1
    x0, x1 = int(x0 + 0.02 * W), int(x1 - 0.01 * W)
    xs = np.arange(x0, x1 + 1, max(1, int(u)))
    t = (xs - x0) / float(x1 - x0)
    taper = np.clip(np.sin(np.pi * t) * 1.6, 0, 1) ** 0.8
    rim = fs[xs]
    # lobes: two incommensurate broad cosines, so the lobes differ in width and depth (never an even scallop)
    lob = 0.55 * (0.5 + 0.5 * np.cos(2 * np.pi * xs / (150.0 * u) + 0.7)) \
        + 0.45 * (0.5 + 0.5 * np.cos(2 * np.pi * xs / (97.0 * u) + 2.1))
    dome = 0.6 * (0.5 + 0.5 * np.cos(2 * np.pi * xs / (77.0 * u) + 1.3)) \
        + 0.4 * (0.5 + 0.5 * np.cos(2 * np.pi * xs / (46.0 * u) + 0.4))
    top = rim - (8 + 7 * dome) * u * taper
    pour = rim + (22 + 16 * lob) * u * taper           # opaque body's lower edge (broad flat lobes)
    veil1 = rim + (44 + 18 * lob) * u * taper          # first veil step
    veil2 = rim + (66 + 24 * lob) * u * taper          # second, fainter step
    over = _I.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    cl, cs = st["cloth"], st["cloth_shade"]
    vc = tuple(int(0.5 * a + 0.5 * b) for a, b in zip(cl, cs))
    P = lambda up, lo: list(zip(xs, up)) + list(zip(xs[::-1], lo[::-1]))  # noqa: E731
    d.polygon(P(pour - 2 * u * taper, veil2), fill=vc + (90,))
    d.polygon(P(pour - 2 * u * taper, veil1), fill=vc + (150,))
    d.polygon(P(top, pour), fill=cs + (255,))
    shade_top = pour - (8 + 5 * lob) * u * taper     # the underside band follows each lobe
    d.polygon(P(top, shade_top), fill=cl + (255,))
    # (c4: the two flow lines were dropped: no lines in the cloud, the grey-blue underside carries the form)
    img = img.convert("RGBA")
    img.alpha_composite(over)
    return img.convert("RGB")


def bank(img, sc, st, ss, terr, wat):
    """City ribbon on the far shore (towers at the CBD under the table), ships at anchor, kitesurfers, the beach."""
    from PIL import ImageDraw
    W, H = img.size
    u = W / 1280.0
    img = tablecloth_pour(img, st, terr, W, H, u)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(3)
    # city: a pale ribbon of low blocks along the far shore, a CBD cluster of towers left of centre
    for x in range(0, W, max(1, int(3 * u))):
        y = shore_row(wat, x)
        if y is None or y < H * 0.4:
            continue
        cbd = math.exp(-((x / W - 0.5) / 0.06) ** 2)
        if rng.random() < 0.55 + 0.4 * cbd:
            h = (rng.uniform(1.5, 4.5) + cbd * rng.uniform(4, 16)) * u
            w = rng.uniform(2, 5) * u
            c = st["city"][int(rng.integers(len(st["city"])))]
            d.rectangle([x, y - h, x + w, y], fill=c)
    # ships at anchor on the bay: dark hulls with red bottoms, a white superstructure at the stern
    for fx, fy, s in [(0.18, 0.755, 1.0), (0.31, 0.75, 0.8), (0.82, 0.76, 1.1), (0.93, 0.752, 0.7)]:
        x = fx * W
        sr = shore_row(wat, int(x))
        y = (sr if sr is not None else 0.74 * H) + (fy - 0.74) * H  # seated below the far shore in every frame
        L = 34 * s * u
        d.rectangle([x - L / 2, y - 3 * s * u, x + L / 2, y], fill=st["ship"])
        d.rectangle([x - L / 2 + 2 * u, y, x + L / 2 - 2 * u, y + 1.5 * s * u], fill=st["ship_red"])
        d.rectangle([x + L * 0.25, y - 8 * s * u, x + L * 0.42, y - 3 * s * u], fill=st["city"][0])
    # beach: a raised pale sand bank with contour lines, a foam line at the water's edge
    xs = list(range(0, W + 8, 4))
    top = [crest(x / W) * H for x in xs]
    # c4: low dunes with fynbos tops behind the beach cottages, so they stand on sand, not in the bay
    for cx, hw, hh in [(0.13, 0.15, 30), (0.9, 0.13, 30)]:
        pts = []
        for x in range(int((cx - hw) * W), int((cx + hw) * W) + 4, 4):
            t = (x / W - cx) / hw
            b = (0.5 + 0.5 * math.cos(math.pi * max(-1.0, min(1.0, t)))) ** 0.8
            pts.append((x, crest(x / W) * H - hh * u * b + 2 * u))
        d.polygon(pts + [(pts[-1][0], H), (pts[0][0], H)], fill=st.get("dune_top", (118, 140, 84)))
        d.polygon([(x, y + 5 * u) for x, y in pts] + [(pts[-1][0], H), (pts[0][0], H)], fill=st["bank_hi"])
    d.line([(x, t - 3 * u) for x, t in zip(xs, top)], fill=st["foam"], width=max(1, int(2 * u)))
    c_hi, c_lo = st["bank_hi"], st["bank_lo"]
    d.polygon([(0, H)] + list(zip(xs, top)) + [(W, H)], fill=c_hi)
    for k in range(1, 9):
        off = (k ** 1.4) * 3.2 * u
        ln = [(x, t + off + u * math.sin(x / (80.0 * u) + k)) for x, t in zip(xs, top)]
        v = k / 8
        c = tuple(int(c_hi[i] + (c_lo[i] - c_hi[i]) * v ** 0.7) for i in range(3))
        d.polygon([(0, H)] + ln + [(W, H)], fill=c)
        if st.get("bank_line") is not None:      # lite lines (c4): bank keeps fills only
            d.line(ln, fill=st["bank_line"], width=max(1, int(0.9 * ss)))
    # kitesurfers on the bay: an arc kite on lines over a small rider
    for i, (fx, fy, s) in enumerate([] if st.get("night") else [(0.62, 0.83, 1.0), (0.71, 0.815, 0.8), (0.38, 0.84, 1.15)]):
        x = fx * W
        sr_ = shore_row(wat, int(x))
        y = (sr_ if sr_ is not None else 0.755 * H) + (fy - 0.755) * H   # below the far shore in every frame
        kx, ky = x + 18 * s * u, y - 46 * s * u
        col = st["kite"][i % 3]
        d.arc([kx - 16 * s * u, ky - 8 * s * u, kx + 16 * s * u, ky + 14 * s * u], 200, 340, fill=col,
              width=max(2, int(4 * s * u)))
        d.line([(x, y - 9 * s * u), (kx - 13 * s * u, ky + 2 * s * u)], fill=st["ship"], width=max(1, int(0.6 * u)))
        d.line([(x, y - 9 * s * u), (kx + 13 * s * u, ky + 2 * s * u)], fill=st["ship"], width=max(1, int(0.6 * u)))
        d.rectangle([x - 1.5 * s * u, y - 10 * s * u, x + 1.5 * s * u, y - 2 * s * u], fill=st["ship"])
        d.rectangle([x - 6 * s * u, y - 2 * s * u, x + 6 * s * u, y], fill=st["foam"])
    return img


def glyphs():
    g = []
    # c4: houses and proteas stand on the beach crest (bases above the calm bottom 90 px)
    for i, (k, fx, dy, s) in enumerate([("house_jp", 0.075, -0.024, 1.8), ("house_jp", 0.135, -0.033, 2.0),
                                         ("pampas", 0.2, 0.01, 1.6), ("pampas", 0.865, 0.01, 1.5),
                                         ("house_jp", 0.92, -0.033, 1.9), ("house_jp", 0.965, -0.018, 1.5),
                                         ("protea", 0.245, 0.012, 2.2), ("protea", 0.275, 0.006, 1.6),
                                         ("protea", 0.81, 0.012, 2.1), ("protea", 0.835, 0.005, 1.5)]):
        g.append(dict(kind=k, fx=fx, fy=crest(fx) + dy, size=s, check=False, seed=i + 1))
    return g


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    C.F.PEAKS["table-mountain"]["water"] = dict(probe=(-33.86, 18.45))
    sc = C.F.Scene("table-mountain", fov=19.0, exag=1.35, summit_x=0.42, summit_y=0.38, dmax_km=40, d0=25.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/table-mountain-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/table-mountain-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.39
        sc.cast(3840, 2400)
        C.render(sc, DUSK, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/table-mountain.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
