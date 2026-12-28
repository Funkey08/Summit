"""Mount Kinabalu from Kundasang (Sabah) as a terrain poster.

references/kinabalu/notes.md: the grey granite crown of jagged spires (Low's Peak, South Peak, the Donkey's Ears)
above dark rainforest ridges; in front Kundasang's farm hills: small contour beds of bright green vegetables and
brown soil, white rain shelters, clusters of houses with red, green and blue tin roofs; Caribbean pines and
Araucaria on the near hill.

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python kinabalu.py [app] [wall]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    # montane rainforest up to ~3,300 m, then the bare granite crown; farm hills (grass) near Kundasang
    treeline=3300, forest_slope=80, grass_slope=30, grass_below=1900,
    snow=dict(line=6000, amp=60, wavelength_m=600, slope_lo=46, slope_max=58, slope_m_per_deg=20,
              sun_az=180, aspect_m=120, seed=3),
    haze_km=[3.0, 8.0, 14.0], mode=9, min_area=3000,
    # c22: no flat_tone: the repaint votes forest/farm light and shade from the DEM tone itself
    # (forest_smooth k 0.05 was tried: dropped stands turned to grey rock blotches on the farm hills; not kept)
    shade_clean=dict(area=0.01, elong=3.0, mats=[1]),
)

DAY = dict(
    # clear tropical morning (the crown is clear before the late-morning cloud)
    sun_az=110, sun_alt=50, tone_edges=[0.5, 0.82],
    sky_grad=[(236, 238, 226), (186, 214, 232), (108, 164, 218), (46, 104, 192)], sky_stops=[0, 0.1, 0.45, 1],
    sky=[(236, 238, 226), (210, 226, 230), (176, 206, 228), (146, 186, 224), (118, 164, 216),
         (96, 144, 206), (76, 126, 196), (60, 110, 188)],
    haze=(176, 200, 214), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.1,
    pal=dict(snow=[(196, 196, 206), (236, 236, 240), (252, 250, 244)],
             rock=[(96, 100, 110), (140, 144, 150), (190, 192, 192)],      # grey granite
             forest=[(24, 70, 48), (36, 92, 56), (58, 118, 64)],          # deep rainforest green
             grass=[(96, 150, 64), (128, 176, 76), (166, 198, 98)]),      # farm hills
    bank=(30, 66, 40), tuft=(92, 150, 70),
    cult=dict(beds=[(84, 150, 60), (120, 180, 70), (150, 110, 74), (100, 164, 80)], shelter=(236, 238, 236),
              wall=(240, 234, 222), roofs=[(196, 58, 48), (52, 130, 84), (58, 104, 172), (210, 120, 52)],
              window=None, pine=(30, 58, 40), pine_lit=(52, 86, 52)),
)

NIGHT = dict(
    sun_az=110, sun_alt=45, tone_edges=[0.5, 0.82], moon_light=False,
    stars=True, star=(250, 246, 226), n_stars=150,
    sky=DAY["sky"], haze=(56, 64, 110), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.2,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(110.0, 40.0, 10.0), moon_xy=(0.84, 0.13),
    bank=(12, 16, 30), tuft=(24, 34, 52),
)
NIGHT = T.moonlit(NIGHT, tone_edges=[0.45, 0.78], moon_light=False, sun_az=110, sun_alt=45)
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], rock=[(54, 56, 100), (96, 100, 152), (150, 154, 204)]),
             cult=dict(beds=[(30, 44, 64), (36, 52, 72), (40, 38, 62), (34, 48, 68)], shelter=(92, 96, 136),
                       wall=(56, 58, 88), roofs=[(60, 36, 60), (28, 50, 60), (34, 44, 84), (64, 46, 60)],
                       window=(255, 206, 132), pine=(10, 16, 30), pine_lit=(20, 28, 44)))

DUSK = dict(
    sun_az=260, sun_alt=6, tone_edges=[0.3, 0.6],
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.25,
    pal=dict(snow=[(150, 132, 180), (244, 196, 184), (255, 230, 206)],
             rock=[(84, 70, 100), (160, 120, 130), (230, 170, 140)],
             forest=[(36, 44, 60), (46, 56, 66), (60, 68, 72)],
             grass=[(70, 84, 70), (100, 108, 80), (136, 130, 92)]),
    bank=(30, 32, 46), tuft=(70, 80, 70),
    cult=dict(beds=[(56, 70, 60), (72, 84, 64), (96, 72, 70), (64, 78, 62)], shelter=(200, 180, 184),
              wall=(226, 200, 192), roofs=[(176, 70, 66), (60, 110, 86), (70, 96, 150), (200, 120, 70)],
              window=None, pine=(30, 32, 46), pine_lit=(50, 48, 60)),
)


def araucaria(dr, x, yb, h, c):
    """Norfolk/Cook pine: a tall narrow trunk with short level tiers (the near-hill landmark trees)."""
    tw = max(1.0, h * 0.03)
    dr.rectangle([x - tw, yb - h, x + tw, yb], fill=c["pine"])
    for i in range(7):
        f = 0.25 + 0.75 * i / 6
        y = yb - h * f
        hw = h * 0.16 * (1 - 0.8 * (f - 0.25) / 0.75)
        dr.polygon([(x - hw, y + h * 0.03), (x + hw, y + h * 0.03), (x, y - h * 0.035)],
                   fill=c["pine_lit"] if i % 2 else c["pine"])


def _mix(a, b, t):
    return tuple(float(a[i]) * (1 - t) + float(b[i]) * t for i in range(3))


def _vnoise1(n, period, seed):
    """Smooth 1-D value noise in [0, 1] over n samples."""
    r = np.random.default_rng(seed).random(int(n / period) + 3)
    x = np.arange(n) / period
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return r[i] * (1 - f) + r[i + 1] * f


def repaint(img, sc, lab, ss, style):
    """c22 (lead look c21): Kundasang's farm belt as contour market-garden terraces with forest in gullies and on
    ridge tops, the montane forest in calm value steps, the granite crown in 3 grey tones with dark streaks and a
    taller, jagged crest (Low's Peak, South Peak, Donkey's Ears) -- no white snow-like blotches."""
    from scipy import ndimage as ndi
    W, H = img.size
    arr = np.asarray(img).astype(np.float32)
    L = lab.astype(np.int32)
    terr = (L >= 1) & (L < T.WATER_L)
    li = L - 1
    mat = np.where(terr, li // (3 * T.NH), -1)
    tone = np.where(terr, (li // T.NH) % 3, 0)
    d = np.nan_to_num(sc.dist, nan=1e9)
    h = np.nan_to_num(sc.h, nan=0.0)
    pal, hz = style["pal"], style["haze"]
    c = style["cult"]
    rows = np.arange(H)[:, None]
    # ---- zones
    crown = terr & (mat == T.ROCK)
    crown = ndi.binary_opening(crown, iterations=2) | (crown & (h > 3600))
    near = terr & (d < 6000) & ~crown
    slope_f = terr & ~crown & ~near
    # ---- montane forest slope: tone voted over ~1.2% W into 3 inks, hazier with distance (value steps)
    kk = max(3, int(0.05 * W))
    votes = np.stack([ndi.uniform_filter(((tone == v) & slope_f).astype(np.float32), kk, mode="nearest")
                      for v in range(3)])
    ft = np.argmax(votes, axis=0)
    fz = np.clip(np.digitize(d, [9000.0, 13000.0]), 0, 2)
    f_inks = pal["forest"]
    for z, hzz in enumerate((0.10, 0.22, 0.34)):
        for v in range(3):
            sel = slope_f & (fz == z) & (np.minimum(ft, 1) == min(v, 1))
            arr[sel] = _mix(f_inks[max(v, 1) if v else 0], hz, hzz)
    # forested spurs: lit crests one step lighter where the DEM tone is lit and the ground is a local high
    rel_f = h - ndi.gaussian_filter(h, 0.01 * W)
    spur = slope_f & (rel_f > 25) & (ft >= 1)
    spur = ndi.uniform_filter(spur.astype(np.float32), max(3, int(0.006 * W))) > 0.5
    for z, hzz in enumerate((0.10, 0.22, 0.34)):
        sel = spur & slope_f & (fz == z)
        arr[sel] = _mix(_mix(f_inks[2], f_inks[1], 0.3), hz, hzz + 0.05)
    # ---- granite crown: 3 tones voted (no small patches), lit tone held below white
    rk = pal["rock"]
    g_inks = [_mix(rk[0], hz, 0.12), _mix(rk[1], hz, 0.12), _mix(_mix(rk[1], rk[2], 0.5), hz, 0.12)]
    kc = max(3, int(0.008 * W))
    cv = np.stack([ndi.uniform_filter(((tone == v) & crown).astype(np.float32),
                                      (int(0.035 * W), max(3, int(0.005 * W))), mode="nearest")
                   for v in range(3)])
    ct = np.argmax(cv, axis=0)
    for v in range(3):
        arr[crown & (ct == v)] = g_inks[v]
    # dark vertical streaks/gullies from the crest down a varying length
    anyc = crown.any(axis=0)
    ctop = np.where(anyc, np.argmax(crown, axis=0), H)
    cbot = np.where(anyc, H - 1 - np.argmax(crown[::-1], axis=0), 0)
    q = max(2, int(5 * ss))
    xq = (np.arange(W) // q)
    rng = np.random.default_rng(29)
    nq = int(xq.max()) + 1
    streak_on = rng.random(nq) < 0.0
    streak_len = rng.uniform(0.35, 0.95, nq)
    streak_off = rng.uniform(0.02, 0.25, nq)
    dark = _mix(g_inks[0], g_inks[1], 0.25)
    for x in range(W):
        k = xq[x]
        if not anyc[x] or not streak_on[k]:
            continue
        hgt = cbot[x] - ctop[x]
        y0 = int(ctop[x] + hgt * streak_off[k])
        y1 = int(ctop[x] + hgt * streak_len[k])
        col = crown[y0:y1, x]
        arr[y0:y1, x][col] = dark if ct[min(H - 1, y0), x] < 2 else g_inks[0]
    # ---- the crown taller: stretch each column's crown upward about its foot (taper at the ends), then a
    # jagged crest of spires (teeth of varied width/height), coloured from the crest pixel
    xs_c = np.nonzero(anyc & (cbot - ctop > 2))[0]
    if len(xs_c):
        xa, xb = xs_c.min(), xs_c.max()
        u = np.clip((np.arange(W) - xa) / max(1, xb - xa), 0, 1)
        S = style.get("crown_stretch", 1.6)
        s = 1 + (S - 1) * np.clip(np.sin(np.pi * u), 0, 1) ** 0.6
        teeth = np.zeros(W)
        x = xa
        while x < xb:
            w = int(rng.uniform(0.008, 0.022) * W)
            ht = rng.uniform(0.004, 0.016) * H * np.sin(np.pi * (x - xa) / max(1, xb - xa)) ** 0.5
            for i in range(w):
                tri = 1 - abs(2 * i / max(1, w - 1) - 1)
                if x + i < W:
                    teeth[x + i] = max(teeth[x + i], ht * tri ** 0.8)
            x += int(w * rng.uniform(0.55, 1.0))
        # spires named in the refs: Low's Peak at the summit column, South Peak and the Donkey's Ears beside it
        sx = int(sc.summit_x * W)
        for off, hh, ww in ((0, 0.03, 0.018), (0.07, 0.024, 0.014), (-0.12, 0.022, 0.012), (-0.105, 0.02, 0.01)):
            cx, hw = sx + int(off * W), int(ww * W)
            for i in range(-hw, hw + 1):
                if 0 <= cx + i < W and anyc[cx + i]:
                    teeth[cx + i] = max(teeth[cx + i], hh * H * (1 - abs(i) / hw) ** 0.7)
        src = arr.copy()
        crown_before = crown.copy()
        crown2 = crown.copy()
        warp_top = np.full(W, -1, np.int64)
        for x in xs_c:
            top, bot = ctop[x], cbot[x]
            # find the crown foot: the forest below; stretch rows [top, bot] to [top', bot]
            span = bot - top
            new_top = int(round(bot - span * s[x] - teeth[x]))
            warp_top[x] = new_top
            ys = np.arange(new_top, bot + 1)
            sy = bot - (bot - ys) / max(1e-6, (bot - new_top) / max(1, span))
            sy = np.clip(np.round(sy).astype(int), top, bot)
            okc = crown[sy, x]
            arr[ys[okc], x] = src[sy[okc], x]
            crown2[ys[okc], x] = True
        crown = crown2
        # the trail exporter maps route points and its mask through the same row warp (c22)
        sc.crown_warp = (crown_before, ctop.copy(), cbot.copy(), warp_top)
    # ---- near farm belt: contour market-garden terraces, forest in gullies / on ridge tops
    rel = h - ndi.gaussian_filter(h, 0.035 * W)
    grad_y = np.abs(np.gradient(h, axis=0))
    gully = near & (rel < -22)
    ridge = near & (rel > 30) & (mat == T.FOREST)
    fst = ndi.uniform_filter((gully | ridge).astype(np.float32), max(3, int(0.01 * W))) > 0.5
    fst = ndi.binary_opening(fst, iterations=int(3 * ss)) & near
    lab_f, n = ndi.label(fst)
    if n:
        sizes = ndi.sum(fst, lab_f, range(1, n + 1))
        fst = np.isin(lab_f, 1 + np.nonzero(sizes > 0.0006 * W * H)[0])
    beds = near & ~fst
    lb, nb = ndi.label(beds)
    if nb:
        sz = ndi.sum(beds, lb, range(1, nb + 1))
        small = np.isin(lb, 1 + np.nonzero(sz < 0.002 * W * H)[0])
        fst = fst | small
        beds = beds & ~small
    step = style.get("bed_step", 16.0)
    row = np.floor(h / step).astype(np.int64)
    segw = 0.07 * W
    ofs = ((row * 2654435761) % 1000) / 1000.0
    seg = np.floor((np.arange(W)[None, :] / segw) * (0.8 + 0.4 * ofs) + ofs * 7).astype(np.int64)
    hsh = ((row * 73856093) ^ (seg * 19349663)) % 997
    binks = c["beds"]
    soil = c.get("soil", binks[2])
    greens = [binks[0], binks[1], binks[3]]
    bcol = np.zeros((H, W, 3), np.float32)
    pick = hsh % 10
    for i in range(10):
        colr = soil if i < 2 else greens[i % 3]
        bcol[pick == i] = colr
    # lit/shade by the DEM tone (voted) so slopes facing the sun read lighter
    nv = np.stack([ndi.uniform_filter(((tone == v) & near).astype(np.float32), kk, mode="nearest")
                   for v in range(3)])
    nt = np.argmax(nv, axis=0)
    shade_k = np.where(nt == 0, 0.9, np.where(nt == 1, 0.95, 1.0))[..., None]
    # furrow line at each row boundary (contour lanes)
    edge = np.zeros((H, W), bool)
    edge[1:] = row[1:] != row[:-1]
    edge = ndi.binary_dilation(edge, structure=np.ones((int(ss), 1), bool)) if ss >= 2 else edge
    bc = bcol * shade_k
    bc[edge] = bc[edge] * 0.84
    arr[beds] = bc[beds]
    # calm continuous forest stands in the gullies / on ridge tops (2 inks by tone)
    fi = pal["forest"]
    arr[fst & (nt < 2)] = _mix(fi[0], hz, 0.04)
    arr[fst & (nt == 2)] = _mix(fi[1], hz, 0.04)
    out = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
    # c22: the stands' upper edge as a row of rounded tree crowns (seeded), so they read as forest, not cut-outs
    top_edge = fst & ~np.roll(fst, 2, axis=0)
    ys_e, xs_e = np.nonzero(top_edge)
    if len(ys_e):
        dr_ = ImageDraw.Draw(out)
        rng_t = np.random.default_rng(57)
        step_x = max(3, int(0.006 * W))
        sel = (xs_e % step_x) == 0
        for yv, xv in zip(ys_e[sel], xs_e[sel]):
            if rng_t.random() < 0.7:
                r_ = (0.003 + 0.004 * (yv / H)) * H * rng_t.uniform(0.7, 1.2)
                colr = _mix(fi[1], hz, 0.04) if nt[yv, xv] == 2 else _mix(fi[0], hz, 0.04)
                dr_.ellipse([xv - r_, yv - r_ * 1.1, xv + r_, yv + r_ * 0.6], fill=tuple(int(v) for v in colr))
    sc.paint_base = np.asarray(out).copy()       # trail exporter: the repaint is land, not a motif
    return out, beds, row


def extras(style):
    c = style["cult"]

    def f(img, sc, lab, ss):
        img, beds, row = repaint(img, sc, lab, ss, style)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(13)
        farm = beds
        # white rain shelters: a few long low sheds along the bed rows
        yy, xx = np.nonzero(beds & (np.arange(H)[:, None] > 0.66 * H))
        if len(yy):
            for ci in rng.choice(len(yy), size=min(len(yy), 7), replace=False):
                y0, x0 = int(yy[ci]), int(xx[ci])
                w = W * rng.uniform(0.012, 0.03) * (0.5 + y0 / H)
                hh = max(2.0, 0.004 * H * (0.5 + y0 / H))
                if x0 + w < 0.97 * W and x0 > 0.03 * W and beds[y0, int(x0 + w)]:
                    # rain shelter: a pale arched plastic roof over its own dark shade strip (not a floating bar)
                    sh_c = tuple(int(v * 0.55) for v in c["beds"][0])
                    dr.rectangle([x0, y0, x0 + w, y0 + hh * 0.7], fill=sh_c)
                    dr.rounded_rectangle([x0, y0 - hh, x0 + w, y0 + hh * 0.15], radius=hh * 0.5, fill=c["shelter"])
                    continue
                    dr.rectangle([x0, y0 - hh, x0 + w, y0], fill=c["shelter"])
        ys = []
        if False:
            y = ys.min() + 0.01 * H
            while y < min(ys.max(), 0.93 * H) - fh:
                x = rng.uniform(0, 0.03) * W
                hrow = fh * (0.8 + 1.4 * (y - ys.min()) / max(1, ys.max() - ys.min()))
                while x < W:
                    w = W * rng.uniform(0.02, 0.05)
                    xa, xb, ya, yb_ = int(x), int(min(W - 1, x + w)), int(y), int(min(H - 1, y + hrow))
                    if rng.random() < 0.32 and xb > xa and farm[ya:yb_ + 1, xa:xb + 1].all():
                        col = c["shelter"] if rng.random() < 0.05 else c["beds"][int(rng.integers(len(c["beds"])))]
                        dr.rectangle([x, y, x + w - max(1, W * 0.0015), y + hrow - max(1, H * 0.001)], fill=col)
                    x += w
                y += hrow
        # Kundasang's houses: clusters of coloured tin roofs on the farm hills (nearest drawn last)
        yy, xx = np.nonzero(farm & (np.arange(H)[:, None] < 0.9 * H))
        houses = []
        if len(yy):
            for ci in rng.choice(len(yy), size=min(len(yy), 9), replace=False):
                cy, cx = yy[ci], xx[ci]
                s = 0.007 + 0.014 * (cy / H - 0.5)              # nearer (lower) clusters are bigger
                for _ in range(int(rng.integers(4, 10))):
                    houses.append((cy + rng.normal(0, 0.006 * H), cx + rng.normal(0, 0.018 * W), max(0.006, s) * W))
        for hy, hx, hw in sorted(houses):
            hx, hy = float(hx), float(hy)
            if not (0 <= int(hy) < H and 0 <= int(hx) < W and farm[int(hy), int(hx)]):
                continue
            wh, rh = hw * 0.55, hw * 0.35
            dr.rectangle([hx - hw / 2, hy - wh, hx + hw / 2, hy], fill=c["wall"])
            dr.polygon([(hx - hw * 0.6, hy - wh), (hx + hw * 0.6, hy - wh), (hx + hw * 0.35, hy - wh - rh),
                        (hx - hw * 0.35, hy - wh - rh)], fill=c["roofs"][int(rng.integers(len(c["roofs"])))])
            if c["window"] and rng.random() < 0.8:
                s_ = max(1.0, hw * 0.12)
                dr.rectangle([hx - s_, hy - wh * 0.7, hx + s_, hy - wh * 0.7 + s_ * 1.4], fill=c["window"])
        # Araucaria and pines framing the near hill at the left edge
        for x, h in [(0.04, 0.34), (0.1, 0.26), (0.92, 0.22)]:
            araucaria(dr, x * W, 0.985 * H, h * H, c)
        img = T.shore_bank(img, style["bank"], 0.975, seed=11, tufts=False)
        return T.clumped_tufts(img, style["tuft"], 0.975, seed=11)
    return f


FRAME = dict(fov=46.0, exag=1.2, summit_x=0.40, summit_y=0.32)


def main():
    t0 = time.time()
    sc = T.Scene("kinabalu", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                 summit_y=FRAME["summit_y"], dmax_km=40, d0=0.3)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/kinabalu-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/kinabalu-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/kinabalu.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
