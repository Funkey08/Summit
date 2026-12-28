"""Everest from Kala Patthar as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python everest.py [app] [wall]
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402
from glyphs import cluster  # noqa: E402

# moraine olive and ochre, rust scree, violet-grey rock, pale violet high rock; snow and ice from the snow rule
HYPS_DAY = [(4800, (132, 150, 92)), (5100, (186, 170, 104)), (5400, (206, 148, 90)), (5700, (178, 116, 100)),
            (6000, (150, 128, 156)), (6300, (200, 198, 222)), (6700, (236, 238, 246)), (8849, (250, 250, 252))]
HYPS_NIGHT = [(4800, (34, 52, 62)), (5400, (60, 64, 88)), (5900, (74, 70, 110)), (6300, (110, 118, 168)),
              (6700, (146, 156, 204)), (8849, (170, 180, 222))]

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=150, sun_alt=50, sub=True, occ_ratio=1.3, occ_add=400, snow_smooth=0.025, snow_min=0.004,
    shade=(90, 96, 160), light=(255, 246, 224), shade_amt=0.45, light_amt=0.25,
    # rock-by-slope (snow_smooth or rockrule) gave camouflage blobs here: plain hypsometric bands instead;
    # only the steep summit pyramid above 7600 m is bare dark rock (the black pyramid of the photos)
    rockrule=(7600, 38, (92, 80, 118), 0.8, 0.02, 30),
    haze=(196, 212, 232), haze_km=[6, 12, 25], haze_amt=[0.0, 0.05, 0.1, 0.18],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(70, 120, 200), (86, 136, 208), (104, 152, 216), (126, 170, 222), (152, 190, 228), (180, 208, 232),
         (206, 222, 234)], sky_bot=0.45,
    g_window=(60, 56, 64), g_stone=(150, 140, 130), g_roof_np=[(60, 110, 170), (70, 140, 100), (180, 60, 50)],
    g_trunk=(70, 52, 40), g_yak=(52, 40, 36), g_stupa=(246, 242, 232), g_gold=(222, 170, 60),
    g_shadow=(30, 40, 60, 70), g_size=16,
    calm_near=dict(frac=0.85, h_min=5600, col=(176, 170, 200), amt=0.42),
    glacier=(214, 220, 230), glacier_line=(168, 172, 190), tents=[(240, 180, 40), (220, 90, 40), (60, 120, 190)])

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=230, sun_alt=35, rockrule=(7600, 38, (78, 78, 120), 0.8, 0.02, 30),
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.5, light_amt=0.3,
             
             haze=(52, 60, 108), haze_amt=[0.0, 0.05, 0.1, 0.16],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(10, 14, 40), (14, 20, 52), (20, 26, 64), (26, 34, 78), (36, 44, 92), (48, 56, 106), (62, 70, 118)],
             stars=600, moon=(0.88, 0.1, 13), moon_col=(252, 244, 214), moon_rings=[(34, 42, 90), (44, 52, 102)],
             g_window=(255, 200, 110), g_stone=(56, 56, 78), g_roof_np=[(36, 52, 90), (36, 64, 70), (90, 40, 50)],
             g_trunk=(26, 24, 36), g_yak=(28, 26, 36), g_stupa=(150, 156, 190), g_gold=(150, 130, 90),
             g_shadow=(0, 0, 20, 70), plume=[(110, 120, 176, 120), (150, 162, 208, 170)], g_yak_pack=(100, 40, 52),
             g_flag_cols=[(36, 56, 120), (130, 134, 160), (110, 40, 52), (40, 84, 70), (130, 112, 56)], g_cord=(40, 40, 60),
             plume_line=(92, 102, 160, 190), calm_near=dict(frac=0.85, h_min=5600, col=(50, 54, 90), amt=0.55),
             glacier=(70, 78, 118), glacier_line=(50, 56, 90), tents=[(255, 200, 110), (230, 150, 80), (255, 214, 140)])

DUSK = dict(DAY, sun_az=260, sun_alt=10, rockrule=(7600, 38, (110, 74, 104), 0.8, 0.02, 30), shade=(100, 90, 160), light=(255, 196, 150), light_amt=0.45, shade_amt=0.35,
            
            sky=[(80, 96, 170), (118, 120, 186), (166, 140, 190), (214, 160, 180), (240, 184, 166), (250, 206, 172),
                 (252, 226, 194)], haze=(212, 186, 204), plume=[(240, 200, 196, 140), (252, 226, 214, 200)],
            plume_line=(214, 168, 178, 190), calm_near=dict(frac=0.85, h_min=5600, col=(196, 164, 186), amt=0.38),
            glacier=(226, 210, 222), glacier_line=(184, 160, 182))


import numpy as _np

# raised foreground: the Kala Patthar crest (left, high) falling to the Gorak Shep moraine flat (right), drawn as a
# contoured knoll in front of the real terrain so no wide empty moraine band is left (poster licence)
_CX = [0.0, 0.08, 0.18, 0.30, 0.42, 0.55, 0.70, 0.85, 1.0]
_CY = [0.69, 0.68, 0.70, 0.765, 0.825, 0.845, 0.842, 0.835, 0.82]   # c3: left crest raised, less of the near mass


def crest(fx):
    return float(_np.interp(fx, _CX, _CY)) + 0.004 * math.sin(fx * 23.0 + 0.7)


def glyphs():
    g = []
    # life on the raised foreground, grouped and big enough to read (feet above the calm foot band, y < 0.89 H):
    # cairn wrapped in prayer flags on the crest, an eyed stupa, a yak caravan, the Gorak Shep lodges by the pond
    fg = [("cairn", 0.13, 0.018, 2.4), ("cairn", 0.035, 0.012, 1.3), ("stupa", 0.27, 0.035, 1.9),
          ("yak", 0.40, 0.032, 1.9), ("yak", 0.455, 0.036, 1.75), ("yak", 0.505, 0.034, 1.6),
          ("lodge", 0.75, 0.022, 1.7), ("lodge", 0.815, 0.03, 1.9), ("lodge", 0.885, 0.02, 1.6),
          ("lodge", 0.945, 0.032, 1.8), ("cairn", 0.70, 0.03, 1.2)]
    for i, (k, fx, dy, s) in enumerate(fg):
        if k == "lodge":
            continue
        g.append(dict(kind=k, fx=fx, fy=crest(fx) + dy, size=s, check=False, seed=i + 1))
    # Gorak Shep: a cluster of stone lodges in depth (back ones higher and smaller), blue and green roofs, one red
    lod = [(0.80, 0.012, 1.3, 0), (0.875, 0.008, 1.25, 1), (0.935, 0.015, 1.35, 0), (0.755, 0.03, 1.75, 1),
           (0.85, 0.034, 1.9, 2), (0.955, 0.04, 1.8, 0)]
    for fx, dy, s, roof in lod:
        g.append(dict(kind="lodge", fx=fx, fy=crest(fx) + dy, size=s, check=False, seed=_seed_for(roof)))
    return g


def _seed_for(idx, n=3):
    """First rng seed whose lodge roof pick (glyphs.g_lodge) is roof index idx."""
    s = 1
    while int(_np.random.default_rng(s).integers(n)) != idx:
        s += 1
    return s


def plume(img, sc, st, ss, terr):
    """Everest's wind plume streaming right of the summit: flat tapered tones with a few stream lines."""
    from PIL import Image as _I, ImageDraw
    W, H = img.size
    # the drawn summit: the highest terrain pixel (the DEM summit, not the surveyed point, which sits a little off)
    import numpy as np_
    first = np_.where(terr.any(0), terr.argmax(0), H)
    sx = int(np_.argmin(first))
    sy = float(first[sx])
    L = 0.22 * W
    night = st is NIGHT
    tones = st.get("plume", [(232, 236, 246, 150), (246, 248, 252, 210)])
    lay = _I.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    def yc_(t):
        return sy + 0.012 * H + 0.05 * H * t ** 1.3 - 0.012 * H * math.sin(t * math.pi)

    for j, (tc, th) in enumerate(zip(tones, (1.0, 0.5))):
        up, lo = [], []
        for i in range(41):
            t = i / 40.0
            x = sx + 0.004 * W + L * t
            yc = yc_(t)
            hw = 0.028 * H * th * (min(1.0, t * 5) ** 0.8) * (1 - 0.98 * t) ** 0.9
            up.append((x, yc - hw * 0.9))
            lo.append((x, yc + hw * 1.0))
        d.polygon(up + lo[::-1], fill=tc)
    lc = st.get("plume_line", (200, 208, 228, 200))
    for k in (-0.45, 0.35):
        ln = []
        for i in range(30):
            t = 0.06 + 0.6 * i / 29.0
            x = sx + 0.004 * W + L * t
            ln.append((x, yc_(t) + k * 0.028 * H * (1 - 0.85 * t) ** 0.8))
        d.line(ln, fill=lc, width=max(1, int(0.8 * ss)))
    out = img.convert("RGBA")
    out.alpha_composite(lay)
    return out.convert("RGB")


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    night = st is NIGHT
    img = plume(img, sc, st, ss, terr)
    d = ImageDraw.Draw(img)
    xs = list(range(0, W + 8, 4))
    top = [crest(x / W) * H for x in xs]
    # Khumbu glacier: a pale ice ribbon at the foot of the range, sliding right behind the knoll, with moraine stripes
    # (drawn like contours) and the yellow/orange tents of Base Camp on its upper end
    gx = _np.linspace(0.43, 1.02, 80)
    ramp_ = _np.clip((gx - 0.43) / 0.12, 0, 1)
    ramp_ = ramp_ * ramp_ * (3 - 2 * ramp_)            # the ribbon tapers to a point at its left (icefall) end
    g_up = _np.array([crest(x) + 0.01 - (0.04 + 0.012 * (1 - (x - 0.43) / 0.59)) * r + 0.003 * r * math.sin(x * 31)
                      for x, r in zip(gx, ramp_)])
    g_lo = _np.array([crest(x) + 0.01 for x in gx])
    d.polygon([(x * W, y * H) for x, y in zip(gx, g_up)] + [(x * W, y * H) for x, y in zip(gx[::-1], g_lo[::-1])],
              fill=st["glacier"])
    for k in (0.3, 0.55, 0.8):
        d.line([(x * W, (a + (b - a) * k + 0.003 * math.sin(x * 23 + k * 5)) * H) for x, a, b in zip(gx, g_up, g_lo)],
               fill=st["glacier_line"], width=max(1, int(0.8 * ss)))
    rng = _np.random.default_rng(12)
    u = W / 1280.0
    for i in range(16):
        fx = 0.51 + 0.1 * rng.random() ** 1.3
        gy = float(_np.interp(fx, gx, g_up))
        y = (gy + 0.004 + 0.012 * rng.random()) * H
        x = fx * W
        s = (4.0 + 2.0 * rng.random()) * u
        c = st["tents"][int(rng.integers(len(st["tents"])))]
        d.polygon([(x - s, y), (x + s, y), (x + 0.2 * s, y - 1.3 * s)], fill=c)
    fill = (22, 24, 40) if night else (112, 98, 86)
    pts = [(0, H)] + list(zip(xs, top)) + [(W, H)]
    d.polygon(pts, fill=fill)
    # contour (form) lines of the knoll, parallel to its crest and closing up toward it (it falls away from the eye);
    # the bands between them step from a lit ochre crest down to dark umber at the foot (near dark)
    lc = (40, 44, 70) if night else (88, 76, 68)
    c_hi = (52, 56, 86) if night else (176, 150, 112)
    c_lo = (16, 18, 32) if night else (92, 78, 70)
    lines = []
    for k in range(1, 14):
        off = (k ** 1.35) * 4.2 * (W / 1280.0)
        wob = 1.2 * (W / 1280.0) * k ** 0.5
        lines.append([(x, t + off + wob * math.sin(x / (60.0 * W / 1280.0) + k * 1.7)) for x, t in zip(xs, top)])
    for k, ln in enumerate(lines):
        u = (k + 1) / len(lines)
        c = tuple(int(c_hi[i] + (c_lo[i] - c_hi[i]) * u ** 0.7) for i in range(3))
        d.polygon([(0, H)] + ln + [(W, H)], fill=c)
    for ln in lines:
        if st.get("bank_line", 1) is None:
            break
        d.line(ln, fill=lc, width=max(1, int(0.9 * ss)))
    # crest ridge line, lighter band just under it (lit edge)
    d.line(list(zip(xs, top)), fill=(56, 62, 98) if night else (70, 60, 56), width=max(1, int(1.3 * ss)))
    # Gorak Shep's frozen milky pond on the flat
    px, py = 0.6 * W, (crest(0.6) + 0.03) * H
    d.ellipse([px - 0.07 * W, py - 0.011 * H, px + 0.065 * W, py + 0.011 * H],
              fill=(60, 72, 110) if night else (206, 216, 222))
    d.line([(px - 0.045 * W, py), (px + 0.04 * W, py)], fill=(90, 104, 150) if night else (178, 192, 204),
           width=max(1, int(0.8 * ss)))
    return img


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    sc = C.F.Scene("everest", fov=40.0, exag=1.0, summit_x=0.55, summit_y=0.2, dmax_km=45, d0=25.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/everest-h12.00-app.png", glyphs(), bank)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/everest-h21.00-app.png", glyphs(), bank)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        C.render(sc, DUSK, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/everest.png", glyphs(), bank)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
