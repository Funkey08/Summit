"""Half Dome from Glacier Point as a screen-printed park poster.

references/half-dome/notes.md: the dome cut in half, its sheer north-west face seen almost edge-on as a
straight left side, a broad rounded crown and a long convex shoulder falling right; pale grey granite with
dark water streaks, warm cream/apricot in low sun; Tenaya Canyon's dark conifer floor 1,000 m below; Clouds
Rest's pale ridge behind on the left, the High Sierra beyond (ref-1, ref-2, ref-4). Summer: no snow on the dome.

Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python half_dome.py [app] [wall]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=2450, forest_slope=36, grass_slope=0, grass_below=0,   # conifers on the benches, granite above
    haze_km=[3.0, 7.0, 16.0], mode=15, min_area=14000,
    flat_tone={2: 1},                                # the forest one calm ink per haze step
)
# cycle 6: the canyon walls read as a grey/green patchwork: compact light and shade regions on the granite take
# the mid tone (long ledges and faces keep theirs) and regions under 30,000 px at 2x merge into neighbours
# (scratch hd_var_c6.py, variant c)
LAND_CALM = dict(LAND, min_area=30000, shade_clean=dict(area=0.03, elong=3.0, lit_area=0.02, mats=[T.ROCK]))
# cycle 7 (lead review: "blotchy dark-green map shapes ... ragged patches; reads like a traced map"): the forest
# as a few large stands (box vote over 6% of the width, holes filled, stands under 1% of the frame dropped) and
# the granite light/shade as a box vote over 4% of the width, so walls read as 2-3 clean faces (scratch
# hd_var_c7.py, variant b)
LAND_CALM = dict(LAND_CALM, forest_smooth=dict(k=0.06, thr=0.42, min_area=0.01),
                 tone_smooth=dict(k=0.04, mats=[T.ROCK]))
# dusk: a wide vote merged the lit north-west face into the lit walls below it (one apricot mass); a narrow
# vote keeps the dome's face apart
LAND_DUSK = dict(LAND_CALM, tone_smooth=dict(k=0.012, mats=[T.ROCK]))

DAY = dict(
    sun_az=200, sun_alt=62, tone_edges=[0.55, 0.85],       # summer noon: the NW face in its own shadow
    sky=[(226, 232, 236), (204, 220, 234), (176, 204, 230), (150, 186, 226), (124, 166, 218),
         (102, 146, 208), (84, 128, 198), (70, 112, 188)],
    sky_grad=[(222, 230, 234), (170, 200, 228), (104, 150, 210), (66, 108, 186)], sky_stops=[0, 0.12, 0.45, 1],
    haze=(176, 196, 218), haze_amt=[0.0, 0.2, 0.36, 0.5], snow_haze=0.2,
    near=[(56, 66, 70), (90, 98, 102)],
    pal=dict(rock=[(112, 118, 136), (172, 172, 174), (222, 220, 212)],
             forest=[(36, 56, 54), (46, 68, 60), (62, 84, 68)],
             grass=[(36, 56, 54), (46, 68, 60), (62, 84, 68)]),
)

NIGHT = dict(
    sun_az=200, sun_alt=35, tone_edges=[0.5, 0.82], moon_light=True,
    stars=True, star=(250, 246, 226), n_stars=80,
    sky=DAY["sky"], haze=(56, 80, 104), haze_amt=[0.0, 0.18, 0.32, 0.46], snow_haze=0.25,
    near=[(10, 16, 24), (28, 38, 50)],
    pal=dict(rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(150.0, 20.0, 10.0), moon_xy=(0.86, 0.14),
)
# moonlit granite: the moon over the west rim lights the sheer north-west face pale (the face reads as the
# night's brightest plane), the shoulder and canyon stay deep blue
NIGHT = T.moonlit(NIGHT, pal=dict(rock=[(42, 44, 92), (88, 92, 152), (172, 176, 220)],
                                  forest=[(12, 14, 38), (18, 20, 48), (24, 28, 58)],
                                  grass=[(12, 14, 38), (18, 20, 48), (24, 28, 58)]),
                  tone_edges=[0.38, 0.66])

DUSK = dict(
    # summer sunset from Glacier Point: the low sun from the west lights the north-west face apricot (the
    # famous evening glow), Tenaya Canyon already in shadow
    sun_az=292, sun_alt=6, tone_edges=[0.3, 0.6], shadow_below=2250, shadow_amp=40, shadow_tilt=-400,
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.16, 0.3, 0.42], snow_haze=0.3,
    near=[(44, 38, 64), (82, 62, 90)],
    pal=dict(rock=[(86, 70, 104), (176, 118, 116), (244, 170, 124)],
             forest=[(40, 38, 64), (48, 46, 72), (60, 54, 80)],
             grass=[(40, 38, 64), (48, 46, 72), (60, 54, 80)]),
)


def near_ground(style, dmax=1400.0):
    """Glacier Point's own granite and the canyon rim under it as ONE dark ink (two values: lit rim, body),
    so the foreground frames the dome instead of competing with it (far light, near dark)."""
    def f(img, sc, lab, ss):
        import numpy as np
        from PIL import Image as _I
        from scipy import ndimage as ndi
        d = np.nan_to_num(sc.dist, nan=1e12)
        terr = lab < 200
        near = (d < dmax) & terr
        k = int(13 * ss)                                   # smooth the outline (edge-safe: mode nearest)
        near = (ndi.uniform_filter(near.astype(np.float32), k, mode="nearest") > 0.5) & terr
        arr = np.asarray(img).copy()
        arr[near] = style["near"][0]
        return _I.fromarray(arr, "RGB")
    return f


# cycle 8 (lead review c7: "reads as a traced map: ragged grey blotches with dark green islands, no clear dome"):
# repaint the land as a poster in planes. The dome keeps its DEM light (lit crown, shadowed face); every other
# granite wall becomes ONE of two calm inks (lit / shade, voted over a wide box); the far High Sierra one hazy
# plane; the forest ONE dark band along the bottom with a crisp edge of conifer tips.
RECOMP = dict(dome_r=1500.0, dome_h=1750.0, far_dd=2500.0, k_mid=0.07, k_far=0.10,
              mid_haze=0.18, far_haze=0.5, forest_h=2000.0, band_min=0.62, band_k=0.10,
              band_lo=0.80, band_hi=0.90, k_dome=0.03, dome_haze=0.1,
              tip_w=0.006, tip_h=0.02, seed=4)
RECOMP_P = {"day": {},
            # dusk (c8): only the dome glows; walls and the Sierra one rose ink each, no pale lens on the wall
            "dusk": dict(mid_flat=True, far_flat=True),
            # night (c8): the moonlit north-west face is the one pale plane; walls and the High Sierra one ink each
            "night": dict(k_mid=0.12, k_dome=0.04, mid_flat=True, far_flat=True, dome_two=2)}
# cycle 9: the dome's planes with straight edges (offsets from the summit in app px; see recompose `geom`);
# tones = (face, crown, shoulder) as indices into the rock inks (0 shade, 1 mid, 2 lit)
GEOM = dict(face_l=((-154, 149), (-104, 484)), face_r=((66, 2), (91, 484)), crown=((111, 129), (356, 324)))
RECOMP_P["day"] = dict(RECOMP_P["day"], geom=dict(GEOM, tones=(0, 2, 1)))
RECOMP_P["night"] = dict(RECOMP_P["night"], geom=dict(GEOM, tones=(2, 1, 1)))
RECOMP_P["dusk"] = dict(RECOMP_P["dusk"], geom=dict(GEOM, tones=(2, 1, 1)))
# cycle 10: bowed face edge, sagging crown arc, a second value low on the face and water streaks
ORGANIC = dict(bow=16, sag=46, step=360, step_t=0.3, streaks=(-100, -62, -24, 12, 44), streak_t=0.4)
for _k in ("day", "night", "dusk"):
    RECOMP_P[_k]["geom"] = dict(RECOMP_P[_k]["geom"], organic=ORGANIC)
# cycle 15 (lead c14: "one flat lavender wall, little value structure"): the canyon walls drop to a deep indigo
# and the High Sierra to a mid violet one step under the dome's shoulder, so the moonlit face is the one pale
# plane, the shoulder a lit second value, and the valley sinks into the dark forest band
RECOMP_P["night"]["inks"] = {"mid": ((30, 30, 70), (30, 30, 70)), "far": ((54, 54, 108), (54, 54, 108))}


def _mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def recompose(style, P=None):
    P = dict(RECOMP, **(P or {}))

    def f(img, sc, lab, ss):
        import math
        import numpy as np
        from PIL import Image as _I
        from scipy import ndimage as ndi
        H, W = lab.shape
        arr = np.asarray(img).astype(np.float32)
        terr = lab < T.WATER_L
        li = lab.astype(np.int32) - 1
        tone = np.where(terr, (li // T.NH) % 3, 0)
        d = np.nan_to_num(sc.dist, nan=1e12)
        h = np.nan_to_num(sc.h, nan=0.0)
        la, lo = np.nan_to_num(sc.lat), np.nan_to_num(sc.lon)
        lat0, lon0 = sc.cfg["lat"], sc.cfg["lon"]
        r = np.hypot((la - lat0) * 111195.0, (lo - lon0) * 111195.0 * math.cos(math.radians(lat0)))
        k1 = max(3, int(0.012 * W))
        dome = terr & (r < P["dome_r"]) & (h > P["dome_h"])
        dome = (ndi.uniform_filter(dome.astype(np.float32), k1, mode="nearest") > 0.5) & terr
        far = terr & (d > sc.d_s + P["far_dd"]) & ~dome
        mid = terr & ~far & ~dome
        rock, hz = style["pal"]["rock"], style["haze"]
        inks = {
            "mid": (_mix(_mix(rock[0], rock[1], 0.5), hz, P["mid_haze"]), _mix(rock[2], hz, P["mid_haze"])),
            "far": (_mix(rock[1], hz, P["far_haze"]), _mix(rock[2], hz, P["far_haze"])),
        }
        inks.update(P.get("inks", {}))                   # cycle 15: per-time ink overrides (night walls)
        for name, sel, k in (("mid", mid, P["k_mid"]), ("far", far, P["k_far"])):
            kk = max(3, int(k * W))
            lit = ndi.uniform_filter(((tone == 2) & sel).astype(np.float32), kk, mode="nearest")
            sh = ndi.uniform_filter(((tone < 2) & sel).astype(np.float32), kk, mode="nearest")
            is_lit = (lit > sh) & (not P.get(name + "_flat", False))
            arr[sel & ~is_lit] = inks[name][0]
            arr[sel & is_lit] = inks[name][1]
        # forest band: per column the top of the low forested ground (below band_min*H), smoothed wide
        low = terr & (h < P["forest_h"]) & ~dome
        rows = np.arange(H)[:, None]
        low &= rows > P["band_min"] * H
        anyc = low.any(axis=0)
        top = np.where(anyc, np.argmax(low, axis=0), H).astype(np.float32)
        top = ndi.median_filter(top, size=max(3, int(0.03 * W)), mode="nearest")
        top = np.clip(top, P["band_lo"] * H, P["band_hi"] * H)  # always a band, never a wall of trees
        top = ndi.uniform_filter1d(top, max(3, int(P["band_k"] * W)), mode="nearest")
        # the dome: its own light/shade/mid voted over k_dome (no small patches), granite inks; the forested
        # shoulder reads as granite too (a sage lens on the flank read as a pasted blob, c8 draft)
        kk = max(3, int(P["k_dome"] * W))
        votes = np.stack([ndi.uniform_filter(((tone == v) & dome).astype(np.float32), kk, mode="nearest")
                          for v in range(3)])
        dt = np.argmax(votes, axis=0)
        if P.get("dome_two"):                             # night: the moonlit face against ONE dark dome ink
            dt = np.where(dt == 2, 2, P["dome_two"] - 1)
        for v in range(3):
            arr[dome & (dt == v)] = _mix(rock[v], hz, P["dome_haze"])
        g = P.get("geom")
        if g:
            # cycle 9 (lead review c8: "the face shade is a curving S-shaped blob that reads like a ghost"): the
            # dome as three planes with straight edges anchored on the summit (app-px offsets x W/1280): the sheer
            # north-west face (a near-vertical strip from the crest break down to the forest), the rounded crown
            # (above a diagonal), the lower shoulder. Tone per plane is per time of day (noon: face in shade).
            u = W / 1280.0
            sx, sy = sc.summit_x * W, sc.summit_y * H
            yy = np.arange(H, dtype=np.float32)[:, None]
            xx = np.arange(W, dtype=np.float32)[None, :]

            def line(p, q):                                # x on the line through two summit offsets, per row
                (x0, y0), (x1, y1) = p, q
                return sx + u * x0 + (yy - (sy + u * y0)) * (x1 - x0) / (y1 - y0)

            right = line(*g["face_r"])
            left = line(*g["face_l"])
            (ax0, ay0), (ax1, ay1) = g["crown"]
            crown_y = sy + u * ay0 + (xx - (sx + u * ax0)) * (ay1 - ay0) / (ax1 - ax0)
            org = g.get("organic")
            if org:
                # cycle 10 (lead c9: "the vertical seam and pale flat slab look geometric"): the face's right
                # edge bows out like the dome's rounded corner (ref-1), and the crown's lower edge sags in a
                # convex arc instead of a ruler diagonal
                (fx0, fy0), (fx1, fy1) = g["face_r"]
                t = np.clip((yy - (sy + u * fy0)) / (u * (fy1 - fy0)), 0, 1)
                right = right + u * org["bow"] * np.sin(np.pi * t)
                s = np.clip((xx - (sx + u * ax0)) / (u * (ax1 - ax0)), 0, 1.5)   # past the end the arc
                # turns up, rounding off the crown's lower-right tip
                crown_y = crown_y + u * org["sag"] * np.sin(np.pi * s)
            near_dome = terr & ~far & (yy > sy - 4 * u)
            face = near_dome & (xx > left) & (xx < right)
            back = dome & ~face & (xx >= right)
            crown = back & (yy < crown_y) & (xx < sx + u * (520 if org else 380))
            t_face, t_crown, t_low = g["tones"]
            arr[face] = _mix(rock[t_face], hz, P["dome_haze"])
            arr[crown] = _mix(rock[t_crown], hz, P["dome_haze"])
            arr[back & ~crown] = _mix(rock[t_low], hz, P["dome_haze"])
            if org:
                # the face as two values: the light falls off down the wall (a slanting step two-thirds down,
                # toward the next ink) and a few tapering dark water streaks hang from the rim (ref-2, ref-4)
                fc = np.array(_mix(rock[t_face], hz, P["dome_haze"]), np.float32)
                nb = 1 if t_face == 2 else 0
                dk = np.array(_mix(rock[nb], hz, P["dome_haze"]), np.float32) if t_face else fc * 0.8
                low_y = sy + u * (org["step"] + 0.18 * (xx - sx) / u + 8 * np.sin((xx - sx) / u / 40.0 + 0.6))
                arr[face & (yy > low_y)] = fc * (1 - org["step_t"]) + dk * org["step_t"]
                srng = np.random.default_rng(7)
                for fx in org["streaks"]:
                    w = u * srng.uniform(5.0, 11.0)
                    y0 = sy - u * 30                       # streaks run out of the rim (cut by the face's top)
                    ln = u * srng.uniform(220, 400)
                    ph = srng.uniform(0, 6.3)
                    cx = sx + u * fx + (yy - y0) * 0.05 + u * 4 * np.sin((yy - y0) / u / 37.0 + ph)
                    tt = np.clip((yy - y0) / ln, 0, 1)
                    half = w * (1 - tt) ** 0.6 * (0.75 + 0.25 * np.sin((yy - y0) / u / 19.0 + ph * 2))
                    cov = np.clip(half - np.abs(xx - cx) + 0.5, 0, 1) * ((yy >= y0) & (tt < 1))
                    cov = (cov * face)[..., None]
                    arr[:] = arr * (1 - cov * org["streak_t"]) + dk * cov * org["streak_t"]
            # whatever dome is left of the face strip joins the canyon walls' shade ink
            arr[dome & ~face & (xx <= left)] = inks["mid"][0]
        # conifer tips along the crown edge (seeded, varied width and height)
        rng = np.random.default_rng(P["seed"])
        crown = np.zeros(W, np.float32)
        x = 0.0
        xs = np.arange(W, dtype=np.float32)
        while x < W + 20:
            w = P["tip_w"] * W * rng.uniform(0.7, 1.3)
            a = P["tip_h"] * H * rng.uniform(0.45, 1.0)
            crown = np.maximum(crown, a * np.clip(1 - np.abs(xs - x) / w, 0, 1))
            x += w * rng.uniform(0.9, 1.5)
        edge = top - crown
        band = (rows >= edge[None, :]) & (rows < H)
        band &= ~np.isnan(sc.dist) | (rows > top[None, :])
        arr[band] = style["pal"]["forest"][0]
        # 2x2 supersample edge smoothing for the tips: blend one row of coverage
        frac = edge - np.floor(edge)
        ye = np.clip(np.floor(edge).astype(int), 0, H - 1)
        cols = np.arange(W)
        ok = top < H
        fc = np.array(style["pal"]["forest"][0], np.float32)
        arr[ye[ok], cols[ok]] = arr[ye[ok], cols[ok]] * frac[ok, None] + fc * (1 - frac[ok, None])
        return _I.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
    return f


def chain(*fs):
    def f(img, sc, lab, ss):
        for g in fs:
            img = g(img, sc, lab, ss)
        return img
    return f


# ---- evening cycle 1: the colours of the place: warm Sierra granite (grey with a gold cast), deep green
# Jeffrey/ponderosa pine forest (the night and dusk keep their palettes)
DAY = dict(DAY,
           pal=dict(DAY["pal"], rock=[(108, 106, 118), (184, 172, 156), (236, 224, 198)],
                    forest=[(26, 64, 48), (38, 82, 54), (62, 104, 60)],
                    grass=[(26, 64, 48), (38, 82, 54), (62, 104, 60)]),
           near=[(60, 62, 56), (104, 98, 86)])

import motifs as M  # noqa: E402
import numpy as np  # noqa: E402

_base_ng = near_ground


def near_ground(style):
    """Noon: tall Sierra conifers on the Glacier Point lip at left framing the dome (flat stepped cones)."""
    base = _base_ng(style)
    if style is not DAY:
        return base

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        # tall incense-cedar / red-fir cones on the lip (stepped flat-print conifers)
        for x, h, w in [(0.035, 0.52, 0.30), (0.115, 0.40, 0.32), (0.175, 0.30, 0.34)]:
            M.conifer(img, x, 1.01, h, (22, 52, 38), (48, 86, 54), w=w)
        return img
    return f


# ---- evening cycle 2: the night and the dusk wallpaper get the same Sierra conifers framing the left edge as the
# noon (in each time's own inks), so all three read as Yosemite from Glacier Point, not a bare granite study.
CONIFER_INK = dict(night=((10, 16, 30), (22, 34, 52)), dusk=((44, 36, 54), (78, 62, 72)))
_eve1_ng = near_ground


def near_ground(style):
    base = _eve1_ng(style)
    if style is DAY:
        return base
    dark, lit = CONIFER_INK["night"] if style.get("stars") else CONIFER_INK["dusk"]

    def f(img, sc, lab, ss):
        img = base(img, sc, lab, ss)
        for x, h, w in [(0.035, 0.52, 0.30), (0.115, 0.40, 0.32), (0.175, 0.30, 0.34)]:
            M.conifer(img, x, 1.01, h, dark, lit, w=w)
        return img
    return f


def main():
    t0 = time.time()
    # cycle 8: fov 36 -> 28, summit 0.60/0.27 -> 0.62/0.30: the dome larger, centred-right, open sky above
    sc = T.Scene("half-dome", fov=28.0, exag=1.0, summit_x=0.62, summit_y=0.30, dmax_km=40, d0=30.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND_CALM, (1280, 820), 2, f"{T.OUT}/half-dome-h12.00-app.png",
                 chain(recompose(DAY, RECOMP_P["day"]), near_ground(DAY)))
        T.render(sc, NIGHT, LAND_CALM, (1280, 820), 2, f"{T.OUT}/half-dome-h21.00-app.png",
                 chain(recompose(NIGHT, RECOMP_P["night"]), near_ground(NIGHT)))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND_DUSK, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/half-dome.png",
                 chain(recompose(DUSK, RECOMP_P["dusk"]), near_ground(DUSK)))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
