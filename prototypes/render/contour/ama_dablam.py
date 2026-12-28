"""Ama Dablam from Tengboche as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python ama_dablam.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402

# fir-and-rhododendron forest, juniper olive, tawny grass, grey-brown rock, violet-grey high rock, white ice
HYPS_DAY = [(3200, (52, 96, 66)), (3800, (60, 108, 70)), (4100, (128, 140, 84)), (4500, (176, 156, 98)),
            (4900, (168, 132, 104)), (5300, (146, 126, 150)), (5700, (204, 204, 226)), (6000, (240, 242, 248)),
            (6812, (252, 252, 254))]
HYPS_NIGHT = [(3200, (20, 36, 48)), (4100, (34, 46, 64)), (4900, (58, 60, 92)), (5500, (96, 104, 156)),
              (6000, (150, 160, 210)), (6812, (176, 186, 228))]

DAY = dict(
    step=100, hyps=HYPS_DAY, sun_az=160, sun_alt=45, sub=True, occ_ratio=1.3, occ_add=400,
    shade=(90, 96, 160), light=(255, 246, 224), shade_amt=0.45, light_amt=0.25,
    haze=(196, 212, 232), haze_km=[6, 12, 25], haze_amt=[0.0, 0.05, 0.1, 0.18],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9, sky_steps=14,
    sky=[(70, 120, 200), (86, 136, 208), (104, 152, 216), (126, 170, 222), (152, 190, 228), (180, 208, 232),
         (206, 222, 234)], sky_bot=0.5,
    g_window=(60, 56, 64), g_stone=(150, 140, 130), g_roof_np=[(60, 110, 170), (70, 140, 100), (180, 60, 50)],
    g_trunk=(70, 52, 40), g_yak=(52, 40, 36), g_stupa=(246, 242, 232), g_gold=(222, 170, 60),
    g_pine=(40, 80, 60), g_rhodo_leaf=(48, 88, 60), g_rhodo=(214, 52, 70),
    g_shadow=(30, 40, 60, 70), g_size=16, rockrule=None,  # rock by slope gave grey blobs on the spire (tried 44 and 58 deg)
    bank_hi=(196, 168, 104), bank_lo=(120, 96, 66), bank_line=(150, 124, 80), bank_ridge=(120, 96, 64))

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=230, sun_alt=35,
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.5, light_amt=0.3,
             haze=(52, 60, 108), haze_amt=[0.0, 0.05, 0.1, 0.16],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(10, 14, 40), (14, 20, 52), (20, 26, 64), (26, 34, 78), (36, 44, 92), (48, 56, 106), (62, 70, 118)],
             stars=600, moon=(0.88, 0.1, 13), moon_col=(252, 244, 214), moon_rings=[(34, 42, 90), (44, 52, 102)],
             g_window=(255, 200, 110), g_stone=(56, 56, 78), g_roof_np=[(36, 52, 90), (36, 64, 70), (90, 40, 50)],
             g_trunk=(26, 24, 36), g_yak=(28, 26, 36), g_stupa=(150, 156, 190), g_gold=(150, 130, 90),
             g_pine=(18, 30, 40), g_rhodo_leaf=(20, 32, 40), g_rhodo=(90, 40, 60),
             g_whitewash=(140, 146, 180), g_maroon=(70, 34, 48), g_roof_gompa=(90, 40, 50), g_door=(60, 30, 40),
             g_shadow=(0, 0, 20, 70), g_yak_pack=(100, 40, 52), g_cord=(40, 40, 60),
             g_flag_cols=[(36, 56, 120), (130, 134, 160), (110, 40, 52), (40, 84, 70), (130, 112, 56)],
             bank_hi=(40, 44, 66), bank_lo=(14, 16, 28), bank_line=(30, 34, 52), bank_ridge=(60, 66, 100))

DAWN = dict(DAY, sun_az=255, sun_alt=8,  # evening alpenglow: the sun behind the viewer lights the face
            shade=(100, 90, 160), light=(255, 200, 160), light_amt=0.45, shade_amt=0.35,
            sky=[(96, 110, 180), (136, 132, 192), (184, 156, 192), (228, 176, 180), (246, 198, 170), (252, 220, 182),
                 (252, 236, 206)], haze=(214, 192, 206))

# the Tengboche meadow, raised in front of the gorge (poster licence): gently tilted, high at the right where the
# gompa stands, its edge falling away into the Imja gorge
_CX = [0.0, 0.15, 0.32, 0.5, 0.68, 0.85, 1.0]
_CY = [0.80, 0.805, 0.815, 0.81, 0.795, 0.785, 0.79]


def crest(fx):
    return float(np.interp(fx, _CX, _CY)) + 0.003 * math.sin(fx * 21.0 + 1.3)


def glyphs():
    g = []
    items = [
        ("pine", 0.03, 0.06, 3.0), ("pine", 0.075, 0.03, 2.2), ("rhodo", 0.11, 0.05, 1.6), ("rhodo", 0.15, 0.04, 1.2),
        ("lodge", 0.22, 0.012, 1.3), ("lodge", 0.265, 0.02, 1.5), ("lodge", 0.31, 0.014, 1.25),
        ("flagline", 0.365, 0.03, 1.5), ("yak", 0.43, 0.04, 1.8), ("yak", 0.48, 0.045, 1.6), ("yak", 0.52, 0.04, 1.4),
        ("stupa", 0.64, 0.03, 2.2), ("gompa", 0.78, 0.022, 2.4), ("flagline", 0.875, 0.026, 1.4),
        ("pine", 0.945, 0.05, 2.6), ("pine", 0.985, 0.06, 3.1), ("rhodo", 0.915, 0.055, 1.3)]
    roofs = {0.22: 1, 0.265: 0, 0.31: 2}
    for i, (k, fx, dy, s) in enumerate(items):
        seed = i + 1
        if k == "lodge":
            seed = _seed_for(roofs[fx])
        g.append(dict(kind=k, fx=fx, fy=crest(fx) + dy, size=s, check=False, seed=seed))
    g.sort(key=lambda t: t["fy"])
    # fir and rhododendron stands on the lower spurs across the gorge (kept only where terrain is under them)
    rng = np.random.default_rng(7)
    mid = []
    for cx, cy in [(0.2, 0.745), (0.31, 0.755), (0.62, 0.76), (0.74, 0.735), (0.86, 0.715), (0.95, 0.70)]:
        for k in range(11):
            kind = "rhodo" if k % 4 == 3 else "pine"
            fy = cy + rng.uniform(-0.012, 0.012)
            mid.append(dict(kind=kind, fx=cx + rng.uniform(-0.03, 0.03), fy=fy, shadow=False,
                            size=(0.55 if kind == "pine" else 0.4) * (1 + (fy - 0.7) * 4), seed=200 + len(mid)))
    mid.sort(key=lambda t: t["fy"])
    return mid + g


def _seed_for(idx, n=3):
    s = 1
    while int(np.random.default_rng(s).integers(n)) != idx:
        s += 1
    return s


def tooth(img, sc, st, ss, terr, wat):
    """c4: the DEM summit (smeared by the summit lift) reads as a round gumdrop; the photo's top is a sharp tooth with a
    very steep right ridge and a longer left arm. Re-sample the top ~11% of the frame row by row toward the tip with a
    stronger squeeze on the right (sky rows are a vertical gradient, so sampling sky within the same row is seamless)."""
    from PIL import Image as _I
    a = np.asarray(img).astype(np.float32)
    H, W = terr.shape
    x0, x1 = int((sc.summit_x - 0.12) * W), int((sc.summit_x + 0.12) * W)
    rows = np.nonzero(terr[:, x0:x1].any(1))[0]
    if not len(rows):
        return img
    yt = int(rows[0])
    xt = float(np.mean(np.nonzero(terr[yt + 2, x0:x1])[0]) + x0)
    L = int(st.get("tooth_L", 0.13) * H)
    ar, al = st.get("tooth_r", 1.8), st.get("tooth_l", 0.45)
    lean = st.get("tooth_lean", 0.014) * W            # the tip leans right: steep right ridge, longer left arm
    xs = np.arange(W, dtype=np.float32)
    dx = np.abs(xs - xt) / W
    wfall = np.clip((0.16 - dx) / 0.12, 0, 1)
    wfall = wfall * wfall * (3 - 2 * wfall)          # smoothstep: the squeeze fades out away from the tooth
    out = a.copy()
    for y in range(max(0, yt - 2), min(H, yt + L)):
        f = (1.0 - (y - yt) / L) ** 1.6
        xc = xt + lean * f
        s = 1.0 + np.where(xs > xc, ar, al) * f * wfall
        src = xt + (xs - xc) * s
        src = np.clip(src, 0, W - 1)
        for c in range(3):
            out[y, :, c] = np.interp(src, xs, a[y, :, c])
    return _I.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def dablam(img, sc, st, ss, terr, wat):
    """c5: the Dablam, the hanging glacier on the face below the summit. A calm white ice bulge across the face (clipped
    to the mountain at both ridges, so it is tied to the face, never a free lens), a thin blue serac front under it, a
    band of grey rock below and a faint grey-violet rock zone above so the white ice reads on the white spire."""
    from PIL import Image as _I, ImageDraw as _D
    a = np.asarray(img).astype(np.float32)
    H, W = terr.shape
    u = W / 1280.0
    x0, x1 = int((sc.summit_x - 0.12) * W), int((sc.summit_x + 0.12) * W)
    rows = np.nonzero(terr[:, x0:x1].any(1))[0]
    if not len(rows):
        return img
    yt = float(rows[0])
    xt = float(np.mean(np.nonzero(terr[int(yt) + 2, x0:x1])[0]) + x0) + st.get("tooth_lean", 0.014) * W
    # not-sky: compare each row to its sky colour far right of the spire (open sky there at these heights)
    xr = min(W - 1, int(xt + 0.25 * W))
    land = np.linalg.norm(a - a[:, xr:xr + 1, :], axis=-1) > 18.0
    xs = np.arange(-140, 81, 3)

    def poly(top, bot, xa=-140, xb=80):
        xx = xs[(xs >= xa) & (xs <= xb)]
        return [(xt + x * u, yt + top(x) * u) for x in xx] + [(xt + x * u, yt + bot(x) * u) for x in xx[::-1]]

    def mask(pts):
        m = _I.new("L", (W, H), 0)
        _D.Draw(m).polygon(pts, fill=255)
        return (np.asarray(m) > 0) & land

    # the ice: anchored on the left ridge (runs past it into the sky mask), thickest left of the fall line, tapering
    # to nothing at x ~ +28 on the face (not a full-width band)
    xa, xb = -130, 30
    thick = lambda x: 22.0 * max(0.0, math.sin(math.pi * min(1.0, max(0.0, (x + 110) / 140.0)))) ** 0.7
    g_top = lambda x: 72 + 0.1 * (x + 40) - 0.25 * thick(x)
    g_bot = lambda x: g_top(x) + thick(x)
    ice = mask(poly(g_top, g_bot, xa, xb))
    front = mask(poly(lambda x: g_bot(x) - min(3.5, thick(x) * 0.3), g_bot, xa, xb))
    # steep rock under the ice: an apron that fades out downward and toward the taper
    rock_bot = lambda x: g_bot(x) + 4 + 0.9 * thick(x) + 4 * math.sin(x / 11.0 + 1.0)
    rock = mask(poly(g_bot, rock_bot, xa, xb))
    yy = np.arange(H, dtype=np.float32)[:, None]
    night = st.get("line_mul", 0.7) > 1.0
    rk_c = np.array((72, 72, 106) if night else (150, 140, 146), float)
    ic_c = np.array((178, 188, 228) if night else (253, 254, 255), float)
    fr_c = np.array((80, 90, 134) if night else (172, 186, 218), float)
    fade = np.clip(1.0 - (yy - (yt + 80 * u)) / (34 * u), 0.25, 1.0)
    fade = np.broadcast_to(fade, (H, W))
    for m_, c_, t_ in ((rock, rk_c, 0.45), (ice, ic_c, 0.9), (front, fr_c, 0.7)):
        tt = (t_ * (fade[m_] if m_ is rock else 1.0))
        tt = np.asarray(tt, dtype=np.float32).reshape(-1, 1) if np.ndim(tt) else tt
        if m_ is ice:
            # the ice keeps the spire's own hue at every hour (dawn pink, night blue): a step lighter, not paper white
            a[m_] = np.minimum(255.0, a[m_] * 1.06 + 10.0)
            continue
        if m_ is front:
            a[m_] = a[m_] * 0.8 + np.array((0, 4, 14), float)   # serac front: the face's own colour in shade
            continue
        a[m_] = a[m_] * (1 - tt) + c_ * tt
    return _I.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def post(img, sc, st, ss, terr, wat):
    return bank(dablam(tooth(img, sc, st, ss, terr, wat), sc, st, ss, terr, wat), sc, st, ss, terr, wat)


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    xs = list(range(0, W + 8, 4))
    top = [crest(x / W) * H for x in xs]
    u = W / 1280.0
    lines = []
    for k in range(1, 13):
        off = (k ** 1.4) * 3.4 * u
        wob = 1.0 * u * k ** 0.5
        lines.append([(x, t + off + wob * math.sin(x / (66.0 * u) + k * 1.9)) for x, t in zip(xs, top)])
    c_hi, c_lo = st["bank_hi"], st["bank_lo"]
    d.polygon([(0, H)] + list(zip(xs, top)) + [(W, H)], fill=c_hi)
    for k, ln in enumerate(lines):
        v = (k + 1) / len(lines)
        c = tuple(int(c_hi[i] + (c_lo[i] - c_hi[i]) * v ** 0.7) for i in range(3))
        d.polygon([(0, H)] + ln + [(W, H)], fill=c)
    for ln in lines if st.get("bank_line") is not None else []:   # lite lines (c4): bank keeps fills only
        d.line(ln, fill=st["bank_line"], width=max(1, int(0.9 * ss)))
    d.line(list(zip(xs, top)), fill=st["bank_ridge"], width=max(1, int(1.3 * ss)))
    return img


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    fov = float(os.environ.get("FOV", "29"))
    # a narrower summit lift keeps the photo's pointed tooth (the default 90 m smear rounded it); LIFT_SIGMA to try
    C.F.PEAKS["ama-dablam"]["lift_sigma"] = float(os.environ.get("LIFT_SIGMA", "90"))
    sc = C.F.Scene("ama-dablam", fov=fov, exag=1.1, summit_x=0.6, summit_y=0.2, dmax_km=40, d0=25.0)
    C.lift_eye(sc, float(os.environ.get("EYE", "150")))
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/ama-dablam-h12.00-app.png", glyphs(), post)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/ama-dablam-h21.00-app.png", glyphs(), post)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        C.render(sc, DAWN, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/ama-dablam.png", glyphs(), post)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
