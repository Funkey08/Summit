"""Kilimanjaro (Kibo) from Moshi, details drawn in builder C's grammar (Track T, slot T-5, 2026-12-28 pm, t-details-k).

Land, framing, sky, cloud belt, forest band and night palette are last night's kilimanjaro.py (its DEM cast, fov 26,
exaggeration 1.3, BELT, midground ridges, moonlit night). Every plant, building, road and person is drawn with
tlib/detail_c_ea.py (East Africa) on top, zoned by height above the plain and sized by the row's metre scale:
montane forest stands under the belt, the Chagga home-garden belt on the forested spur (banana groves, coffee rows
under grevillea, iron-roofed houses and thatched huts with smoke), coffee and banana on the lower savanna foothill,
Moshi town on the plain (low concrete houses with red / rust / grey iron roofs under mango, rain tree, flame tree and
jacaranda, a church tower, power poles, a red-earth road with people in kangas and a boda-boda), umbrella thorns.
Last night's acacia silhouettes, lime-washed boxes, boma and giraffes are not drawn.

Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python kilimanjaro_c.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import kilimanjaro as K  # noqa: E402  (land, framing, belt, night)
from tlib import detail_c as D  # noqa: E402
from tlib import detail_c_ea as E  # noqa: E402
from tlib import detail_c_jp as J  # noqa: E402
from tlib import motion  # noqa: E402

PEAK = "kilimanjaro"
LAND = K.LAND
DAY = {k: v for k, v in K.DAY.items() if k not in ("village", "cult")}
NIGHT = dict({k: v for k, v in K.NIGHT.items() if k not in ("village", "cult")}, lights=None)
LIT = 1                      # sun az 165 behind the viewer's right (view to the north): items lit from the right


def _heath(style, img, sc, lab):
    if "heath" not in style:
        return img
    col, amt = style["heath"]
    a = np.asarray(img).astype(np.float32)
    h = np.nan_to_num(sc.h, nan=-1)
    m = ((lab >= 1) & (lab < T.SKY0) & (lab != T.WATER_L) & ((lab - 1) // (3 * T.NH) == T.GRASS)
         & (h > 2600) & (h < 3700))
    a[m] = a[m] * (1 - amt) + np.array(col, np.float32) * amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def crests(W, H):
    """The two foothill crests of kilimanjaro.midground (without their crown tips)."""
    xs = np.arange(W, dtype=np.float64)
    out = []
    for (yf, amp, ph, seed, tilt, fall) in K.RIDGE_GEO:
        c = H * yf + H * tilt * (xs / W - 0.5) + H * amp * (np.sin(xs / W * 3.1 + ph) + 0.45 * np.sin(xs / W * 8.3 + ph * 1.7))
        if fall:
            a, b = fall
            t = np.clip((xs / W - a) / (b - a), 0, 1)
            c = c + H * 0.2 * t * t * (3 - 2 * t)
        out.append(c)
    return out


def _hero_tones(img, sc, lab, night):
    """Kibo: calm lit/shade steps from DEM normals smoothed over ~1 km (two value steps on rock, one shade step on
    the glacier fields) and a fine low-contrast patch texture on the heath / moorland flank below."""
    from scipy import ndimage as ndi
    a = np.asarray(img).astype(np.float32)
    h = np.nan_to_num(sc.h, nan=-1)
    lab = lab.astype(np.int16)
    land = (lab >= 1) & (lab < T.SKY0)
    mat = np.where(land, (lab - 1) // (3 * T.NH), -1)
    sl = np.radians(np.nan_to_num(sc.slope, nan=0.0))
    asp = np.radians(np.nan_to_num(sc.aspect, nan=0.0))
    nx, ny, nz = np.sin(sl) * np.sin(asp), np.sin(sl) * np.cos(asp), np.cos(sl)
    k = 13
    nx, ny, nz = (ndi.uniform_filter(v, k) for v in (nx, ny, nz))
    saz, salt = math.radians(165.0), math.radians(40.0)
    lam = nx * math.cos(salt) * math.sin(saz) + ny * math.cos(salt) * math.cos(saz) + nz * math.sin(salt)
    hero = land & (h > 3900)
    if hero.sum() < 100:
        return img
    q1, q2 = np.percentile(lam[hero], [30, 72])
    step = np.where(lam < q1, 0, np.where(lam < q2, 1, 2)).astype(np.uint8)
    step = ndi.median_filter(step, 7)
    for v in (0, 2):                     # no small shade / lit islands on the dome (they read as holes)
        comp, n = ndi.label(step == v)
        if n:
            sz = np.bincount(comp.ravel())
            sz[0] = 10 ** 9
            step[(sz < 800)[comp] & (comp > 0)] = 1
    snow = hero & (mat == T.SNOW)
    rock = hero & (mat != T.SNOW)
    # steps reuse the scene's own tone inks (the label one tone darker / lighter, same material and haze), so the
    # hero gains drawing but no new inks
    L = lab.astype(np.int32)
    flatL = L[land]
    cols = np.zeros((256, 3), np.float32)
    have = np.zeros(256, bool)
    u, first = np.unique(flatL, return_index=True)
    cols[u] = a[land][first]
    have[u] = True
    luma_c = cols @ np.array([0.299, 0.587, 0.114], np.float32)

    def shifted(mask, darker):
        ys, xs = np.nonzero(mask)
        l0 = L[ys, xs]
        best = l0.copy()
        for dl in (-T.NH, T.NH):
            l1 = np.clip(l0 + dl, 0, 255)
            ok = have[l1] & (((l1 - 1) // (3 * T.NH)) == ((l0 - 1) // (3 * T.NH)))
            ok &= (luma_c[l1] < luma_c[l0]) if darker else (luma_c[l1] > luma_c[l0])
            best = np.where(ok, l1, best)
        a[ys, xs] = cols[best]
    shifted(rock & (step == 0), True)
    shifted(rock & (step == 2) & (lam > np.percentile(lam[hero], 76)), False)
    shifted(snow & (step == 0), True)
    # finer DEM relief on the dome rock: the slope's own shade facets at ~half the plane scale (no stripes)
    nxf, nyf, nzf = (ndi.uniform_filter(v, 5) for v in (np.sin(sl) * np.sin(asp), np.sin(sl) * np.cos(asp), np.cos(sl)))
    lamf = nxf * math.cos(salt) * math.sin(saz) + nyf * math.cos(salt) * math.cos(saz) + nzf * math.sin(salt)
    fz = rock & (step >= 1)
    if fz.sum() > 500:
        ff = fz & (lamf < np.percentile(lamf[fz], 22))
        ff = ndi.binary_opening(ff, structure=np.ones((3, 3), bool))
        comp, n = ndi.label(ff)
        if n:
            sz = np.bincount(comp.ravel())
            sz[0] = 0
            ff = (sz >= 120)[comp] & (comp > 0)
            shifted(ff, True)
    # DEM gullies: the slope's own valleys (positive Laplacian of the smoothed height) as fall-line shade grooves,
    # long components only, so the dome carries radial structure instead of horizontal hatching
    hs = ndi.gaussian_filter(np.where(h > 0, h, 0).astype(np.float32), 4)
    curv = ndi.laplace(hs)
    zone_g = land & (h > 3600) & (mat != T.SNOW)
    if zone_g.any():
        gl = zone_g & (curv > np.percentile(curv[zone_g], 80))
        gl = ndi.binary_opening(gl, structure=np.ones((3, 2), bool))
        comp, n = ndi.label(gl)
        if n:
            sl_ = ndi.find_objects(comp)
            keep = np.zeros(n + 1, bool)
            for i, s_ in enumerate(sl_):
                hh_, ww_ = s_[0].stop - s_[0].start, s_[1].stop - s_[1].start
                keep[i + 1] = hh_ >= 14 and hh_ >= 0.8 * ww_
            shifted(keep[comp] & gl, True)
    # summit ice: white fields ending in ice cliffs (ref-6). The lowest rows of each snow field (where rock lies a
    # few rows below) are one shade step down, broken into uneven cliff segments with white notches between them
    rr_ = np.random.default_rng(91)
    Hh, Ww = h.shape
    rr_.random(Ww // 14 + 2)                  # (ice cliffs moved to _ice_cliffs, after the base snow is painted)
    # sparse broken ledges of uneven length, only near the crater rim (upper rock): a few rock steps, no hatching
    gn = ndi.zoom(rr_.random((Hh // 8 + 2, Ww // 70 + 2)).astype(np.float32), (8, 70), order=1)[:Hh, :Ww]
    gw2 = ndi.zoom(rr_.random((Hh // 60 + 2, Ww // 90 + 2)).astype(np.float32), (60, 90), order=1)[:Hh, :Ww]
    rim = rock & (h > 5050)
    step_m = 170.0
    ci = np.floor((h + 0.5 * step_m * gw2) / step_m)
    edge_ = np.zeros_like(rim)
    edge_[:-3] = ci[:-3] != ci[3:]
    edge_ = ndi.binary_dilation(edge_, structure=np.ones((3, 1), bool))
    shifted(rim & edge_ & (gn > 0.55), True)
    # heath / moorland flank: a few broad soft patches one tone down (calm, not striped)
    fl = land & (h > 2700) & (h <= 3900) & (mat != T.SNOW)
    if fl.any():
        r = np.random.default_rng(55)
        g = r.random((Hh // 18 + 2, Ww // 40 + 2)).astype(np.float32)
        n = ndi.zoom(g, (18, 40), order=1)[:Hh, :Ww]
        pat = ndi.median_filter((n > 0.74).astype(np.uint8), 9).astype(bool)
        shifted(fl & pat, True)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _ice_cliffs(img, sc, lab, night):
    """Summit ice as white fields ending in ice cliffs (ref-6): the lowest rows of each snow field over bare rock are
    drawn as a cliff face one shade step under the ice's own shade, in uneven segments with white notches."""
    from scipy import ndimage as ndi
    a = np.asarray(img).astype(np.float32)
    h = np.nan_to_num(sc.h, nan=-1)
    lab = lab.astype(np.int16)
    land = (lab >= 1) & (lab < T.SKY0)
    Hh, Ww = h.shape
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    if night:
        snow = land & (h > 4300) & (lum > 95) & (a[..., 2] > a[..., 0] + 25)
    else:
        snow = land & (h > 4300) & (lum > 205) & ((a.max(-1) - a.min(-1)) < 40)
    if snow.sum() < 200:
        return img
    rock = land & ~snow & (h > 3900)
    ch = max(5, Hh // 120)
    below = np.zeros_like(snow)
    below[:-ch] = rock[ch:]
    edge = snow & below
    cliff = ndi.binary_dilation(edge, structure=np.ones((ch, 1), bool), origin=(-(ch // 2), 0)) & snow
    rr = np.random.default_rng(92)
    seg = np.repeat(rr.random(Ww // 18 + 2), 18)[:Ww]
    cm = cliff & (seg > 0.3)[None, :]
    shade = snow & (lum < np.percentile(lum[snow], 25))
    base = np.median(a[shade], axis=0) if shade.sum() > 50 else np.median(a[snow], axis=0)
    a[cm] = base * (0.84 if not night else 0.8)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _belt(a, b, style, W, H):
    """Re-cut last night's belt as cloud: banks of scalloped lobes in 3 size classes with shaded undersides and a
    sun-side lit crescent, broken by gaps where the montane forest shows through. Gaps are painted on both a and b
    (not part of the drift), the cloud only on a."""
    A = np.asarray(a).astype(np.int16)
    B = np.asarray(b).astype(np.int16)
    light, shade = np.array(style["cloud"][0], np.float32), np.array(style["cloud"][1], np.float32)
    y0, y1 = int(H * 0.5), int(H * 0.8)
    reg = A[y0:y1].astype(np.float32)
    sat = reg.max(-1) - reg.min(-1)
    lum = reg @ np.array([0.299, 0.587, 0.114], np.float32)
    diff = np.any(A[y0:y1] != B[y0:y1], axis=-1)
    if style is NIGHT:                   # moonlit clouds are blue-grey: near the light..shade segment of the cloud inks
        d = light - shade
        t = np.clip(((reg - shade) * d).sum(-1) / max(1.0, (d * d).sum()), -0.4, 1.4)
        C = diff & (np.linalg.norm(reg - (shade + t[..., None] * d), axis=-1) < 30) & (t > -0.1)
    else:
        C = diff & (sat < 44) & (lum > 130)
    cols = np.where(C.any(0))[0]
    if len(cols) < 50:
        return a, b
    top = np.full(W, np.nan)
    bot = np.full(W, np.nan)
    for x in cols:
        rr = np.nonzero(C[:, x])[0]
        top[x], bot[x] = rr[0] + y0, rr[-1] + y0
    xs = np.arange(W)
    ok = ~np.isnan(bot)
    botf = np.interp(xs, xs[ok], bot[ok])
    topf = np.interp(xs, xs[ok], top[ok])
    kk = 81
    botf = np.convolve(np.pad(botf, kk // 2, mode="edge"), np.ones(kk) / kk, mode="valid")
    topf = np.convolve(np.pad(topf, kk // 2, mode="edge"), np.ones(kk) / kk, mode="valid")
    band = float(np.median(botf - topf))
    # forest colour under the belt (sampled just below its underside)
    fy = np.clip((botf + 8).astype(int), 0, H - 1)
    forest = np.median(A[fy, xs].reshape(-1, 3), axis=0).astype(np.float32)
    forest_d = forest * 0.82
    # fill the old cloud: DEM flank (b) above a ragged forest top, forest below
    rng = np.random.default_rng(505)
    ftop = botf - band * (0.35 + 0.12 * np.sin(xs / W * 31.0) + 0.08 * np.sin(xs / W * 77.0 + 1.0))
    rows = np.arange(y0, y1)[:, None]
    fill = np.where((rows >= ftop[None, :])[..., None], forest[None, None, :], B[y0:y1].astype(np.float32))
    crowns = (rows >= ftop[None, :] - band * 0.08 * (np.sin(xs / 9.0) > 0.3)[None, :]) & (rows < ftop[None, :] + band * 0.06)
    fill = np.where(crowns[..., None] & (rows >= ftop[None, :] - band * 0.1)[..., None], forest_d[None, None, :], fill)
    A2 = A[y0:y1].astype(np.float32)
    A2[C] = fill[C]
    B2 = B[y0:y1].astype(np.float32)
    B2[C] = fill[C]
    # banks with gaps
    banks = []
    x = -0.03 * W
    while x < W * 1.03:
        L = W * rng.uniform(0.1, 0.26)
        banks.append((x, x + L))
        x += L + W * rng.uniform(0.025, 0.06)
    img = Image.fromarray(np.clip(A2, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    mid = tuple(int(v) for v in shade * 0.5 + light * 0.5)
    sh = tuple(int(v) for v in shade)
    under = sh
    lt = tuple(int(v) for v in light)
    for bx0, bx1 in banks:
        lobes = []
        x = bx0
        while x < bx1:
            e = min(x - bx0, bx1 - x) / max(1.0, (bx1 - bx0) * 0.5)
            r = band * rng.choice([rng.uniform(0.16, 0.22), rng.uniform(0.28, 0.36), rng.uniform(0.45, 0.6)],
                                  p=[0.3, 0.45, 0.25]) * (0.35 + 0.65 * min(1.0, e * 2.2) ** 0.35)
            xi = int(np.clip(x, 0, W - 1))
            yb = botf[xi] - y0
            cy = yb - band * 0.2 - r * 0.75 * min(1.0, e * 2.2) ** 0.35
            lobes.append((cy, x, r, yb))
            x += r * rng.uniform(0.8, 1.25)
        if not lobes:
            continue
        # body down to the underside
        pts = [(bx0, lobes[0][3])] + [(lx, cy) for cy, lx, r, yb in lobes] + [(bx1, lobes[-1][3])]
        pts += [(lx, yb) for cy, lx, r, yb in reversed(lobes)]
        dr.polygon(pts, fill=sh)
        for cy, lx, r, yb in sorted(lobes):                   # higher lobes first; lower lobes overlap them
            rx_ = r * 1.18
            dr.ellipse([lx - rx_, cy - r, lx + rx_, cy + r], fill=mid)   # one body tone (dark lobes read as holes)
            # sun-side crescent (sun from the right / above)
            bx_, by_ = int(lx - rx_ - 2), int(cy - r - 2)
            m = Image.new("L", (int(2 * rx_) + 5, int(2 * r) + 5), 0)
            md = ImageDraw.Draw(m)
            md.ellipse([2, 2, 2 + 2 * rx_, 2 + 2 * r], fill=255)
            ox, oy = -r * 0.32, r * 0.4
            md.ellipse([2 + ox, 2 + oy, 2 + 2 * rx_ + ox, 2 + 2 * r + oy], fill=0)
            img.paste(lt, (bx_, by_), m)
        # shaded underside, wavy
        und = [(bx0, lobes[0][3])]
        for cy, lx, r, yb in lobes:
            und.append((lx, yb - band * rng.uniform(0.1, 0.18)))
        und += [(bx1, lobes[-1][3]), (bx1, lobes[-1][3] + 1), (bx0, lobes[0][3] + 1)]
        dr.polygon(und, fill=under)
    A3 = np.asarray(img)
    a_out = np.asarray(a).copy()
    a_out[y0:y1] = A3
    b_out = np.asarray(b).copy()
    b_out[y0:y1] = np.clip(B2, 0, 255).astype(np.uint8)
    return Image.fromarray(a_out, "RGB"), Image.fromarray(b_out, "RGB")


def _bank_edge(dr, W, H, inks, night):
    """The near bank's top edge (kilimanjaro.extras' shore_bank at 0.94, seed 12): grass tussocks, a few stones and
    a red-earth path along it; the foot below stays calm."""
    r = np.random.default_rng(12)
    xs = np.linspace(0, W, 64)
    ph = r.uniform(0, 6.28, 3)
    ye = H * 0.94 + H * 0.012 * (np.sin(xs / W * 5.1 + ph[0]) + 0.6 * np.sin(xs / W * 11.3 + ph[1]) + 0.8 * (xs / W - 0.5))
    edge = lambda x: float(np.interp(x, xs, ye))
    rr = np.random.default_rng(77)
    er = inks.ramp("earth")
    bank = K.NIGHT["bank"] if night else K.DAY["bank"]
    # red-earth path along the edge, dipping into the bank on the right
    pts_t, pts_b = [], []
    for x in np.linspace(W * 0.3, W * 0.74, 30):
        y = edge(x) + 4 + 12 * math.sin(x / W * 9.0) + 3 * math.sin(x / W * 41.0)
        pts_t.append((x, y))
        pts_b.append((x + 12, y + 8 + 22 * (0.5 + 0.5 * math.sin(x / W * 13.0 + 1.0)) ** 1.5 + 3 * math.sin(x / W * 53.0)))
    D.poly(dr, pts_t + pts_b[::-1], D.mix(er[0], bank, 0.3))
    D.poly(dr, pts_t + [(x + 4, y + 11 + 3 * math.sin(x / W * 29.0)) for x, y in pts_t[::-1]], D.mix(er[1], bank, 0.15))
    for x, y in pts_t[2:-2:3]:                         # ruts / gravel on the path
        D.poly(dr, D.blob(x + 8, y + 9, rr.uniform(8, 14), rr.uniform(3.5, 5), 6, rr, 0.2), D.mix(er[2], bank, 0.2))
    for (x, y), (xb, yb) in list(zip(pts_t, pts_b))[1:-1:4]:   # grass spilling over the path's lower edge
        D.tuft(dr, xb + rr.uniform(-10, 10), yb + 2, rr.uniform(18, 30), [D.mix(c, bank, 0.5) for c in inks.ramp("savanna")], rr, LIT)
    sv = [D.mix(c, bank, 0.45) for c in inks.ramp("savanna")]
    rk = [D.mix(D.nightify(c) if night else c, bank, 0.3) for c in [(90, 84, 80), (130, 122, 112), (172, 162, 146)]]
    x = 10.0
    while x < W:
        y = edge(x) + rr.uniform(4, 12)
        if rr.random() < 0.18:
            D.stone(dr, x, y + 6, rr.uniform(10, 20), rk, rr, LIT)
        else:
            s = rr.uniform(22, 46)
            D.tuft(dr, x, y + 4, s, sv, rr, LIT)
        x += rr.uniform(40, 95)


def extras(style):
    night = style is NIGHT
    hour = "h21.00" if night else "h12.00"
    base_on = K._base_extras(style)
    base_off = K._base_extras(dict(style, cloud_belt=False))

    def fn(img, sc, lab, ss):
        t0 = time.time()
        W, H = img.size
        save_ac = K.acacia
        K.acacia = lambda *a, **k: None              # last night's silhouette acacias are replaced below
        try:
            img = _hero_tones(img, sc, lab, night)
            img = _heath(style, img, sc, lab)
            a = base_on(img.copy(), sc, lab, ss)
            b = base_off(img.copy(), sc, lab, ss)
            a = _ice_cliffs(a, sc, lab, night)
            b = _ice_cliffs(b, sc, lab, night)
        finally:
            K.acacia = save_ac
        a, b = _belt(a, b, style, W, H)
        mo = motion.Motion(PEAK, hour)
        img = motion.mark_diff(mo, "cloud-belt", a, b, dict(kind="puff", period_s=7.2), depth="hero", inks=style["cloud"])
        inks = D.Inks(night=night, haze=tuple(style["haze"]))
        arr = np.asarray(img)

        def g(x, y):
            return tuple(int(v) for v in arr[int(np.clip(y + 3, 0, H - 1)), int(np.clip(x, 0, W - 1))])

        c1, c2 = crests(W, H)
        rng = np.random.default_rng(1228)
        far, mid, bld, near, smokes, lamps = [], [], [], [], [], []

        # ---- 1. montane forest under the belt: stands with gaps where the spur's crest falls away (right) ----
        f_top = lambda x: H * 0.705 + H * 0.006 * math.sin(x / W * 9.1 + 0.4)
        x = -20.0
        while x < W:
            w = W * rng.uniform(0.04, 0.11)
            xm = int(np.clip(x + w / 2, 0, W - 1))
            if c1[xm] - f_top(xm) > H * 0.02:
                h = H * 0.016
                far.append(lambda dr, x0=x, x1=x + w, h=h, s=int(x): E.montane_stand(
                    dr, x0, x1, lambda q: f_top(q) + h * 0.3,
                    min(f_top(x0) + H * 0.075, c1[int(np.clip(x1, 0, W - 1))] - h * 0.3, c1[int(np.clip(x0, 0, W - 1))] - h * 0.3), h,
                    inks, np.random.default_rng(s), LIT, 0.25))
            x += w + W * rng.choice([0.008, 0.02, 0.035])

        # ---- 2. the Chagga home-garden belt on the spurs: grove MASSES graded by depth (rows far -> near), gaps of
        # coffee / clearing between them; only the nearest row gets articulated bananas at its front edge -----
        def spur_rows(crest, y_lo_fn, scale0, scale1, seed, dens, items):
            r = np.random.default_rng(seed)
            for f in (0.15, 0.5, 0.86):
                x = r.uniform(0, W * 0.05)
                while x < W - 10:
                    xi = int(x)
                    top = crest[xi] + H * 0.012
                    bot = y_lo_fn(xi)
                    if bot - top < H * 0.02:
                        x += W * 0.03
                        continue
                    y = top + (bot - top) * (f + r.uniform(-0.1, 0.1))
                    k = scale0 + (scale1 - scale0) * f
                    gw = k * r.choice([r.uniform(1.6, 2.6), r.uniform(2.6, 4.0), r.uniform(4.0, 6.0)], p=[0.35, 0.45, 0.2])
                    s = int(x * 3 + y)
                    gnd = g(x + gw / 2, y)
                    kind = r.choice(["grove", "coffee", "home", "gap"], p=[0.5, 0.1, 0.1, 0.3])
                    if kind in ("grove", "home"):
                        gh = k * r.uniform(1.5, 2.1)
                        pl = int(r.integers(1, 3)) if (f > 0.8 and gh > 50) else 0
                        items.append((y, lambda dr, x=x, y=y, gw=gw, gh=gh, s=s, pl=pl, gnd=gnd: E.grove_mass(
                            dr, x, x + gw, y, gh, inks, np.random.default_rng(s), LIT, 0.06, pl, gnd)))
                    if kind == "home":
                        hx = x + gw * r.uniform(0.25, 0.6)
                        hy = y + k * 0.12
                        hk = "hut" if r.random() < 0.4 else "house"
                        roof = r.choice(["iron_rust", "iron_red", "iron_grey", "iron_rust"])
                        items.append((hy, lambda dr, x=hx, y=hy, k=k, s=s, hk=hk, roof=roof: (
                            E.hut(dr, x, y, k * 0.9, inks, np.random.default_rng(s), LIT, g(x, y)) if hk == "hut" else
                            E.house(dr, x, y, k * 1.3, inks, np.random.default_rng(s), LIT, g(x, y), roof=roof,
                                    wall=("wall_ochre" if s % 2 else "mud")))))
                        if r.random() < 0.6:
                            smokes.append((hx + k * 0.3, hy - k * 0.6, k * 1.4))
                    elif kind == "coffee" and k * 0.9 >= 26:
                        items.append((y, lambda dr, x=x, y=y, gw=gw, k=k, s=s, gnd=gnd: E.coffee_row(
                            dr, x, x + gw * 0.8, y, k * 0.9, inks, np.random.default_rng(s), LIT, 0.06, gnd)))
                    x += gw + k * r.uniform(0.8, 2.5) * dens

        spur_rows(c1, lambda xi: min(c2[xi], H * 0.835), 24.0, 40.0, 11, 1.0, mid)
        spur_rows(c2, lambda xi: H * 0.835, 28.0, 44.0, 23, 1.6, mid)

        # ---- 3. Moshi town on the plain (rows y 0.835-0.94): ppm = H * 0.40 * (y/H - 0.815) / 7 ---------------
        def ppm(y):
            return 1.5 * max(0.8, H * 0.40 * (y / H - 0.815) / 7.0)     # poster licence: town drawn 1.5x

        # field strips (maize, cane) between the town clusters, in perspective lanes
        fsv = inks.ramp("savanna")
        fgr = inks.ramp("banana")
        for k, (fx, fy, fw) in enumerate([(0.3, 0.856, 0.1), (0.68, 0.85, 0.09), (0.97, 0.875, 0.06)]):
            x, y = fx * W, fy * H
            w_, h_ = fw * W, ppm(y) * 2.2
            pts = [(x - w_ / 2, y - h_), (x + w_ / 2, y - h_), (x + w_ / 2 + h_ * 0.6, y), (x - w_ / 2 + h_ * 0.6, y)]
            rp = [fgr[1], fgr[2]] if k % 2 else [fsv[1], fsv[2]]
            bld.append((y - 40, lambda dr, pts=pts, rp=rp, k=k: J.field_strip(dr, pts, rp, np.random.default_rng(k))))

        # three larger groups with quiet ground between them (calmer than five even clusters)
        town = [(0.13, 0.866, 0.055), (0.51, 0.862, 0.065), (0.83, 0.87, 0.06)]
        for ci, (fx, fy, rx) in enumerate(town):
            r = np.random.default_rng(300 + ci)
            # shade trees mostly behind the roofs
            for k in range(int(r.integers(2, 4))):
                x = (fx + r.uniform(-rx, rx)) * W
                y = (fy - r.uniform(0.004, 0.012)) * H
                kind = r.choice(["mango", "raintree", "flame", "jacaranda"], p=[0.35, 0.3, 0.2, 0.15])
                hm = {"mango": 13, "raintree": 16, "flame": 10, "jacaranda": 12}[kind] * r.uniform(0.8, 1.1)
                s = int(x + y)
                bld.append((y, lambda dr, x=x, y=y, hm=hm, kind=kind, s=s: E.shade_tree(
                    dr, x, y, hm * ppm(y), inks, np.random.default_rng(s), LIT, g(x, y), 0.0, kind)))
            nh = int(r.integers(5, 8))
            for k in range(nh):
                x = (fx + r.uniform(-rx, rx)) * W
                y = (fy + r.uniform(-0.006, 0.01)) * H
                pm = ppm(y)
                roof = r.choice(["iron_red", "iron_rust", "iron_rust", "iron_grey", "iron_red"])
                wall = r.choice(["wall_cream", "wall_pink", "wall_ochre", "wall_teal", "wall_cream"])
                st = 2 if r.random() < 0.2 else 1
                s = int(x * 7 + y)
                bld.append((y, lambda dr, x=x, y=y, pm=pm, roof=roof, wall=wall, st=st, s=s: E.house(
                    dr, x, y, pm * 7.5, inks, np.random.default_rng(s), LIT, g(x, y), 0.72, roof, wall, st)))
                if night and r.random() < 0.35:
                    lamps.append((x + pm * 3, y - pm * 2.4, pm))
            # a front tree among the houses
            x = (fx + r.uniform(-rx, rx) * 0.6) * W
            y = (fy + 0.014) * H
            kind = r.choice(["mango", "flame", "raintree"])
            bld.append((y, lambda dr, x=x, y=y, kind=kind, s=ci: E.shade_tree(
                dr, x, y, 11 * ppm(y), inks, np.random.default_rng(s + 900), LIT, g(x, y), 0.0, kind)))
        # the church on the middle cluster
        cx, cy = 0.53 * W, 0.868 * H
        bld.append((cy, lambda dr: E.church(dr, cx, cy, 9 * ppm(cy), inks, np.random.default_rng(7), LIT, g(cx, cy))))

        # ---- 4. red-earth road across the plain toward the viewer, poles, people, a boda-boda --------------
        road_pts = []
        for i in range(16):
            u = i / 15
            x = W * (0.40 + 0.5 * u ** 1.3 - 0.95 * u)
            y = H * (0.845 + 0.12 * u ** 1.2)
            road_pts.append((x, y, ppm(y) * 3.2))
        near.append((road_pts[0][1] - 1, lambda dr: E.road(dr, road_pts, inks, np.random.default_rng(3))))
        for i in (3, 6, 9, 12):
            x, y, w = road_pts[i]
            near.append((y - 0.5, lambda dr, x=x + w * 1.4, y=y, i=i: E.power_pole(
                dr, x, y, 9 * ppm(y), inks, np.random.default_rng(i), LIT)))
            if night:
                lamps.append((x + w * 1.4, y - 9 * ppm(y), ppm(y)))
        for k, (i, du, ld) in enumerate([(7, -0.5, True), (8, 0.3, False), (11, -0.2, False), (13, 0.5, True)]):
            x, y, w = road_pts[i]
            near.append((y + 0.6, lambda dr, x=x + du * w, y=y, k=k, ld=ld: E.person(
                dr, x, y, 1.8 * ppm(y) * 1.5, inks, np.random.default_rng(k + 40), LIT, g(x, y), kanga=k, load=ld,
                face=1 if k % 2 else -1)))
        x, y, w = road_pts[10]
        near.append((y + 0.7, lambda dr: E.boda(dr, x + w * 0.1, y, 2.0 * ppm(y) * 1.4, inks, np.random.default_rng(5),
                                               LIT, g(x, y), face=-1)))
        # savanna tufts and grass patches on the plain (graded by row, clumped, not a carpet)
        sv = inks.ramp("savanna")
        for _ in range(10):
            x = rng.uniform(0, W)
            y = H * rng.uniform(0.845, 0.935)
            sz = ppm(y) * rng.uniform(1.0, 2.2)
            if sz < 7:
                continue
            near.append((y - 2, lambda dr, x=x, y=y, sz=sz, s=int(x): [D.tuft(
                dr, x + j * sz * 0.8, y + (j % 2) * 2, sz, sv, np.random.default_rng(s + j), LIT) for j in range(2)]))
        # umbrella thorns: two framing trees on the bank, three on the plain at the row scale
        for fx, fy, hm in [(0.055, 0.985, 9.0), (0.93, 0.99, 8.5), (0.21, 0.905, 7.5), (0.76, 0.915, 8.0), (0.42, 0.895, 7.0)]:
            x, y = fx * W, fy * H
            hh = hm * ppm(min(y, H * 0.94)) * (1.6 if fy > 0.95 else 1.0)
            near.append((y, lambda dr, x=x, y=y, hh=hh, s=int(x): E.acacia(
                dr, x, y, hh, inks, np.random.default_rng(s), LIT, g(x, y - 6), 0.0)))
        # bananas framing the lower right corner, by the near acacia
        near.append((H * 0.975, lambda dr: [E.banana(dr, W * (0.80 + 0.035 * j), H * (0.965 + 0.01 * (j % 2)),
                                                    H * (0.09 + 0.02 * (j % 3)), inks, np.random.default_rng(60 + j), LIT,
                                                    g(W * 0.8, H * 0.96)) for j in range(3)]))

        dr = ImageDraw.Draw(img)
        for _, f in sorted([(0, f) for f in far], key=lambda t: t[0]):
            f(dr)
        for _, f in sorted(mid, key=lambda t: t[0]):
            f(dr)

        def draw_bld(d):
            for _, f in sorted(bld, key=lambda t: t[0]):
                f(d)
        if night:
            base_img = img.copy()
            draw_bld(dr)
            save = D.WINDOW_LIT
            D.WINDOW_LIT = D.nightify(D.DAY["window"])
            draw_bld(ImageDraw.Draw(base_img))
            D.WINDOW_LIT = save
            img = motion.mark_diff(mo, "windows", img, base_img, dict(kind="twinkle", period_s=7, rate=0.15), depth="foreground")
            dr = ImageDraw.Draw(img)
        else:
            draw_bld(dr)
        _bank_edge(dr, W, H, inks, night)
        for _, f in sorted(near, key=lambda t: t[0]):
            f(dr)
        # town lights (night): only the lit windows / doors of the houses (no free lamp glows: they floated in the
        # acacia crowns)
        if False and night and lamps:
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            for (x, y, pm) in lamps:
                r = float(np.clip(pm * 0.5, 5.0, 8.0))
                ld.ellipse([x - r * 2.2, y - r * 1.6, x + r * 2.2, y + r * 1.6], fill=(140, 110, 110, 110))
                ld.ellipse([x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6], fill=(255, 214, 140, 255))
            img = mo.mark("town-lights", lay, img, dict(kind="twinkle", period_s=5, rate=0.1), depth="foreground")
        # smoke from homestead hearths (day) and birds
        if not night and smokes:
            lay = mo.layer(img)
            sd = ImageDraw.Draw(lay)
            for (x, y, s) in smokes[:6]:
                E.smoke(sd, x, y, s, inks, np.random.default_rng(int(x)), LIT)
            img = mo.mark("smoke", lay, img, dict(kind="smoke", period_s=8), depth="middle")
        if not night:
            lay = mo.layer(img)
            bd = ImageDraw.Draw(lay)
            D.birds(bd, [(W * 0.30, H * 0.47, 0.9), (W * 0.33, H * 0.455, 0.75), (W * 0.35, H * 0.48, 0.65)], 22,
                    (44, 38, 40, 255))
            img = mo.mark("birds", lay, img, dict(kind="cross", period_s=30, path=[[0.25, 0.47], [0.6, 0.38]]), depth="sky")
        mo.save(T.OUT, scale_to=(1280, 820))
        print(f"    kilimanjaro_c: far {len(far)} mid {len(mid)} town {len(bld)} near {len(near)}, {time.time() - t0:.1f}s")
        return img
    return fn


def clean_specks(path, min_px=9, passes=5, target_inks=46):
    """Speck clean-up after the app downsample (NOT a print pass: no ink mapping of the image, no folding of
    designed marks): map land to the image's own kept inks as check.py does, find one-ink islands under `min_px`
    (anti-alias crumbs where 3+ inks meet), and give each crumb pixel the colour of its nearest pixel outside
    the crumbs. Marks >= 3x3 app px stay as drawn."""
    import check as CK
    from scipy import ndimage as ndi
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).copy()
    H, W, _ = a.shape
    # ink budget: the rarest kept inks join their nearest kept ink when it is within a small colour step
    # (shapes are untouched; only near-duplicate tones from haze steps merge)
    sk = CK.skyline(a)
    land = np.arange(H)[:, None] >= sk[None, :]
    for _ in range(30):
        key, keep, nk = CK.inks_of(a, land)
        if nk <= target_inks:
            break
        kl = key[land]
        u, c = np.unique(kl, return_counts=True)
        kc = {int(k): int(n) for k, n in zip(u, c) if k in set(keep.tolist())}
        means = {k: a[land][kl == k].mean(0) for k in kc}
        order = sorted(kc, key=lambda k: kc[k])
        done = False
        for k in order:
            others = [(np.linalg.norm(means[k] - means[o]), o) for o in kc if o != k and kc[o] > kc[k]]
            if not others:
                continue
            d, o = min(others)
            if d < 30:
                m = land & (key == k)
                a[m] = np.clip(np.round(a[m] + (means[o] - means[k])), 0, 255).astype(np.uint8)
                done = True
                break
        if not done:
            break
    for _ in range(passes):
        sk = CK.skyline(a)
        land = np.arange(H)[:, None] >= sk[None, :]
        key, keep, _n = CK.inks_of(a, land)
        _s, _c, idx = CK.specks_map(a, land, key, keep)
        small = np.zeros((H, W), bool)
        for v in np.unique(idx[land]):
            if v == 0:
                continue
            comp, n = ndi.label(idx == v)
            sz = np.bincount(comp.ravel())
            sz[0] = 10 ** 9
            small |= (sz < min_px)[comp]
        small &= land
        if not small.any():
            break
        _, (iy, ix) = ndi.distance_transform_edt(small, return_indices=True)
        a[small] = a[iy[small], ix[small]]
    Image.fromarray(a).save(path)


def main():
    t0 = time.time()
    sc = T.Scene(PEAK, fov=K.FRAME["fov"], exag=K.EXAG, summit_x=float(os.environ.get("KC_SX", 0.58)), summit_y=0.36,
                 dmax_km=90, d0=40.0)
    sc.cast(2560, 1640)
    os.makedirs(T.OUT, exist_ok=True)
    which = sys.argv[1:] or ["app"]
    post = not os.environ.get("TRAIL_CAPTURE")
    if "noon" in which or "app" in which:
        p = f"{T.OUT}/{PEAK}-h12.00-app.png"
        T.render(sc, DAY, LAND, (1280, 820), 2, p, extras(DAY))
        if post and os.path.exists(p):
            clean_specks(p)
    if "night" in which or "app" in which:
        p = f"{T.OUT}/{PEAK}-h21.00-app.png"
        T.render(sc, NIGHT, LAND, (1280, 820), 2, p, extras(NIGHT))
        if post and os.path.exists(p):
            clean_specks(p, target_inks=38)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
