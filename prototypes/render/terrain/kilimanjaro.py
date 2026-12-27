"""Kilimanjaro (Kibo) from Moshi as a screen-printed park poster.

Telephoto framing (fov 26 deg, as ref-1 / ref-6), vertical exaggeration 1.1x.
Run: nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python kilimanjaro.py [app] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402

LAND = dict(
    treeline=2900, forest_slope=40, grass_slope=2.0, grass_below=1300,
    grass_above=(2900, 4300, 30),                  # heath and moorland above the forest
    snow=dict(line=5150, amp=160, wavelength_m=900, slope_lo=26, slope_max=46, slope_m_per_deg=25, seed=9),
    haze_km=[6.0, 16.0, 26.0], mode=9,
)

SKY_EDGES = [1.0, 2.6, 4.6, 6.8, 9.0, 11.2, 13.4]

DAY = dict(
    sun_az=165, sun_alt=68, tone_edges=[0.75, 0.93],
    sky_edges=SKY_EDGES,
    sky=[(246, 230, 196), (238, 228, 204), (216, 224, 216), (188, 214, 222), (160, 198, 220),
         (134, 180, 214), (112, 162, 206), (94, 144, 196)],
    haze=(168, 184, 204), haze_amt=[0.0, 0.25, 0.44, 0.55], snow_haze=0.15,
    pal=dict(snow=[(186, 198, 224), (236, 240, 246), (254, 252, 246)],
             rock=[(92, 82, 104), (128, 104, 112), (166, 134, 124)],
             forest=[(30, 58, 52), (42, 74, 58), (64, 96, 64)],
             # cycle 13 (auditor: "muddy khaki slopes clash"; ref-1: hazy blue-green at distance): cooler moorland
             grass=[(92, 108, 96), (118, 132, 112), (146, 156, 124)]),
    cloud=[(252, 248, 238), (222, 226, 232)],
    bank=(28, 40, 34), tree=(20, 28, 24), field=[(176, 158, 96), (110, 112, 72), (78, 86, 60)],
)

NIGHT = dict(
    sun_az=160, sun_alt=35, tone_edges=[0.62, 0.9], moon_light=True,     # moon-side face lit
    sky_edges=SKY_EDGES,
    sky=[(92, 86, 140), (78, 74, 130), (64, 62, 118), (52, 50, 104), (42, 42, 90), (34, 34, 78),
         (26, 28, 66), (20, 22, 56)],
    haze=(80, 78, 132), haze_amt=[0.0, 0.16, 0.32, 0.42], snow_haze=0.2,
    pal=dict(snow=[(124, 132, 188), (178, 184, 224), (228, 232, 250)],
             rock=[(36, 32, 68), (50, 44, 84), (66, 58, 104)],
             forest=[(18, 24, 48), (24, 32, 58), (32, 42, 70)],
             grass=[(30, 32, 60), (38, 40, 70), (48, 50, 82)]),
    cloud=[(120, 120, 172), (92, 92, 148)],
    stars=True, star=(250, 246, 226),
    moon=(352.5, 13.0, 11.0), moon_xy=(0.885, 0.15), moon_col=(248, 242, 216), moon_halo=(60, 58, 112),
    bank=(14, 16, 36), tree=(10, 12, 28), field=[(44, 44, 80), (30, 32, 60), (24, 26, 50)],
    lights=dict(clusters=0, after=True, seed=9,
                groups=[(0.27, 0.878, 8, 0.03), (0.60, 0.868, 6, 0.025), (0.655, 0.884, 4, 0.014)],
                colour=(255, 206, 130), glow=(48, 48, 86)),          # farm villages on the plain
)

NIGHT = T.moonlit(NIGHT, cloud=[(150, 152, 206), (108, 110, 172)])  # cycle 4: house moonlit palette; clouds
# stay below the moonlit snow in value so Kibo is the lightest thing
# cycle 15 (lead c14: "the belt reads as flat lavender strips"): a wider value step inside the belt, moonlit
# crescents on the billow tops a little under Kibo's lit snow, the body a deep shaded indigo, so the lobes read
# as round volumes lit from the moon's side rather than a flat lavender band
NIGHT = dict(NIGHT, cloud=[(178, 180, 228), (66, 68, 128)])

DAWN = dict(
    sun_az=100, sun_alt=7, tone_edges=[0.3, 0.6], shadow_below=4600,
    sky_edges=SKY_EDGES,
    sky=[(252, 214, 160), (250, 198, 150), (240, 182, 150), (218, 168, 160), (186, 156, 172),
         (150, 142, 176), (120, 126, 172), (96, 110, 164)],
    haze=(200, 160, 170), haze_amt=[0.0, 0.22, 0.4, 0.5], snow_haze=0.15,
    pal=dict(snow=[(162, 150, 198), (246, 204, 196), (255, 234, 214)],
             rock=[(78, 60, 96), (146, 88, 100), (196, 118, 108)],
             forest=[(34, 36, 62), (46, 46, 70), (66, 62, 80)],
             grass=[(70, 58, 82), (100, 80, 92), (134, 104, 100)]),
    cloud=[(252, 226, 206), (220, 180, 186)],
    bank=(40, 30, 48), tree=(26, 20, 36), field=[(132, 92, 98), (86, 62, 80), (66, 48, 68)],
)


def acacia(dr, x, base, s, col):
    """Umbrella thorn: thin forked trunk and a flat, wide, layered crown."""
    th = s * 0.06
    top = base - s * 0.62
    dr.polygon([(x - th, base), (x + th, base), (x + th * 0.6, top), (x - th * 0.6, top)], fill=col)
    for dx in (-0.22, 0.26):
        dr.line([(x, base - s * 0.35), (x + dx * s, top - s * 0.02)], fill=col, width=max(1, int(th * 1.1)))
    w = s * 0.75
    dr.ellipse([x - w, top - s * 0.14, x + w, top + s * 0.06], fill=col)
    dr.ellipse([x - w * 0.7, top - s * 0.24, x + w * 0.6, top - s * 0.04], fill=col)


BELT = dict(gaps=((0.27, 0.02), (0.83, 0.015)), taper=0.05, wander=0.3, thin=0.75,
            seat=0.22,   # seat: share of the bank hidden by the nearer ridge (cycle 10-11: 0.5, only bright tops showed)
            # cycle 13 (auditor: "a row of white loaves sitting on the forest ridge"; ref-1): the belt lies on the
            # mountain's own flank at the forest's upper edge, in front of the slope, with the dark forest slope
            # showing BELOW it; no nearer ridge (feet False); a ragged underside; one long band with two breaks
            # (cycle 12: four gaps, thin 0.8, taper 0.04)
            alt=(2900.0, 3500.0), dist=22000.0, feet=False, rag=0.18, lift_cap=0.5, smooth=0.01, envelope=0.4, body=0.3)
FRAME = dict(fov=26.0, summit_x=0.52)    # cycle 13: the east shoulder descends inside the frame (was 22 / 0.60)


def extras(style, cloud_seed=4):
    def f(img, sc, lab, ss):
        W, H = img.size
        dr = ImageDraw.Draw(img)
        # cloud belt at its real altitude (about 2,700-3,700 m) on the forest band, ~20 km out
        from geo import elevation_angle
        y_lo = sc.hy - float(elevation_angle(BELT["alt"][0], BELT["dist"], sc.h0)) * sc.ppy
        y_hi = sc.hy - float(elevation_angle(BELT["alt"][1], BELT["dist"], sc.h0)) * sc.ppy
        rng = np.random.default_rng(cloud_seed)
        band = y_lo - y_hi
        shade, light = style["cloud"][1], style["cloud"][0]
        # an IRREGULAR belt: clusters of puffs of very different sizes, gaps of open forest between them,
        # the belt's centre wandering up and down; each cluster is one flat-bottomed shaded mass with
        # lit tops (shaded underside first, lit tops offset upward), as in ref-1 / ref-6
        clusters = []
        x = -0.08 * W
        while x < W * 1.08:
            cw = W * rng.choice([rng.uniform(0.05, 0.09), rng.uniform(0.12, 0.22), rng.uniform(0.25, 0.34)],
                                p=None)
            yc = y_hi + band * (0.45 + 0.35 * math.sin(x / W * 4.3 + 0.7) + rng.uniform(-0.12, 0.12))
            clusters.append((x, x + cw, yc, band * rng.uniform(0.55, 1.15)))
            x += cw + W * rng.choice([0.0, 0.0, rng.uniform(0.03, 0.09)])
        if style.get("cloud_belt", True):
            # cycle 9 (blind reviews: "puff clouds in rows across slopes" lose): ONE continuous belt at the same
            # altitude: a smooth upper envelope of cosine lobes of very different widths, thinning to nothing in
            # two gaps, a gently wandering flat underside, a lit top band over a shaded body (no ellipses)
            xs = np.arange(W, dtype=np.float64)
            billow = style.get("cloud_billow", True)
            top = np.zeros(W)
            lobes = []
            if billow:
                # cycle 11 (lead: "bank tops are bright even scallops, reads as cut paper"): billows of very
                # different sizes with small lobes riding on their shoulders; each lobe lit only in a sun-side
                # crescent (its circle shifted down-right), lower lobes shaded and lower in contrast
                brng = np.random.default_rng(cloud_seed + 100)
                lx = -0.05 * W
                while lx < 1.05 * W:
                    lw = W * brng.choice([brng.uniform(0.010, 0.017), brng.uniform(0.022, 0.034),
                                          brng.uniform(0.042, 0.066)])
                    lift = band * brng.uniform(0.0, 0.3)
                    hf = brng.uniform(0.5, 0.85)
                    if BELT.get("lift_cap"):                 # cycle 13: no narrow lobe stands on a tall lift (spikes)
                        lift = min(lift, BELT["lift_cap"] * lw * hf)
                    lobes.append((lx, lw, lift, hf))
                    for _ in range(int(brng.integers(0, 3))):
                        sw = lw * brng.uniform(0.25, 0.5)
                        su = brng.uniform(-0.65, 0.65)
                        sl = lift + lw * hf * math.sqrt(1 - su * su) * brng.uniform(0.6, 0.85)
                        lobes.append((lx + su * lw, sw, sl, brng.uniform(0.6, 0.9)))
                    lx += lw * brng.uniform(0.55, 0.9)       # < lw: lobes always overlap (no vertical cuts)
                cap = band * 0.9
                top2 = np.zeros(W)                           # lit crescent's lower edge (shifted circles)
                top3 = np.zeros(W)                           # half-lit rim below it
                prom = np.zeros(W)
                for cx, lw, lift, hf in lobes:
                    r = lw * hf
                    q = np.clip(1 - ((xs - cx) / lw) ** 2, 0, 1)   # lift tapers too: no vertical step at the edge
                    t = np.where(np.abs(xs - cx) < lw, lift * q ** 0.35 + r * np.sqrt(q), 0)
                    win = t > top
                    prom = np.where(win, np.clip((lift + r) / cap, 0, 1), prom)
                    top = np.maximum(top, t)
                    for arr_s, dx, dy in ((top2, 0.22, 0.42), (top3, 0.3, 0.7)):
                        u2 = (xs - cx - dx * lw) / lw
                        q2 = np.clip(1 - u2 * u2, 0, 1)
                        t2 = np.where(np.abs(u2) < 1, lift * q2 ** 0.35 + r * np.sqrt(q2) - dy * r, 0)
                        np.maximum(arr_s, t2, out=arr_s)
                top = np.minimum(top, cap)
                if BELT.get("smooth"):                       # cycle 13: round the cusps where lobes meet (no spikes)
                    k = max(3, int(W * BELT["smooth"]) | 1)
                    ker = np.hanning(k + 2)[1:-1]
                    ker /= ker.sum()
                    top = np.convolve(np.pad(top, k, mode="edge"), ker, mode="same")[k:-k]
                    top2 = np.convolve(np.pad(top2, k, mode="edge"), ker, mode="same")[k:-k]
                    top3 = np.convolve(np.pad(top3, k, mode="edge"), ker, mode="same")[k:-k]
                if BELT.get("envelope"):                     # cycle 13: long slow swell (thin stretches, taller
                    e = BELT["envelope"]                     # heaps) so the lumps are not an even wave
                    env = 0.5 + 0.5 * (0.6 * np.sin(xs / W * 5.3 + 0.9) + 0.4 * np.sin(xs / W * 12.7 + 2.6))
                    f_ = (1 - e) + e * env
                    top, top2, top3 = top * f_, top2 * f_, top3 * f_
                top2 = np.minimum(np.maximum(top2, 0), top)
                top3 = np.minimum(np.maximum(top3, 0), top2)
            else:
                lx = -0.05 * W
                while lx < 1.05 * W:
                    lw = W * rng.choice([rng.uniform(0.012, 0.02), rng.uniform(0.02, 0.032), rng.uniform(0.035, 0.05)])
                    u = np.clip((xs - lx) / lw, -1, 1)
                    lift = band * rng.uniform(0.0, 0.25)
                    top = np.maximum(top, np.where(np.abs(xs - lx) < lw, lift + lw * 0.8 * np.sqrt(1 - u * u), 0))
                    lx += lw * rng.uniform(0.6, 0.95)
                top = np.minimum(top, band * 0.9)
            thick = np.ones(W)
            # cycle 12 (lead: "the banks still read a little as white strips along the plain"): more, uneven gaps
            # so the belt breaks into banks of different lengths, and the banks sit at different heights on the
            # slope (a long slow wander), thinner; BELT holds the values (cycle 11: 2 gaps, wander 0, thin 0.8)
            for gx, gw in BELT["gaps"]:                   # gaps of open forest, bank ends taper into them
                t = np.clip((np.abs(xs / W - gx) - gw) / BELT["taper"], 0, 1)
                thick *= t * t * (3 - 2 * t)
            base = y_hi + band * (0.95 + 0.12 * np.sin(xs / W * 3.1 + 0.4)) - band * 0.12 * (1 - thick)
            base = base - band * BELT["wander"] * (0.5 + 0.5 * np.sin(xs / W * 7.4 + 2.2))
            if BELT.get("rag"):
                # ragged underside: wisps hanging a little below the body and short scoops up into it
                rr = np.random.default_rng(cloud_seed + 7)
                rag = np.zeros(W)
                for _ in range(26):
                    c, w_, a = rr.uniform(0, W), W * rr.uniform(0.008, 0.035), band * BELT["rag"] * rr.uniform(0.0, 1.0)
                    rag += a * np.exp(-((xs - c) / w_) ** 2)
                base = base + rag * thick
            hgt = (band * BELT.get("body", 0.1) + top) * thick ** 0.6          # rounded tapering ends (no beaks, no loaf walls)
            if style.get("cloud_feet", True):
                hgt = hgt * BELT["thin"]                     # thinner belt (cycle 10: 0.8)
            ytop = base - hgt
            ylit = ytop + np.minimum(hgt * 0.55, band * 0.35)
            arr = np.asarray(img).astype(np.float32)
            rows = np.arange(H, dtype=np.float64)[:, None]

            def cover(y0, y1):                               # vertical anti-aliased coverage of [y0, y1)
                return np.clip(np.minimum(rows + 1, y1[None, :]) - np.maximum(rows, y0[None, :]), 0, 1)
            body = cover(ytop, base)[..., None]
            arr = arr * (1 - body) + np.array(shade, np.float32) * body
            if billow:
                s = hgt / np.maximum(band * BELT.get("body", 0.1) + top, 1e-6)
                sh = np.array(shade, np.float32)
                lc = sh[None, :] + (np.array(light, np.float32) - sh)[None, :] * (0.5 + 0.4 * prom)[:, None]
                mc = sh[None, :] + (lc - sh[None, :]) * 0.42
                mid = cover(ytop, ytop + (top - top3) * s)[..., None]
                arr = arr * (1 - mid) + mc[None, :, :] * mid
                lit = cover(ytop, ytop + (top - top2) * s)[..., None]
                arr = arr * (1 - lit) + lc[None, :, :] * lit
            else:
                lit = cover(ytop, ylit)[..., None]
                arr = arr * (1 - lit) + np.array(light, np.float32) * lit
            if style.get("cloud_feet", True) and BELT.get("feet", True):
                # cycle 10 (lead: "flat white loaves standing on the plain"): the belt sits IN the forest: a
                # nearer forested ridge (the far forest's colour, a step darker) hides the belt's lower half,
                # its crest wandering gently, so no flat underside stands on the land
                arr0 = np.asarray(img).astype(np.float32)
                yb = int(min(H - 1, np.median(base) + band * 0.35))
                ridge_col = np.median(arr0[yb:yb + max(2, int(band * 0.3))].reshape(-1, 3), axis=0) * 0.88
                crest = (base - hgt * BELT["seat"] + band * (0.08 * np.sin(xs / W * 9.0 + 1.3)
                                                         + 0.05 * np.sin(xs / W * 23.0 + 0.2)))
                ridge = cover(crest, np.full(W, H * 0.86))[..., None]
                arr = arr * (1 - ridge) + ridge_col[None, None, :] * ridge
            img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
            dr = ImageDraw.Draw(img)
            clusters = []
        for x0, x1, yc, hgt in clusters:
            n = max(2, int((x1 - x0) / (W * 0.035)))
            px = np.sort(rng.uniform(x0, x1, n))
            pw = [(x1 - x0) / n * rng.uniform(0.6, 1.5) for _ in range(n)]
            ph = [hgt * rng.uniform(0.45, 1.0) * (1.0 - 0.5 * abs((p - (x0 + x1) / 2) / max(1, x1 - x0)))
                  for p in px]
            base = yc + hgt * 0.35                       # flat-ish underside of the cluster
            dr.ellipse([x0, base - hgt * 0.42, x1, base + hgt * 0.1], fill=shade)
            for p, w, h in zip(px, pw, ph):
                dr.ellipse([p - w, base - h, p + w, base + hgt * 0.05], fill=shade)
            for p, w, h in zip(px, pw, ph):
                # lit tops: 2-3 rounder lobes of different sizes in the upper half (sun from above-left)
                for _ in range(int(rng.integers(2, 4))):
                    r = h * rng.uniform(0.28, 0.44)
                    cx = p + w * rng.uniform(-0.55, 0.35)
                    cy = base - h * rng.uniform(0.55, 0.7)
                    if cy + r > base - h * 0.18:
                        r = max(2.0, base - h * 0.18 - cy)
                    dr.ellipse([cx - r * 1.35, cy - r, cx + r * 1.35, cy + r], fill=light)
        # near ground in value steps: a sunlit farm/savanna band, a mid field band, then the dark bank
        if "field" in style:
            T.shore_bank(img, style["field"][0], 0.835, seed=31, tufts=False)
            T.shore_bank(img, style["field"][1], 0.885, seed=17, tufts=False)
        T.shore_bank(img, style["bank"], 0.94, seed=12, tufts=False)
        rng = np.random.default_rng(21)
        for x, sz, yb in [(0.06, 0.16, 0.95), (0.15, 0.09, 0.945), (0.86, 0.2, 0.955), (0.95, 0.11, 0.95),
                          (0.33, 0.05, 0.895), (0.41, 0.035, 0.892), (0.71, 0.04, 0.9), (0.24, 0.025, 0.85)]:
            col = style["tree"] if yb > 0.93 else style["field"][2] if "field" in style else style["tree"]
            acacia(dr, x * W, H * (yb + 0.004 * rng.random()), sz * H, col)
        return img
    return f


def main():
    t0 = time.time()
    sc = T.Scene("kilimanjaro", fov=FRAME["fov"], exag=1.1, summit_x=FRAME["summit_x"], summit_y=0.36, dmax_km=90,
                 d0=40.0)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/kilimanjaro-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/kilimanjaro-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.37
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/kilimanjaro.png", extras(DAWN))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
