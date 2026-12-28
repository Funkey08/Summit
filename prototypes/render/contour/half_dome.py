"""Half Dome from Yosemite Valley (Sentinel Bridge over the Merced) as colour contour-line art.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python half_dome.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contour as C  # noqa: E402

# valley meadow green, conifer green on talus and ledges, warm light granite, pale granite crown
HYPS_DAY = [(1180, (110, 140, 76)), (1350, (64, 106, 66)), (1600, (76, 112, 70)), (1800, (150, 150, 128)),
            (2100, (196, 188, 172)), (2400, (214, 206, 192)), (2694, (234, 228, 218))]
HYPS_NIGHT = [(1180, (24, 40, 46)), (1600, (30, 46, 58)), (1900, (62, 66, 100)), (2300, (104, 110, 158)),
              (2694, (150, 158, 204))]

DAY = dict(
    step=50, hyps=HYPS_DAY, sun_az=200, sun_alt=50, sub=True, occ_ratio=1.3, occ_add=300,
    shade=(90, 96, 150), light=(255, 240, 214), shade_amt=0.42, light_amt=0.28,
    haze=(196, 212, 232), haze_km=[4, 7, 14], haze_amt=[0.0, 0.05, 0.12, 0.2],
    line_mul=0.68, index_mul=0.56, lw=0.85, lw_index=1.25, ridge_mul=0.55, line_alpha=0.9,
    sky=[(70, 124, 204), (92, 142, 212), (120, 164, 220), (156, 190, 228), (196, 214, 232)], sky_bot=0.55,
    g_window=(60, 56, 64), g_trunk=(76, 56, 42), g_pine=(40, 82, 58), g_oak=(96, 128, 62), g_deer=(150, 110, 74),
    g_wall=(240, 236, 224), g_roof_ch=(120, 74, 52), g_shadow=(30, 40, 60, 70), g_size=16,
    g_stone=(150, 128, 104), g_roof_np=[(96, 64, 46), (110, 74, 52)],
    bank_hi=(150, 176, 92), bank_lo=(70, 106, 60), bank_line=(110, 140, 72), bank_ridge=(96, 124, 66),
    river=(84, 146, 170), river_line=(186, 222, 226), river_bank=(206, 196, 160))

NIGHT = dict(DAY, hyps=HYPS_NIGHT, sun_az=230, sun_alt=35,
             shade=(18, 20, 50), light=(170, 190, 232), shade_amt=0.5, light_amt=0.3,
             haze=(52, 60, 108), haze_amt=[0.0, 0.05, 0.1, 0.16],
             line_mul=1.25, line_add=(14, 22, 34), index_mul=1.45, index_add=(30, 40, 60), ridge_mul=1.0,
             ridge_add=(40, 50, 80), line_alpha=0.7,
             sky=[(10, 14, 40), (16, 22, 56), (24, 32, 74), (40, 48, 98), (62, 70, 118)],
             stars=600, moon=(0.88, 0.1, 13), moon_col=(252, 244, 214), moon_rings=[(34, 42, 90), (44, 52, 102)],
             g_window=(255, 200, 110), g_trunk=(26, 24, 36), g_pine=(16, 30, 38), g_oak=(24, 38, 42),
             g_deer=(70, 62, 78), g_deer_rump=(120, 120, 150), g_wall=(120, 124, 150), g_roof_ch=(50, 40, 56),
             g_shadow=(0, 0, 20, 70), g_stone=(56, 54, 72), g_roof_np=[(40, 34, 46), (46, 38, 50)],
             g_flag_red=(110, 40, 56), g_flag_white=(170, 172, 196), g_flag_blue=(30, 36, 80), g_pole=(110, 112, 136),
             bank_hi=(40, 54, 66), bank_lo=(14, 20, 30), bank_line=(30, 42, 56), bank_ridge=(60, 70, 100),
             river=(30, 40, 80), river_line=(150, 160, 210), river_bank=(50, 56, 80), night=True)

DUSK = dict(DAY, sun_az=275, sun_alt=6,  # alpenglow on the face at sunset (the classic Half Dome evening)
            shade=(100, 90, 160), light=(255, 180, 130), light_amt=0.5, shade_amt=0.35,
            sky=[(84, 96, 172), (150, 136, 196), (226, 170, 180), (250, 202, 168), (252, 230, 200)],
            haze=(214, 190, 206), river=(150, 140, 190), river_line=(252, 214, 196))

# c4: Half Dome is the clear hero: two calm planes (one lit, one shaded) within ~650 m of the summit; the cliffs
# around it pulled toward one quiet grey so the dome holds the strongest contrast
_HERO = dict(latlon=(37.7459, -119.5332), r=820, h_min=1750, sun_az=200, sun_alt=50, smooth=0.03, amt=0.8,
             lit_h=1750, lit_fade=420.0,
             # the sheer face as seen from Glacier Point (traced from the c4 first light test), offsets from the summit
             face_poly=[(-22, 3), (32, 0), (72, 18), (67, 103), (32, 183), (-28, 273), (-68, 363), (-78, 403),
                        (-168, 403), (-128, 273), (-68, 133)])
DAY["hero"] = dict(_HERO, lit=(240, 230, 210), shade=(132, 134, 166), quiet=dict(col=(170, 168, 156), amt=0.45, h_min=1450, dfar=12.0))
NIGHT["hero"] = dict(_HERO, lit=(168, 176, 222), shade=(54, 58, 98), quiet=dict(col=(50, 56, 86), amt=0.45, h_min=1450, dfar=12.0))
DUSK["hero"] = dict(_HERO, sun_az=275, sun_alt=6, lit=(255, 192, 150), shade=(118, 100, 158),
                    quiet=dict(col=(170, 150, 170), amt=0.4, h_min=1450, dfar=12.0))

# raised valley-floor meadow (poster licence) with the Merced winding across it
_CX = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
_CY = [0.79, 0.80, 0.805, 0.80, 0.795, 0.79]


def crest(fx):
    return float(np.interp(fx, _CX, _CY)) + 0.003 * math.sin(fx * 19.0 + 0.4)


def river_y(fx):
    """Centre line of the Merced across the meadow (fraction of H)."""
    return crest(fx) + 0.055 + 0.018 * math.sin(fx * 5.2 + 0.8) + 0.006 * math.sin(fx * 13.0)


def glyphs():
    g = []
    items = [
        ("pine", 0.025, 0.08, 4.2), ("pine", 0.07, 0.05, 3.2), ("oak", 0.12, 0.03, 2.4),
        ("church", 0.22, 0.03, 2.2), ("oak", 0.28, 0.02, 1.7), ("pine", 0.31, 0.008, 1.9),
        ("deer", 0.40, 0.024, 1.5), ("deer", 0.43, 0.03, 1.3), ("deer", 0.47, 0.022, 1.2),
        ("oak", 0.62, 0.016, 1.9), ("pine", 0.66, 0.006, 2.0), ("lodge", 0.745, 0.01, 2.1), ("lodge", 0.79, 0.003, 1.6), ("usflag", 0.705, 0.012, 2.0),
        ("deer", 0.55, 0.018, 1.2),
        ("oak", 0.86, 0.03, 2.5), ("pine", 0.935, 0.06, 3.6), ("pine", 0.98, 0.085, 4.4)]
    for i, (k, fx, dy, s) in enumerate(items):
        g.append(dict(kind=k, fx=fx, fy=crest(fx) + dy, size=s, check=False, seed=i + 1))
    g.sort(key=lambda t: t["fy"])
    return g


def bank(img, sc, st, ss, terr, wat):
    from PIL import ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    xs = list(range(0, W + 8, 4))
    top = [crest(x / W) * H for x in xs]
    u = W / 1280.0
    # a dark conifer edge along the meadow's back (the valley forest), seeded crown tips
    rng = np.random.default_rng(4)
    tips = [(x, t - (4 + 7 * rng.random() ** 2) * u) for x, t in zip(xs, top)]
    d.polygon([(0, H)] + tips + [(W, H)], fill=st["g_pine"])
    lines = []
    for k in range(1, 12):
        off = (k ** 1.4) * 3.6 * u
        wob = 1.0 * u * k ** 0.5
        lines.append([(x, t + off + wob * math.sin(x / (70.0 * u) + k * 1.7)) for x, t in zip(xs, top)])
    c_hi, c_lo = st["bank_hi"], st["bank_lo"]
    d.polygon([(0, H)] + list(zip(xs, top)) + [(W, H)], fill=c_hi)
    for k, ln in enumerate(lines):
        v = (k + 1) / len(lines)
        c = tuple(int(c_hi[i] + (c_lo[i] - c_hi[i]) * v ** 0.7) for i in range(3))
        d.polygon([(0, H)] + ln + [(W, H)], fill=c)
    for ln in lines if st.get("bank_line") is not None else []:   # lite lines (c4): bank keeps fills only
        d.line(ln, fill=st["bank_line"], width=max(1, int(0.9 * ss)))
    d.line(list(zip(xs, top)), fill=st["bank_ridge"], width=max(1, int(1.3 * ss)))
    # the Merced: a sandy-banked ribbon widening toward the viewer's right, two ripple lines
    fx = np.linspace(-0.02, 1.02, 120)
    cy = np.array([river_y(f) for f in fx]) * H
    hw = (0.009 + 0.006 * fx) * H
    d.polygon(list(zip(fx * W, cy - hw - 2 * u)) + list(zip(fx[::-1] * W, (cy + hw + 2 * u)[::-1])), fill=st["river_bank"])
    d.polygon(list(zip(fx * W, cy - hw)) + list(zip(fx[::-1] * W, (cy + hw)[::-1])), fill=st["river"])
    for k in ((-0.35, 0.3) if st.get("bank_line") is not None else ()):   # lite lines (c4): no ripple lines
        d.line(list(zip(fx * W, cy + k * hw)), fill=st["river_line"], width=max(1, int(0.8 * ss)))
    return img


def face(img, sc, st, ss, terr, wat):
    """Half Dome's face: long dark water streaks down the steep granite (2-px stripes of uneven length, x quantized),
    and small conifer stands on the gentler ledges of the dome's flanks."""
    from PIL import Image as _I, ImageDraw
    W, H = img.size
    sl = np.nan_to_num(sc.slope, nan=0.0)
    h = np.nan_to_num(sc.h, nan=0.0)
    dist = np.nan_to_num(sc.dist, nan=1e9)
    near_dome = terr & (np.abs(dist - sc.d_s) < 1500)
    steep = terr & (np.abs(dist - sc.d_s) < 700) & (sl > 52) & (h > 1900)
    arr = np.asarray(img).astype(np.float32)
    rng = np.random.default_rng(31)
    q = max(3, int(5 * ss))
    ncol = W // q + 1
    on = rng.random(ncol) < 0.3
    on &= ~np.roll(on, 1)                              # never two neighbouring stripes (no comb)
    y_end = rng.uniform(0.25, 1.0, ncol)
    wcol = np.repeat(rng.uniform(0.35, 0.8, ncol), q)[:W]   # stripe width inside its cell
    cell = (np.arange(W) % q) / q
    cols = np.repeat(on, q)[:W] & (cell < wcol)
    yfrac = np.repeat(y_end, q)[:W]
    rows = np.arange(H)[:, None] / H
    top = np.where(steep.any(0), steep.argmax(0), H) / H
    reach = top[None, :] + yfrac[None, :] * 0.2
    m1 = steep & cols[None, :] & (rows < reach - 0.04)  # upper, darker part of each streak
    m2 = steep & cols[None, :] & (rows >= reach - 0.04) & (rows < reach)   # a lighter step at its foot
    k = np.array(st.get("streak", (0.84, 0.84, 0.88)), np.float32)
    if st.get("streaks", False):   # off: from Glacier Point the sheer face is edge-on, streaks came out as stray marks
        arr[m1] *= k
        arr[m2] *= (1 + k) / 2
    img = _I.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    # conifer stands on ledges: a dozen clustered stands on the gentler ground of the dome's flanks (never a sprinkle)
    d = ImageDraw.Draw(img)
    ledge = near_dome & (sl > 18) & (sl < 38) & (h > 1300) & (h < 2250)
    ys, xs = np.nonzero(ledge[::4, ::4])
    trees = []
    u = W / 1280.0                                    # frame-relative size (app and wallpaper alike)
    if len(ys):
        for ci in rng.choice(len(ys), size=min(14, len(ys)), replace=False):
            cx, cy = xs[ci] * 4, ys[ci] * 4
            for _ in range(int(rng.integers(10, 18))):
                x = int(cx + rng.normal(0, 12 * u))
                y = int(cy + rng.normal(0, 4 * u))
                if 0 <= x < W and 0 <= y < H and ledge[y, x]:
                    trees.append((y, x, (3.6 + 2.0 * rng.random()) * u))
    for y, x, s in sorted(trees):
        d.polygon([(x - s * 0.45, y), (x + s * 0.45, y), (x, y - s * 1.5)], fill=st["g_pine"])
    return img


def post(img, sc, st, ss, terr, wat):
    return bank(face(img, sc, st, ss, terr, wat), sc, st, ss, terr, wat)


NIGHT["snow_hyps"] = HYPS_DAY   # c5: judge snow on the day ramp (no lines or band steps on night snow)


def main():
    t0 = time.time()
    # Glacier Point (the data view, references/half-dome/ref-1): the sheer face in profile reads at once; the valley
    # floor below is raised into a meadow with the Merced (poster licence). VIEW=valley tries Sentinel Bridge (the
    # near valley walls then fill the title corner and the face is lost).
    if os.environ.get("VIEW", "gp") == "valley":
        C.F.PEAKS["half-dome"]["view"] = dict(name="Sentinel Bridge", lat=37.7437, lon=-119.5867, eye=2.0)
    fov = float(os.environ.get("FOV", "46"))
    sc = C.F.Scene("half-dome", fov=fov, exag=1.0, summit_x=0.6, summit_y=float(os.environ.get("SY", "0.24")),
                   dmax_km=30, d0=25.0)
    C.lift_eye(sc, float(os.environ.get("EYE", "0")))
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        C.render(sc, DAY, 2, (1280, 820), f"{C.OUT}/half-dome-h12.00-app.png", glyphs(), post)
        C.render(sc, NIGHT, 2, (1280, 820), f"{C.OUT}/half-dome-h21.00-app.png", glyphs(), post)
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.25
        sc.cast(3840, 2400)
        C.render(sc, DUSK, 1.5, (2560, 1600), f"{C.OUT}/wallpaper/half-dome.png", glyphs(), post)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
