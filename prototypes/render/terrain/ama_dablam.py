"""Ama Dablam from Tengboche as a screen-printed park poster.

references/ama-dablam/notes.md: one sharp hooked tooth, steeper on the right, two long ridges (the
"mother's arms"), the Dablam hanging glacier under the summit, fluted ice ribs and grey granite; the spurs
across the Imja gorge are dark fir forest below ~3,900 m, tawny grass and juniper scrub to ~4,500 m, then bare
rock and snow (autumn: the meadow tawny, not green).

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python ama_dablam.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=3950, forest_slope=38, grass_slope=4, grass_below=3950,
    grass_above=(3950, 4700, 38),                   # tawny grass / juniper scrub above the firs
    snow=dict(line=5000, amp=140, wavelength_m=1200, slope_lo=46, slope_max=70, slope_m_per_deg=25,
              sun_az=180, aspect_m=120, seed=21),
    haze_km=[3.0, 8.0, 16.0], mode=9, min_area=1400,
    flat_tone={2: 1, 3: 1},                         # fir forest and tawny scrub one calm ink per haze step
    # (a DEM-curvature rib rule was tried here: at 30 m the ribs come out as round patches, so the face
    # stays clean snow with rock only on the steepest walls)
)
# cycle 6 noon: light from the south-west at 45 degrees splits the face along its ridges; compact shade
# patches (< 3% of the frame) and compact white blobs (< 1.2%) take the mid tone, as on Everest. The Dablam
# shelf was tried again (narrower, flatter, softer serac wall; scratch ad_var_c6.py b/d/e/f): it still reads as
# a lens pasted on the face, so it stays off.
LAND_DAY = dict(LAND, shade_clean=dict(area=0.03, elong=3.0, lit_area=0.012))

DAY = dict(
    sun_az=225, sun_alt=45, tone_edges=[0.6, 0.86],     # cycle 6: was 200/50 (rounded shade patches on the face)
    sky=[(222, 228, 236), (200, 214, 232), (172, 196, 226), (146, 178, 220), (120, 158, 212),
         (98, 138, 200), (80, 118, 188), (64, 100, 176)],
    sky_pick=[1, 3, 5, 7],
    haze=(160, 178, 210), haze_amt=[0.0, 0.18, 0.34, 0.46], snow_haze=0.2,
    pal=dict(snow=[(150, 166, 210), (214, 224, 242), (250, 250, 246)],
             rock=[(70, 66, 82), (108, 98, 104), (150, 134, 126)],
             forest=[(34, 52, 50), (44, 66, 58), (62, 84, 66)],
             grass=[(84, 66, 52), (118, 92, 64), (150, 118, 78)]),
    bank=(70, 58, 44), tuft=(120, 98, 62),
)

NIGHT = dict(
    # designed night: the moon (upper left) lights the west-facing ridges; lodge windows at Tengboche below
    sun_az=200, sun_alt=30, tone_edges=[0.55, 0.85], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=[(70, 74, 126), (58, 62, 116), (48, 54, 106), (40, 46, 96), (34, 38, 86), (28, 32, 76),
         (22, 26, 66), (18, 22, 56)],
    haze=(70, 74, 126), haze_amt=[0.0, 0.14, 0.28, 0.4], snow_haze=0.25,
    pal=dict(snow=[(96, 106, 168), (158, 168, 216), (220, 226, 248)],
             rock=[(28, 28, 54), (44, 42, 74), (66, 62, 102)],
             forest=[(14, 18, 38), (20, 26, 48), (28, 34, 58)],
             grass=[(34, 32, 58), (46, 42, 70), (60, 54, 84)]),
    moon=(60.0, 25.0, 10.0), moon_xy=(0.14, 0.13), moon_col=(248, 242, 216), moon_halo=(54, 58, 106),
    bank=(16, 16, 32), tuft=(26, 24, 46),
    lights=dict(clusters=0, after=True, seed=12, colour=(255, 208, 136), glow=(60, 52, 80),
                groups=[(0.13, 0.912, 7, 0.03), (0.87, 0.85, 6, 0.024)]),
)

NIGHT = T.moonlit(NIGHT)                  # cycle 4: the house moonlit palette (blue-teal, warm windows)

DUSK = dict(
    # late sun from the west-south-west lights the face toward Tengboche: the tooth glows, the gorge is in shade
    sun_az=250, sun_alt=5, tone_edges=[0.25, 0.55], shadow_below=5400, shadow_amp=200,
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(176, 150, 182), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.3,
    pal=dict(snow=[(96, 90, 146), (244, 188, 172), (255, 222, 194)],
             rock=[(48, 40, 66), (124, 80, 92), (178, 108, 96)],
             forest=[(30, 30, 52), (40, 40, 62), (54, 52, 72)],
             grass=[(70, 58, 74), (96, 76, 84), (130, 100, 92)]),
    bank=(42, 34, 52), tuft=(66, 52, 70),
)


def dablam(img, sc, lab, ss, style):
    """The Dablam: a pale bulging ice shelf seated in the face under the summit (~6,330-6,500 m, just above
    Camp 3, notes + ref-1), with a shadowed serac wall along its lower edge. Drawn from the DEM's own
    contour band (so it sits in the face and follows the mountain's shape), not as a free-floating disc."""
    import numpy as np
    from PIL import Image as _I
    from scipy import ndimage as ndi
    h = np.nan_to_num(sc.h, nan=-1.0)
    d = np.nan_to_num(sc.dist, nan=1e9)
    H, W = h.shape
    near = np.abs(d - sc.d_s) < 2500
    snowlab = (lab >= 1) & (lab <= 12)                     # material 0 (snow) labels
    band0 = near & (h > 6300) & (h < 6500) & snowlab
    ys, xs = np.nonzero(band0)
    if not len(xs):
        return img
    # a lens on the face, inset from both ridges: centred on the tooth at the band's row, half-width ~0.34 of
    # the tooth's width there; thick (bulging apron) in the middle, tapering to nothing at both ends
    yr = int(np.median(ys))
    terr_row = lab[yr] < 200
    xc0 = int(np.median(xs))
    L = xc0
    while L > 0 and terr_row[L - 1]:
        L -= 1
    R = xc0
    while R < W - 1 and terr_row[R + 1]:
        R += 1
    xc, a = 0.5 * (L + R) - 0.03 * (R - L), style.get("dablam_w", 0.47) * (R - L)
    X = np.arange(W)[None, :]
    u = np.clip(np.abs(X - xc) / a, 0, 1.5)
    w2 = 1 - np.minimum(u, 1) ** 2
    # the apron bulges DOWN in the middle (a hanging shelf across the face): a thin lit ice lip over a deep
    # shaded serac wall; the face above keeps its own tone, so the shelf has no top outline
    bot = style.get("dablam_bot", 6430) - style.get("dablam_sag", 70) * w2
    band = near & snowlab & (u < 1) & (h > bot - 10 - 60 * w2) & (h < bot + 8 + 22 * w2)
    comp, n = ndi.label(band)
    if n > 1:
        sizes = ndi.sum(band, comp, range(1, n + 1))
        band = comp == (1 + int(np.argmax(sizes)))
    band = ndi.binary_closing(band, iterations=int(3 * ss)) & (lab < 200)
    cliff = band & (h < bot)
    arr = np.asarray(img).copy()
    sn = style["pal"]["snow"]
    rk = style["pal"]["rock"]
    arr[band & ~cliff] = sn[2]
    arr[cliff] = style.get("ice_cliff", tuple(int(0.6 * p + 0.4 * q) for p, q in zip(sn[0], rk[1])))
    return _I.fromarray(arr, "RGB")


def extras(style):
    def f(img, sc, lab, ss):
        if style.get("dablam"):                         # cycle 5 try: reads as a pasted crescent, off by default
            img = dablam(img, sc, lab, ss, style)
        # the Tengboche meadow's edge: a tawny bank with tufts along the bottom (grounds the frame)
        return T.shore_bank(img, style["bank"], 0.965, seed=21, tuft_color=style["tuft"])
    return f


def main():
    t0 = time.time()
    T.PEAKS["ama-dablam"]["lift_sigma"] = 45.0      # a narrower summit lift keeps the tooth sharp (30 m DEM smears it)
    sc = T.Scene("ama-dablam", fov=30.0, exag=1.0, summit_x=0.60, summit_y=0.22, dmax_km=40, d0=60.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND_DAY, (1280, 820), 2, f"{T.OUT}/ama-dablam-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/ama-dablam-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/ama-dablam.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
