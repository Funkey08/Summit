"""Pico del Teide from El Portillo (north-east gate of Las Canadas) as a terrain poster.

references/teide/notes.md: the great cone with smooth straight flanks, dark radial lava flows (Lavas Negras) on its
north-east face, the La Rambleta shoulder and the small pale El Piton on top; the buff dome of Montana Blanca in
front at left; a dark lumpy band of lava flows across the middle; near, the ochre-rust lapilli floor with jagged
lava blocks, grey-green domes of retama del Teide and the red spires of tajinaste rojo (late spring).

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python teide.py [app] [wall]
"""
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    # a dry volcanic park: no forest above the pine belt; sparse retama scrub (grass) on the caldera floor and lower
    # slopes, bare lava/pumice (rock) on the cone
    treeline=2000, forest_slope=8, grass_slope=22, grass_below=2400,
    snow=dict(line=5000, amp=60, wavelength_m=600, slope_lo=46, slope_max=58, slope_m_per_deg=20,
              sun_az=180, aspect_m=120, seed=3),
    haze_km=[2.0, 6.0, 20.0], mode=9, min_area=3000,
    flat_tone={2: 1, 3: 1},
    shade_clean=dict(area=0.01, elong=3.0, mats=[1]),
)

DAY = dict(
    sun_az=150, sun_alt=55, tone_edges=[0.5, 0.82],
    sky_grad=[(240, 232, 212), (190, 214, 232), (112, 164, 218), (50, 104, 190)], sky_stops=[0, 0.1, 0.45, 1],
    sky=[(240, 232, 212), (214, 224, 228), (180, 206, 228), (148, 186, 224), (118, 164, 216),
         (96, 144, 206), (76, 126, 196), (60, 110, 188)],
    haze=(196, 200, 214), haze_amt=[0.0, 0.08, 0.18, 0.28], snow_haze=0.1,
    pal=dict(snow=[(196, 196, 206), (236, 236, 240), (252, 250, 244)],
             rock=[(84, 60, 56), (138, 96, 74), (190, 146, 104)],          # rust-brown lava, ochre pumice
             forest=[(54, 80, 56), (70, 98, 62), (92, 116, 70)],
             grass=[(150, 118, 78), (186, 150, 100), (214, 184, 130)]),    # ochre lapilli floor
    bank=(98, 70, 54), tuft=(150, 158, 118),
    cult=dict(retama=(128, 140, 104), retama_lit=(168, 176, 132), taj=(196, 52, 52), taj_lit=(232, 96, 80),
              block=(70, 50, 48), block_lit=(116, 82, 66), flow=(52, 40, 44), piton=(236, 226, 190)),
)

NIGHT = dict(
    sun_az=150, sun_alt=50, tone_edges=[0.5, 0.82], moon_light=False,
    stars=True, star=(250, 246, 226), n_stars=200,      # Teide's famously dark sky
    sky=DAY["sky"], haze=(56, 64, 110), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.2,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(150.0, 40.0, 10.0), moon_xy=(0.84, 0.13),
    bank=(16, 14, 32), tuft=(34, 36, 60),
)
NIGHT = T.moonlit(NIGHT, tone_edges=[0.45, 0.78], moon_light=False, sun_az=150, sun_alt=50)
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], grass=[(40, 36, 70), (54, 50, 88), (72, 66, 108)],
                             rock=[(30, 28, 62), (60, 56, 102), (104, 100, 156)]),
             cult=dict(retama=(40, 48, 72), retama_lit=(62, 72, 102), taj=(70, 40, 72), taj_lit=(96, 56, 92),
                       block=(18, 16, 36), block_lit=(36, 34, 64), flow=(22, 20, 46), piton=(170, 172, 220),
                       road=(26, 24, 46), car1=(96, 98, 136), car2=(72, 40, 70), glass=(20, 20, 40),
                       lamp=(255, 214, 140)))

DUSK = dict(
    sun_az=290, sun_alt=6, tone_edges=[0.3, 0.6],
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.25,
    pal=dict(snow=[(150, 132, 180), (244, 196, 184), (255, 230, 206)],
             rock=[(72, 50, 74), (140, 86, 90), (206, 130, 100)],
             forest=[(44, 40, 62), (56, 50, 70), (70, 62, 80)],
             grass=[(96, 70, 78), (140, 100, 90), (180, 130, 104)]),
    bank=(50, 36, 50), tuft=(100, 90, 90),
    cult=dict(retama=(84, 80, 84), retama_lit=(130, 116, 104), taj=(176, 56, 66), taj_lit=(220, 100, 90),
              block=(54, 36, 50), block_lit=(98, 64, 66), flow=(46, 32, 48), piton=(250, 214, 190),
              road=(76, 58, 72), car1=(240, 220, 210), car2=(176, 56, 60), lamp=(255, 220, 160)),
)


def tajinaste(dr, x, yb, h, c):
    """Tajinaste rojo (Echium wildpretii): a tall narrow red spire on a grey-green leaf rosette."""
    w = h * 0.14
    ys = np.linspace(0, 1, 14)
    half = w / 2 * (0.75 + 0.25 * np.sin(np.pi * ys)) * (1 - ys ** 3) + w * 0.06   # a blunt candle, round top
    dr.polygon([(x - hw, yb - y * h) for y, hw in zip(ys, half)] +
               [(x + hw, yb - y * h) for y, hw in zip(ys[::-1], half[::-1])], fill=c["taj"])
    dr.polygon([(x - hw * 0.2, yb - y * h) for y, hw in zip(ys, half)] +
               [(x + hw, yb - y * h) for y, hw in zip(ys[::-1], half[::-1])], fill=c["taj_lit"])
    for f in (0.3, 0.5, 0.7):                              # flower whorls: short shade steps across the spike
        hw = w / 2 * 0.9
        dr.rectangle([x - hw, yb - f * h, x + hw, yb - f * h + max(1.0, h * 0.02)], fill=c["taj"])
    r = h * 0.12
    dr.ellipse([x - r, yb - r * 0.6, x + r, yb + r * 0.2], fill=c["retama"])


def retama(dr, x, yb, w, c):
    dr.ellipse([x - w / 2, yb - w * 0.55, x + w / 2, yb + w * 0.08], fill=c["retama"])
    dr.ellipse([x - w * 0.42, yb - w * 0.55, x + w * 0.1, yb - w * 0.15], fill=c["retama_lit"])


def extras(style):
    c = style["cult"]

    def f(img, sc, lab, ss):
        W, H = img.size
        L = lab.astype(np.int32)
        mat = np.where((L >= 1) & (L < T.SKY0) & (L != T.WATER_L), (L - 1) // (3 * T.NH), -1)
        a = np.asarray(img).copy()
        rng0 = np.random.default_rng(5)
        hh = np.nan_to_num(sc.h, nan=0)
        d = np.nan_to_num(sc.dist, nan=1e9)
        # Lavas Negras: long dark radial flows down the cone's right (north-east) face, tapering from the shoulder
        cone = (mat == T.ROCK) & (hh > 2500) & (d > 5000)
        sx = int(sc.summit_x * W) if hasattr(sc, "summit_x") else W // 2
        ys, xs = np.nonzero(cone)
        if len(ys):
            top = ys.min()
            for k in range(0):                             # off: the DEM shade already draws the Lavas Negras
                ang = rng0.uniform(0.15, 1.0)              # fall line slope (x per y) to the right of the summit
                x0 = sx + rng0.uniform(-0.01, 0.06) * W
                y0 = top + rng0.uniform(0.04, 0.09) * H
                ln = rng0.uniform(0.12, 0.26) * H
                wd = rng0.uniform(0.004, 0.009) * W
                yy = np.arange(int(y0), int(min(H, y0 + ln)))
                for y in yy:
                    t = (y - y0) / ln
                    xc = x0 + ang * (y - y0)
                    hw = wd * (0.4 + 0.6 * np.sin(np.pi * min(1.0, t * 1.2)))
                    xa, xb = int(max(0, xc - hw)), int(min(W, xc + hw))
                    if xb > xa:
                        row = cone[y, xa:xb]
                        seg = a[y, xa:xb]
                        seg[row] = np.asarray(c["flow"], np.uint8)
            # El Piton's pale sulphur-stained cap: the top ~3% of the cone's height
            cap = cone & (np.arange(H)[:, None] < top + 0.035 * H)
            a[cap] = (0.55 * a[cap] + 0.45 * np.asarray(c["piton"])).astype(np.uint8)
            # c22 (lead: "the cone's lit face is one flat brown plane"): lava-flow levees and pumice banding from the
            # DEM: gullies between flow lobes (local lows, drawn long along the fall line) one step darker, flow
            # crests one step lighter, and a pale pumice band of La Rambleta's shoulder with a ragged lower edge
            from scipy import ndimage as ndi
            cone_all = cone & ~cap                       # the cone only (a pale box sat on the near flows)
            tm = (mat >= 0).astype(np.float32)
            rel = hh - ndi.gaussian_filter(hh * tm, 0.02 * W) / np.maximum(ndi.gaussian_filter(tm, 0.02 * W), 1e-3)
            k_t, k_w = max(3, int(0.05 * H)), max(3, int(0.008 * W))
            low = ndi.uniform_filter((cone_all & (rel < -9)).astype(np.float32), (k_t, k_w)) > 0.55
            high = ndi.uniform_filter((cone_all & (rel > 9)).astype(np.float32), (k_t, k_w)) > 0.55
            low &= cone_all
            high &= cone_all & ~low
            for mk in (low, high):
                lb_, n_ = ndi.label(mk)
                if n_:
                    sz_ = ndi.sum(mk, lb_, range(1, n_ + 1))
                    mk &= np.isin(lb_, 1 + np.nonzero(sz_ > 0.003 * W * H)[0])
            fl = np.asarray(c["flow"], np.float32)
            pm = np.asarray(c["piton"], np.float32)
            af = a.astype(np.float32)
            af[low] = af[low] * 0.86 + fl * 0.14
            af[high] = af[high] * 0.78 + pm * 0.22
            xs_n = np.arange(W)
            wob = 60 * np.sin(xs_n / (0.031 * W)) + 35 * np.sin(xs_n / (0.013 * W) + 1.3)
            band = cone_all & (hh > (3380 + wob)[None, :]) & (hh < (3560 + wob)[None, :])
            band = ndi.uniform_filter(band.astype(np.float32), max(3, int(0.006 * W))) > 0.5
            band &= cone_all
            af[band] = af[band] * 0.78 + pm * 0.22
            a = np.clip(np.round(af), 0, 255).astype(np.uint8)
            sc.paint_base = a.copy()                     # trail exporter: the cone banding is land, not a motif
        from PIL import Image as _I
        img = _I.fromarray(a)
        dr = ImageDraw.Draw(img)
        # c22: one cultural marker: the TF-21 road across the caldera floor with two cars (El Portillo gate road),
        # drawn on the floor's own (grass-label) pixels only, under the plants
        floor = (mat == T.GRASS) | (mat == T.FOREST)
        rd = _I.new("L", (W, H), 0)
        rdr = ImageDraw.Draw(rd)
        pts = [(x, H * (0.752 - 0.034 * x / W + 0.006 * np.sin(x / W * 5.0))) for x in np.linspace(-20, W + 20, 80)]
        rdr.line(pts, fill=255, width=max(2, int(0.009 * H)))
        road = (np.asarray(rd) > 127) & floor
        a2 = np.asarray(img).copy()
        a2[road] = np.asarray(c.get("road", (96, 92, 96)), np.uint8)
        img = _I.fromarray(a2)
        dr = ImageDraw.Draw(img)
        for xf, col in ((0.115, c.get("car1", (236, 236, 232))), (0.62, c.get("car2", (190, 46, 44)))):
            x = xf * W
            y = H * (0.752 - 0.034 * xf + 0.006 * np.sin(xf * 5.0))
            if floor[int(y), int(x)]:
                cw, ch = 0.022 * W, 0.008 * H
                dr.rounded_rectangle([x - cw / 2, y - ch * 1.2, x + cw / 2, y + ch * 0.2], radius=ch * 0.3, fill=col)
                dr.rounded_rectangle([x - cw * 0.28, y - ch * 2.0, x + cw * 0.22, y - ch * 1.0], radius=ch * 0.3,
                                     fill=col)
                dr.rectangle([x - cw * 0.2, y - ch * 1.85, x + cw * 0.15, y - ch * 1.25],
                             fill=c.get("glass", (60, 70, 90)))
                if c.get("lamp"):
                    dr.ellipse([x + cw * 0.42, y - ch * 0.9, x + cw * 0.62, y - ch * 0.5], fill=c["lamp"])
        rng = np.random.default_rng(41)
        # the caldera floor: lava blocks, retama domes and tajinaste spires, far (small) to near (big)
        for yb0, n, s0 in [(0.74, 60, 0.010), (0.79, 44, 0.015), (0.84, 34, 0.022), (0.9, 18, 0.04),
                           (0.96, 8, 0.07)]:
            for _ in range(n):
                x = rng.uniform(0, 1) * W
                yb = (yb0 + rng.uniform(-0.02, 0.02)) * H
                retama(dr, x, yb, s0 * H * rng.uniform(1.2, 2.0), c)
            for _ in range(n // 3):
                x = rng.uniform(0, 1) * W
                yb = (yb0 + rng.uniform(-0.02, 0.02)) * H
                w = s0 * H * rng.uniform(0.5, 0.85)
                dr.polygon([(x - w, yb), (x - w * 0.6, yb - w * 0.7), (x + w * 0.2, yb - w * 0.85),
                            (x + w * 0.9, yb - w * 0.3), (x + w, yb)], fill=c["block"])
                dr.polygon([(x - w * 0.6, yb - w * 0.7), (x + w * 0.2, yb - w * 0.85), (x, yb - w * 0.3)],
                           fill=c["block_lit"])
            for _ in range(max(2, n // 4)):
                x = rng.uniform(0, 1) * W
                if 0.35 * W < x < 0.7 * W and yb0 < 0.9:
                    continue
                tajinaste(dr, x, (yb0 + rng.uniform(-0.01, 0.02)) * H, s0 * H * rng.uniform(1.8, 2.6), c)
        img = T.shore_bank(img, style["bank"], 0.978, seed=9, tufts=False)
        return T.clumped_tufts(img, style["tuft"], 0.978, seed=9)
    return f


FRAME = dict(fov=40.0, exag=1.15, summit_x=0.56, summit_y=0.30)


def main():
    t0 = time.time()
    sc = T.Scene("teide", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                 summit_y=FRAME["summit_y"], dmax_km=40, d0=0.3)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/teide-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/teide-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/teide.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
