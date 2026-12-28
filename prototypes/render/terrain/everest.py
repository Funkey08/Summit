"""Mount Everest from Kala Patthar as a screen-printed park poster.

The DEM summit is lifted to 8,849 m (Scene applies the same Lift as tools/mountains/build.py).
A flat sea of cloud fills the Khumbu below ~5,250 m (notes: cloud fills the valley from late morning,
ref-4); the near crest of Kala Patthar carries strings of sun-bleached prayer flags (ref-5, ref-6).

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python everest.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=0, forest_slope=0, grass_slope=0.0, grass_below=0,
    # spring: big faces ice and snow to the glacier, steep ribs and the summit pyramid swept dark
    snow=dict(line=5300, amp=60, wavelength_m=2500, slope_lo=33, slope_max=53, slope_m_per_deg=45,
              sun_az=180, aspect_m=100, seed=13),
    rock_above=(8250, 28),                         # the wind-swept black summit pyramid (notes, ref-3)
    haze_km=[2.5, 7.0, 14.0], mode=9, min_area=1400,
)
# noon/night: rock is one dark ink (snow carries the light, rock the pattern); the dusk wallpaper keeps
# rock light bands so the sun-lit summit pyramid glows
LAND_APP = dict(LAND, rock_above=(7950, 25),
                # cycle 4 (Victoria-Peak simplicity): faces are snow, rock only on near-vertical walls (no
                # curvature ribs: they came out as round patches) and the dark summit pyramid above ~7,950 m
                ribs=dict(line=5350, above=5000, slope_rib=90, slope_wall=60, conv=1e9, k=0.005, s_min=40, s_max=160),
                # cycle 5: compact wall patches still read as dark blobs; keep only long narrow rock (ribs,
                # wall strips, elongation >= 3) plus the summit pyramid
                rock_elong=4.0, shade_clean=dict(area=0.03, elong=3.0, lit_area=0.012), min_area=4000)
# cycle 6: the lead still saw rounded pale-blue shade patches on the snow. The noon sun now comes from the
# south-west at 48 degrees (early afternoon), so light and shade split along the real faces and ribs as long
# facets; compact shadow regions under 3% of the frame and compact white lit blobs under 1.2% take the mid
# tone; rock must be 4x longer than wide (the last dark blob on the lower face goes). (8 variants compared in
# scratch ev_var_c6.py; this is variant f.)
LAND_DUSK = dict(LAND_APP, rock_elong=3.0, shade_clean=dict(area=0.008, elong=3.0))   # wallpaper as cycle 5

DAY = dict(
    sun_az=235, sun_alt=48, tone_edges=[0.62, 0.88],
    sky=[(214, 222, 236), (190, 206, 232), (160, 184, 226), (128, 158, 216), (104, 134, 204),
         (82, 110, 190), (64, 88, 172), (50, 70, 156)],
    sky_pick=[1, 3, 5, 7],
    haze=(156, 172, 212), haze_amt=[0.0, 0.16, 0.32, 0.45], snow_haze=0.22,
    pal=dict(snow=[(150, 168, 214), (214, 224, 242), (250, 250, 246)],
             rock=[(52, 46, 62), (86, 74, 84), (128, 108, 104)]),
    cloud=[(250, 248, 242), (214, 220, 236), (184, 194, 222)],
    crest=(46, 40, 50), crest_lit=(84, 72, 78),
    flags=[(70, 118, 196), (238, 236, 226), (204, 72, 64), (76, 146, 104), (232, 192, 72)], string=(40, 36, 44),
    tent=(222, 110, 58), tent_door=(120, 52, 36),
)
# cycle 15 (blind review: terrain lost poster feel 2-7; lead: "Everest's big empty snow planes"): the mid and
# shade snow one clear step bluer and darker, so the faces read as separate planes of light, half-light and
# shadow (as a printed poster's three snow inks) instead of one near-white sheet
DAY = dict(DAY, pal=dict(DAY["pal"], snow=[(124, 144, 202), (186, 200, 236), (250, 250, 246)]))

NIGHT = dict(
    sun_az=250, sun_alt=35, tone_edges=[0.58, 0.86], moon_light=True,     # moon-side face lit
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=[(66, 74, 124), (56, 64, 116), (48, 56, 108), (40, 48, 98), (34, 40, 88), (28, 34, 78),
         (22, 28, 68), (18, 22, 58)],
    haze=(70, 76, 128), haze_amt=[0.0, 0.14, 0.28, 0.4], snow_haze=0.25,
    pal=dict(snow=[(96, 108, 170), (156, 168, 216), (214, 222, 246)],
             rock=[(22, 22, 46), (34, 32, 62), (50, 46, 82)]),
    moon=(250.0, 30.0, 10.0), moon_xy=(0.9, 0.12), moon_col=(248, 242, 216), moon_halo=(52, 58, 106),
    cloud=[(120, 128, 182), (92, 100, 158), (74, 82, 140)],
    crest=(14, 14, 30), crest_lit=(26, 26, 48),
    flags=[(44, 56, 98), (92, 96, 130), (84, 50, 76), (44, 66, 78), (96, 88, 84)], string=(12, 12, 26),
    tent=(248, 196, 110),
)

NIGHT = T.moonlit(NIGHT, pal=dict(snow=[(66, 72, 148), (136, 144, 210), (234, 238, 252)],
                                  rock=[(52, 54, 102), (96, 100, 158), (128, 132, 186)]),
                   moon_xy=(0.86, 0.12), glow_r=10.0, glow_amt=0.55, tone_edges=[0.56, 0.84],
                   # cycle 14: the moon-side light (from the frame's left, behind the range) left most snow in
                   # shade (flat mid-blue planes); the moon now hangs at right and lights the faces as the day's
                   # south-west sun does, so the snow faces are the night's lightest value
                   moon_light=False, sun_az=235, sun_alt=40)
# moon at the upper-left edge (the faces seen from Kala Patthar look south-west): the pyramid's moon-side face
# is lit, its far face dark, so the summit carries the night's sharpest terminator
# cycle 6: nights lost 2-5 in review as "close to a darkened day": lower tone edges so every moon-side face
# takes the pale moonlit snow ink; the night keeps its lit faces (no lit-blob clean-up)
LAND_NIGHT = dict(LAND_APP, shade_clean=dict(area=0.03, elong=3.0))
# cycle 14: the night is lit from the noon's direction, so it takes the noon's clean-up too (lit blobs -> mid)
LAND_NIGHT = dict(LAND_APP, shade_clean=dict(area=0.05, elong=3.0, lit_area=0.02, mid_area=0.02))
# cycle 4: house moonlit palette (blue-teal, warm tent); the rock inks are lifted so the summit pyramid's
# moon-side face reads against the night sky at 320 px

DUSK = dict(
    sun_az=285, sun_alt=4, tone_edges=[0.25, 0.55], shadow_below=7300, shadow_amp=220,
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(176, 150, 182), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.3,
    pal=dict(snow=[(78, 72, 124), (240, 184, 172), (255, 218, 190)],
             rock=[(40, 32, 58), (118, 72, 86), (170, 98, 90)]),
    cloud=[(250, 214, 196), (198, 166, 188), (150, 136, 176)],
    crest=(36, 28, 48), crest_lit=(64, 46, 66),
    flags=[(78, 102, 170), (232, 214, 210), (190, 82, 80), (84, 128, 112), (226, 178, 96)], string=(30, 24, 40),
    tent=(214, 112, 76), tent_door=(110, 50, 48),
)


def cloud_sea(img, sc, ss, style, top_m=5500.0):
    """Paint the sea of cloud: terrain below a gently undulating sheet height is hidden by cloud."""
    W, H = img.size
    h = np.nan_to_num(sc.h, nan=1e9)
    la, lo = np.nan_to_num(sc.lat), np.nan_to_num(sc.lon)
    k = 2 * math.pi / 0.012
    sheet = top_m + 45 * np.sin(lo * k + 0.4) + 35 * np.cos(la * k * 1.7 + 1.1)
    m = (h < sheet) & (np.nan_to_num(sc.dist, nan=0) > 600)
    print(f"    cloud sea covers {m.mean() * 100:.1f}% of the frame")
    # far cloud a cool step down, lit cloud tops nearest the sun-facing edge
    dist = np.nan_to_num(sc.dist, nan=0)
    lvl = np.where(dist > 6500, 2, np.where(dist > 3200, 1, 0)).astype(np.uint8)
    lab = np.where(m, 1 + lvl, 0).astype(np.uint8)
    lab = np.asarray(Image.fromarray(lab, "L").filter(ImageFilter.ModeFilter(7))).copy()
    lab = T.despeckle(lab, int(400 * ss * ss))
    arr = np.asarray(img).copy()
    for i, c in enumerate(style["cloud"]):
        arr[lab == 1 + i] = c
    return Image.fromarray(arr, "RGB")


def crest_and_flags(img, style, seed=5):
    """Dark broken crest of Kala Patthar along the bottom-left with strings of prayer flags."""
    W, H = img.size
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    # broken block crest along the whole bottom: high at the cairn (left), dipping, rising again at the
    # right to hide the near slope; blocks are wide, flat-faced and of uneven size (not a saw)
    pts = []
    x = -0.02
    prev = None
    while x < 1.03:
        w = rng.uniform(0.035, 0.09)
        base = float(np.interp(x, [0.0, 0.1, 0.35, 0.52, 0.6, 0.8, 1.0], [0.80, 0.83, 0.935, 0.935, 0.885, 0.815, 0.755]))
        y0 = prev if prev is not None and rng.random() < 0.7 else base - rng.uniform(0.0, 0.02)
        y1 = base - rng.uniform(0.0, 0.02)
        pk = min(y0, y1) - rng.uniform(0.004, 0.018)
        pts += [(x * W, y0 * H), ((x + w * rng.uniform(0.2, 0.6)) * W, pk * H), ((x + w) * W, y1 * H)]
        prev = y1
        x += w
    poly = [(-2, H + 2)] + pts + [(W + 2, H + 2)]
    dr.polygon(poly, fill=style["crest"])
    # lit facets on a few blocks (the sun-facing top-left planes)
    for i in range(0, len(pts) - 2, 3):
        if rng.random() < 0.45:
            continue
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        dr.polygon([(x0, y0), (x1, y1), (x1 + 0.004 * W, y1 + 0.03 * H), (x0 + 0.006 * W, y0 + 0.012 * H)],
                   fill=style["crest_lit"])
    # cairn on the high point (left) with a short pole
    cx, cy = 0.075 * W, 0.80 * H
    dr.polygon([(cx - 0.03 * W, cy + 0.02 * H), (cx - 0.012 * W, cy - 0.035 * H), (cx + 0.014 * W, cy - 0.032 * H),
                (cx + 0.032 * W, cy + 0.02 * H)], fill=style["crest"])
    px, ptop = cx + 0.002 * W, cy - 0.12 * H
    dr.line([(px, cy - 0.03 * H), (px, ptop)], fill=style["string"], width=max(2, int(W / 700)))
    # strings: catenaries from the pole down to the crest and off the bottom edge
    ends = [(0.42 * W, 0.885 * H), (0.62 * W, 1.02 * H), (0.30 * W, 0.98 * H)]
    fl = style["flags"]
    fw = W * 0.0085
    cxs = [p[0] for p in pts]
    cys = [p[1] for p in pts]
    for j, (ex, ey) in enumerate(ends):
        sx, sy = px, ptop + j * 0.012 * H
        if ey < H and style.get("flag_stake", True):
            # a string that ends on the crest is tied to a short stake set in a little stone pile on the
            # crest's surface (no string ending in mid-air)
            gy = float(np.interp(ex, cxs, cys)) + 0.006 * H
            stake_h = 0.05 * H
            dr.line([(ex, gy), (ex + 0.002 * W, gy - stake_h)], fill=style["string"], width=max(2, int(W / 900)))
            dr.polygon([(ex - 0.012 * W, gy + 0.004 * H), (ex - 0.006 * W, gy - 0.012 * H),
                        (ex + 0.004 * W, gy - 0.014 * H), (ex + 0.012 * W, gy + 0.004 * H)], fill=style["crest"])
            dr.polygon([(ex - 0.006 * W, gy - 0.012 * H), (ex + 0.004 * W, gy - 0.014 * H),
                        (ex + 0.002 * W, gy - 0.006 * H)], fill=style["crest_lit"])
            ex, ey = ex + 0.002 * W, gy - stake_h
        n = int(math.hypot(ex - sx, ey - sy) / (fw * 1.45))
        sag = 0.05 * H
        prev = None
        for i in range(n + 1):
            t = i / n
            x = sx + (ex - sx) * t
            y = sy + (ey - sy) * t + sag * 4 * t * (1 - t)
            if prev:
                dr.line([prev, (x, y)], fill=style["string"], width=max(1, int(W / 1400)))
            prev = (x, y)
            if 0 < i < n:
                c = fl[(i + j) % len(fl)]
                hgt = fw * rng.uniform(1.0, 1.25)
                sk = rng.uniform(-0.25, 0.35) * fw
                dr.polygon([(x - fw * 0.5, y), (x + fw * 0.5, y), (x + fw * 0.5 + sk, y + hgt),
                            (x - fw * 0.5 + sk, y + hgt)], fill=c)
    return img


def extras(style):
    def f(img, sc, lab, ss):
        img = cloud_sea(img, sc, ss, style)
        img = crest_and_flags(img, style)
        if style.get("tent"):
            # one lit tent standing on the crest's flat below the flags: the night's warm focal accent
            W, H = img.size
            dr = ImageDraw.Draw(img)
            tx, ty, tw, th = 0.70 * W, 0.975 * H, 0.03 * W, 0.034 * H
            # cycle 13: the tent stands on a flat of levelled stones (seated, not pasted) with two guy lines;
            # the same tent is in the noon and dusk images too (auditor: night-only tent)
            dr.polygon([(tx - tw * 0.85, ty + 0.006 * H), (tx - tw * 0.6, ty - 0.002 * H), (tx + tw * 0.62, ty - 0.003 * H),
                        (tx + tw * 0.9, ty + 0.007 * H)], fill=style["crest_lit"])
            for sgn in (-1, 1):
                dr.line([(tx + sgn * tw * 0.1, ty - th * 0.97), (tx + sgn * tw * 0.95, ty)], fill=style["string"],
                        width=max(1, int(W / 1600)))
            dr.polygon([(tx - tw / 2, ty), (tx - tw * 0.12, ty - th), (tx + tw * 0.12, ty - th * 0.97),
                        (tx + tw / 2, ty)], fill=style["tent"])
            dr.polygon([(tx - tw * 0.1, ty), (tx, ty - th * 0.62), (tx + tw * 0.1, ty)], fill=style.get("tent_door", (150, 96, 60)))
        return img
    return f


# ---- evening cycle 1: the colours of the place + motifs. Khumbu from Kala Patthar: brown/ochre moraine crest,
# warm grey-brown rock on the summit pyramid, deep Himalayan blue sky; a whitewashed chorten with a gilded
# spire where the prayer-flag strings are tied (every string tied to something), a stone lodge with a blue roof,
# yaks on the crest.
import motifs as M  # noqa: E402

DAY = dict(DAY,
           pal=dict(DAY["pal"], rock=[(66, 50, 54), (112, 86, 80), (160, 126, 102)]),
           crest=(92, 66, 46), crest_lit=(158, 118, 74),
           cult=dict(white=(246, 242, 232), shade=(196, 196, 206), gold=(222, 170, 60), red=(170, 52, 42),
                     wall=(148, 136, 122), wall_shade=(110, 100, 92), roof=(52, 104, 156), window=(40, 34, 36),
                     yak=(40, 30, 28), horn=(232, 224, 206)))
NIGHT = dict(NIGHT, crest=(30, 22, 40), crest_lit=(56, 42, 64),
             cult=dict(white=(184, 186, 232), shade=(110, 112, 170), gold=(176, 150, 120), red=(90, 46, 70),
                       wall=(54, 50, 82), wall_shade=(40, 38, 66), roof=(36, 46, 92), window=(255, 202, 128),
                       yak=(14, 12, 28), horn=(120, 120, 170)))
DUSK = dict(DUSK, crest=(70, 44, 52), crest_lit=(130, 80, 70),
            cult=dict(white=(250, 222, 210), shade=(176, 148, 172), gold=(236, 170, 90), red=(170, 60, 60),
                      wall=(132, 102, 110), wall_shade=(98, 76, 92), roof=(70, 90, 150), window=(40, 30, 40),
                      yak=(36, 24, 34), horn=(232, 206, 190)))

_base_extras = extras


def extras(style, *a, **k):
    base = _base_extras(style, *a, **k)

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        c = style["cult"]
        W, H = img.size
        # the chorten stands on the cairn's high point; its spire top is the flag pole's top (strings tied there)
        M.chorten(img, 0.077, 0.82, 0.185, c["white"], c["shade"], c["gold"], c["red"])
        # a second short string from the spire to the lodge's roof ridge at right of the chorten
        M.stone_lodge(img, 0.205, 0.885, 0.075, c["wall"], c["wall_shade"], c["roof"], c["window"])
        for x, fc in [(0.47, 1), (0.545, -1)]:
            M.yak(img, x, 0.952, 0.05, c["yak"], c["horn"], face=fc)
        return img
    return f


# evening cycle 2 (lead fault: "the left ~60% is one big flat white snow mass"): the south-west sun at 48 deg lit
# every face of the Lhotse-Nuptse wall alike. A lower sun from a little further south (213 / 36) with the tone
# edges raised one step splits the wall into its real faces: the summit pyramid's lit and shadow sides, lit upper
# snow faces with shadowed flutes, the lower Nuptse face in shade (variant j of 14 in scratch ev2/ev_var_eve2.py;
# lower rock-wall thresholds kept only 2-6 more slivers, and stronger blob clean-up turned the shade lens white)
DAY = dict(DAY, sun_az=213, sun_alt=36, tone_edges=[0.64, 0.9])
NIGHT = dict(NIGHT, sun_az=213, sun_alt=34, tone_edges=[0.6, 0.87])
# the night's mid-blob clean-up (mid_area) turned the lower Nuptse face's shade lens moonlit white: use the noon's
LAND_NIGHT = LAND_APP


# ---- evening cycle 3 (c21; auditor: "the night reads as a dimmed day, smallest noon/night difference of the set"):
# a designed moonlit night. Deep indigo shade and mid snow, only the moon-side upper faces keep the pale moonlit
# ink (tone edges raised, so the lit share drops), violet-black rock on the pyramid, more stars; the warm accents
# are the lodge windows, the tent and a butter-lamp glow at the chorten's foot (stepped warm rings, no blur).
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], snow=[(38, 40, 100), (84, 88, 166), (212, 216, 248)],
                             rock=[(30, 30, 72), (58, 58, 114), (100, 102, 162)]),
             tone_edges=[0.66, 0.9], n_stars=170, lamp=(255, 186, 104))
DUSK = dict(DUSK, lamp=(255, 196, 120))           # the lodge and chorten lamps already lit at dusk
_eve2_extras = extras


def extras(style, *a, **k):
    base = _eve2_extras(style, *a, **k)
    if "lamp" not in style:
        return base

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        W, H = img.size
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        lr, lg, lb = style["lamp"]
        for cx, cy, r0 in [(0.077, 0.815, 0.07), (0.205, 0.88, 0.05), (0.70, 0.96, 0.04)]:
            for i, f_ in enumerate((1.0, 0.7, 0.45)):      # three stepped rings
                r = r0 * f_ * H
                dr.ellipse([cx * W - r, cy * H - r * 0.5, cx * W + r, cy * H + r * 0.5],
                           fill=(lr, lg, lb, 16 + 8 * i))
        # the glow lies on the dark crest ground only (never a disc over the snow or the sky)
        dark = np.asarray(img.convert("L")) < 60
        a = np.asarray(ov)[..., 3] * dark
        ov.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        c = style["cult"]                                  # motifs redrawn over their glow
        M.chorten(img, 0.077, 0.82, 0.185, c["white"], c["shade"], c["gold"], c["red"])
        M.stone_lodge(img, 0.205, 0.885, 0.075, c["wall"], c["wall_shade"], c["roof"], c["window"])
        return img
    return f


# ---- night 12-28 cycle 4 (style keeper): motion for the layered look / loop GIF without changing the still: the
# prayer flags are marked by difference (tlib.motion.mark_diff: extras with the flags vs the same extras with every
# flag drawn as nothing, same rng draws so the geometry is identical; back + layer == the still). hour=None keeps
# the old path (wallpaper).
_c3_extras = extras


def extras(style, *a, hour=None, **k):
    full = _c3_extras(style, *a, **k)
    if hour is None:
        return full
    noflags = _c3_extras(dict(style, flags=[None] * len(style["flags"])), *a, **k)

    def f(img, sc, lab, ss):
        from tlib import motion
        A = full(img.copy(), sc, lab, ss)
        B = noflags(img.copy(), sc, lab, ss)
        mo = motion.Motion("everest", hour)
        return motion.mark_diff(mo, "prayer-flags", A, B, dict(kind="sway", period_s=3.6, amp_px=1),
                                depth="foreground")
    return f


def main():
    t0 = time.time()
    # cycle 14: tighter (fov 50 -> 37) with the summit left of centre, so the summit pyramid is bigger and Nuptse
    # at right is cut by the frame instead of being the biggest mass (lead review c13: "small dark hat")
    sc = T.Scene("everest", fov=37.0, exag=1.0, summit_x=0.42, summit_y=0.27, dmax_km=45, d0=25.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND_APP, (1280, 820), 2, f"{T.OUT}/everest-h12.00-app.png", extras(DAY, hour="h12.00"))
        T.render(sc, NIGHT, LAND_NIGHT, (1280, 820), 2, f"{T.OUT}/everest-h21.00-app.png",
                 extras(NIGHT, hour="h21.00"))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND_DUSK, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/everest.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
