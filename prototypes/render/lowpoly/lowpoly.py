"""Low-poly posters from the real terrain.

The DEM is ray-cast from the app's viewpoint into depth bands (bands.py, copied from the silhouette method). Each band
is cut into a jittered triangle mesh in screen space (big triangles on far ranges, small ones on the summit's band),
each triangle takes ONE flat colour from the mean ground normal under it lit by a designed sun or moon, snow per
facet from the DEM snow flags (altitude + slope), and the band's skyline is simplified into straight facet edges.
Atmospheric value steps per band; one smooth sky gradient with +-1 LSB dither. No outlines.

    nice uv run --with numpy --with pillow python lowpoly.py fuji [noon|night|dusk|all]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

from peaks import PEAKS

FW, FH = 1600.0, 900.0
SCRATCH = "/Users/fmava/.hermes/cache/scratch/summit-night/F-lowpoly"
OUT = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-lowpoly"


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float64)


def mix(a, b, t):
    return np.asarray(a, np.float64) * (1 - t) + np.asarray(b, np.float64) * t


def load(pid):
    with open(os.path.join(SCRATCH, f"{pid}-bands.json")) as f:
        d = json.load(f)
    z = np.load(os.path.join(SCRATCH, f"{pid}-bands.npz"))
    return d, z["N"], z["SN"]


def dp(pts, tol):
    """Douglas-Peucker on a polyline (list of (x, y))."""
    pts = np.asarray(pts, np.float64)
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        ab = b - a
        L = math.hypot(*ab) or 1.0
        seg = pts[i + 1:j]
        dist = np.abs(ab[0] * (seg[:, 1] - a[1]) - ab[1] * (seg[:, 0] - a[0])) / L
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return pts[keep]


def light_vec(az, alt):
    a, e = math.radians(az), math.radians(alt)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


class View:
    def __init__(self, W, H, x0, y0, s, ss=2):
        self.W, self.H, self.x0, self.y0, self.s, self.ss = W, H, x0, y0, s, ss

    def P(self, x, y):
        k = self.s * self.ss
        return ((x - self.x0) * k, (y - self.y0) * k)


def crop_for(d, W, H, frac_x, zoom, y0):
    s = H / FH * zoom
    vis_w = W / s
    x0 = float(np.clip(d["summit"]["x"] - frac_x * vis_w, 0, FW - vis_w))
    return x0, float(y0), s


def mesh(x0, x1, y0, y1, cell, seed, aspect=0.8):
    """Jittered triangle grid covering [x0,x1]x[y0,y1] in frame coords; returns list of triangles (3x2)."""
    rng = np.random.default_rng(seed)
    ch = cell * aspect
    nx = int(math.ceil((x1 - x0) / cell)) + 2
    ny = int(math.ceil((y1 - y0) / ch)) + 2
    gx = x0 - cell + np.arange(nx)[None, :] * cell + np.zeros((ny, 1))
    gy = y0 - ch + np.arange(ny)[:, None] * ch + np.zeros((1, nx))
    gx = gx + (np.arange(ny)[:, None] % 2) * cell * 0.5
    gx = gx + rng.uniform(-0.3, 0.3, gx.shape) * cell
    gy = gy + rng.uniform(-0.3, 0.3, gy.shape) * ch
    tris = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b = (gx[j, i], gy[j, i]), (gx[j, i + 1], gy[j, i + 1])
            c, e = (gx[j + 1, i], gy[j + 1, i]), (gx[j + 1, i + 1], gy[j + 1, i + 1])
            if j % 2 == 0:
                tris += [(a, b, c), (b, e, c)]
            else:
                tris += [(a, b, e), (a, e, c)]
    return np.array(tris)


def box(a, r):
    """Box mean of a 2-D array with radius r (cumsum, edges clamped)."""
    if r <= 0:
        return a
    p = np.pad(a, r, mode="edge").astype(np.float64)
    c = np.cumsum(np.cumsum(p, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    k = 2 * r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def facet_stats(tris, Nb, SNb, snow_blur=0, normal_blur=0):
    """Mean normal and snow fraction per triangle from the band's per-pixel arrays (rows = 2 per frame px)."""
    nrow, nc = SNb.shape
    snow_px = (SNb == 2).astype(np.float64)
    if snow_blur or normal_blur:
        data = (SNb > 0).astype(np.float64)
    if snow_blur:
        snow_px = box(snow_px, snow_blur) / np.maximum(box(data, snow_blur), 1e-3)
    if normal_blur:
        den = np.maximum(box(data, normal_blur), 1e-3)
        Nb = np.stack([box(Nb[i].astype(np.float64) * data, normal_blur) / den for i in range(3)])
    ids = Image.new("I", (nc, nrow), 0)
    dr = ImageDraw.Draw(ids)
    for k, t in enumerate(tris):
        dr.polygon([(x + 1.5, y * 2.0) for x, y in t], fill=k + 1)
    idv = np.asarray(ids, np.int64).ravel()
    ok = (SNb.ravel() > 0) & (idv > 0)
    idv = idv[ok]
    n = len(tris) + 1
    cnt = np.bincount(idv, minlength=n).astype(np.float64)
    nn = [np.bincount(idv, weights=Nb[i].ravel()[ok].astype(np.float64), minlength=n) for i in range(3)]
    sn = np.bincount(idv, weights=snow_px.ravel()[ok], minlength=n)
    nv = np.stack(nn, 1)[1:] / np.maximum(cnt[1:, None], 1)
    nv /= np.maximum(np.linalg.norm(nv, axis=1, keepdims=True), 1e-6)
    return nv, sn[1:] / np.maximum(cnt[1:], 1), cnt[1:]


def sky_rgb(W, H, stops, seed, glow=None):
    """One monotone gradient (top -> horizon) eased, +-1 LSB dither. stops: (top, mid, bottom, y_bottom_frac)."""
    top, bot, ybot, gam = stops
    y = np.arange(H)[:, None] / max(1, ybot * H)
    t = np.clip(y, 0, 1) ** gam
    rgb = mix(hexc(top)[None, None, :], hexc(bot)[None, None, :], t[..., None]) * np.ones((1, W, 1))
    if glow is not None:
        gx, gy, gr, gc, ga = glow
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot(xx - gx, yy - gy) / gr
        a = np.clip(1 - r, 0, 1) ** 2 * ga
        rgb = mix(rgb, hexc(gc)[None, None, :], a[..., None])
    rng = np.random.default_rng(seed)
    rgb = rgb + rng.uniform(-1.0, 1.0, rgb.shape)
    return rgb


def render(pid, tod, W, H, frac_x, zoom, ytop, out, ss=2):
    cf = PEAKS[pid]
    pal = cf["pal"][tod]
    d, N, SN = load(pid)
    x0, y0, s = crop_for(d, W, H, frac_x, zoom, ytop)
    v = View(W, H, x0, y0, s, ss)
    vis_w, vis_h = W / s, H / s
    WW, HH = W * ss, H * ss
    lay = d["layers"]
    nb = len(lay)
    L = light_vec(*cf["light"][tod])
    # sky (at output size, dithered) and an undithered 2x copy for land edge blending
    moon = cf.get("moon") if tod == "night" else None
    glow = None
    if moon:
        mx, my = v.P(moon[0], moon[1])
        glow = (mx / ss, my / ss, moon[2] * pal.get("glow_r", 9.0) * s, pal["glow"], pal.get("glow_a", 0.35))
    sky = sky_rgb(W, H, (pal["sky_top"], pal["sky_bot"], pal.get("sky_y", (cf["sky_y"] - y0) * s / H),
                         pal.get("sky_gam", 0.85)), 3, glow)
    land = Image.fromarray(np.clip(np.repeat(np.repeat(sky, ss, 0), ss, 1), 0, 255).astype(np.uint8))
    mask = Image.new("L", (WW, HH), 0)
    dl, dm = ImageDraw.Draw(land), ImageDraw.Draw(mask)
    if moon:
        mx, my = v.P(moon[0], moon[1])
        r = moon[2] * s * ss
        dl.ellipse([mx - r, my - r, mx + r, my + r], fill=tuple(int(c) for c in hexc(pal["moon"])))
        dm.ellipse([mx - r, my - r, mx + r, my + r], fill=255)
    haze_c = hexc(pal["haze"])
    skip = cf.get("skip_near", 0)
    for b in range(nb - skip):
        km = sum(lay[b]["km"]) / 2
        bc = cf["bands"][b] if b < len(cf["bands"]) else cf["bands"][-1]
        ridge = np.array(lay[b]["ridge"], np.float64)
        xs = np.arange(len(ridge)) * (FW / (len(ridge) - 1))
        sel = (xs >= x0 - 40) & (xs <= x0 + vis_w + 40)
        pts = dp(list(zip(xs[sel], ridge[sel])), bc["tol"])
        top = float(pts[:, 1].min())
        if top > y0 + vis_h:
            continue
        y_bot = min(FH, y0 + vis_h + 10)
        tris = mesh(x0 - 30, x0 + vis_w + 30, top - 5, y_bot, bc["cell"], 11 + b, bc.get("aspect", 0.8))
        nv, snf, cnt = facet_stats(tris, N[b], SN[b], bc.get("snow_blur", 0), bc.get("normal_blur", 0))
        # facets with no data take the band's mean normal
        have = cnt > 0
        mean_n = nv[have].mean(0) if have.any() else np.array([0, 0, 1.0])
        nv[~have] = mean_n / np.linalg.norm(mean_n)
        lam = np.clip(nv @ L, 0, 1)
        lam = np.round(lam * bc.get("steps", 6)) / bc.get("steps", 6)
        calm = bc.get("calm")
        lam_calm = None
        if calm:
            # bare ground as one or two calm planes: light from heavily smoothed normals, few value steps, and a
            # small seeded per-facet tilt so the facets still read
            nv2, _, cnt2 = facet_stats(tris, N[b], SN[b], 0, calm["blur"])
            nv2[cnt2 <= 0] = mean_n / np.linalg.norm(mean_n)
            l2 = np.clip(nv2 @ L, 0, 1)
            if "lo" in calm:
                l2 = np.clip((l2 - calm["lo"]) / (calm["hi"] - calm["lo"]), 0, 1)
            l2 = np.round(l2 * calm["steps"]) / calm["steps"]
            l2 = l2 * calm.get("span", 1.0) + calm.get("base", 0.0)
            lam_calm = np.clip(l2 + np.random.default_rng(51 + b).uniform(-1, 1, len(tris)) * calm.get("jit", 0.03),
                               0, 1)
            calm_y = np.interp(tris[:, :, 0].mean(1), calm.get("xs", [0, FW]), calm.get("ys", [-1e9, -1e9]))
        cy = tris[:, :, 1].mean(1)
        haze = bc["haze"]
        mats = pal["mats"]
        sn_lo, sn_hi = cf.get("snow_ramp", (0.3, 0.75))
        sn_steps = cf.get("snow_steps", 3)
        img_poly = []
        fj = np.random.default_rng(31 + b).uniform(-1, 1, len(tris)) * bc.get("forest_jit", 0.0)
        sqz = bc.get("squash")
        # optional: press a near band toward the frame bottom (draw-time only; stats stay at true positions)
        sq = (lambda y, s_=sqz: s_[0] + (y - s_[0]) * s_[1]) if sqz else (lambda y: y)
        cap = bc.get("cap")
        if bc.get("snow_pairs") and not cap:
            # share one snow value per mesh cell (two triangles): the cap edge steps in quads, not a row of teeth
            n2 = len(snf) // 2 * 2
            snf = snf.copy()
            snf[:n2] = np.repeat(snf[:n2].reshape(-1, 2).mean(1), 2)
        if cap:
            # snow by shape, not per-pixel flags: a summit cap down to a (jittered) line, minus the steepest facets
            # (rock ribs), plus a mantle a fixed depth under the skyline (ridges and shoulders), in big runs
            cx = tris[:, :, 0].mean(1)
            sky_y = np.interp(cx, pts[:, 0], pts[:, 1])
            depth = cy - sky_y
            crng = np.random.default_rng(41 + b)
            cj = crng.uniform(-1, 1, len(tris)) * cap.get("jit", 0.0)
            cap_line = np.interp(cx, cap["xs"], cap["ys"])
            wa, wp = cap.get("wave", (0.0, 60.0))
            wave = wa * (np.sin(cx / wp * 6.283 + 1.3) + 0.5 * np.sin(cx / (wp * 0.43) * 6.283 + 0.4))
            cap_line = cap_line + wave
            in_cap = cy + cj < cap_line
            steep = nv[:, 2] < cap.get("steep", -1.0)
            md = np.interp(cx, cap["mxs"], cap["mdepth"])
            mant = (md > 0) & (depth + cj * 0.5 - wave * 0.4 < md)
            snf = np.where((in_cap & ~steep) | mant, 1.0, 0.0)
            if cap.get("pairs", True):
                # decide per mesh cell (two triangles) so snow edges step in quads, not rows of teeth
                n2 = len(snf) // 2 * 2
                pm = snf[:n2].reshape(-1, 2).mean(1)
                snf[:n2] = np.repeat((pm >= 0.5).astype(float), 2)
        for k, t in enumerate(tris):
            if t[:, 1].max() < top - 2:
                continue
            base_m = mats["forest"] if (bc.get("forest_y") is not None and cy[k] + fj[k] > bc["forest_y"]) \
                else mats[bc["mat"]]
            is_snow = bc.get("snow", True) and snf[k] > sn_lo
            lk = lam_calm[k] if (lam_calm is not None and not is_snow and cy[k] > calm_y[k]) else lam[k]
            c = mix(hexc(base_m[0]), hexc(base_m[1]), lk)
            if is_snow:
                m = mats["snow"]
                cs_ = mix(hexc(m[0]), hexc(m[1]), lam[k] ** m[2])
                w = np.clip((snf[k] - sn_lo) / (sn_hi - sn_lo), 0, 1)
                w = np.round(w * sn_steps) / sn_steps
                c = mix(c, cs_, w)
            c = mix(c, haze_c, haze)
            img_poly.append(([v.P(x, sq(y)) for x, y in t], tuple(int(round(q)) for q in c)))
        band_img = Image.new("RGB", (WW, HH))
        bd = ImageDraw.Draw(band_img)
        for poly, col in img_poly:
            bd.polygon(poly, fill=col, outline=col)
        bm = Image.new("L", (WW, HH), 0)
        poly = [v.P(x, sq(y)) for x, y in pts] + [v.P(pts[-1, 0], FH + 60), v.P(pts[0, 0], FH + 60)]
        ImageDraw.Draw(bm).polygon(poly, fill=255)
        land.paste(band_img, (0, 0), bm)
        mask.paste(255, (0, 0), bm)
    if cf.get("lake"):
        land, mask = lake(cf["lake"], pal, v, land, mask, tod)
    if cf.get("belt"):
        belt(cf["belt"], pal, v, land, mask)
    if cf.get("bank"):
        bank(cf["bank"], pal, v, land, mask, tod)
    if tod == "night" and cf.get("windows"):
        windows(cf["windows"], pal, v, land)
    small = np.asarray(land.resize((W, H), Image.LANCZOS), np.float64)
    a = np.asarray(mask.resize((W, H), Image.BILINEAR), np.float64)[..., None] / 255.0
    outimg = np.where(a > 0.0, small, sky)
    if tod == "night":
        outimg = stars(outimg, a[..., 0], int(cf.get("nstars", 120) * (W * H) / (1280 * 820)), H, pal)
    Image.fromarray(np.clip(np.round(outimg), 0, 255).astype(np.uint8)).save(out)
    return out


def lake(lk, pal, v, land, mask, tod):
    """Flat lake below the far shore: the land above mirrored about the shore line (squeezed), tinted to water."""
    arr = np.asarray(land, np.float64).copy()
    HH, WW = arr.shape[:2]
    sy = int(round(v.P(0, lk["shore"])[1]))
    ys = np.arange(sy, HH)
    src = np.clip(sy - 1 - ((ys - sy) / lk["squeeze"]).astype(int), 0, HH - 1)
    refl = arr[src]
    wc = hexc(pal["water"])
    t = np.clip(lk["tint"] + (ys - sy) / (HH - sy + 1) * lk.get("tint_grow", 0.25), 0, 1)[:, None, None]
    refl = mix(refl, wc[None, None, :], t)
    # a few calm horizontal ripple lines (flat breaks in the mirror, 1 px at output)
    rng = np.random.default_rng(4)
    for _ in range(lk.get("ripples", 0)):
        yy = int(rng.uniform(sy + 6, HH - 4)) - sy
        x_a = rng.uniform(0, WW * 0.9)
        ln = rng.uniform(0.04, 0.13) * WW
        x_b = int(min(WW, x_a + ln))
        refl[yy:yy + v.ss, int(x_a):x_b] = mix(refl[yy:yy + v.ss, int(x_a):x_b], hexc(pal["ripple"]), 0.5)
    arr[sy:] = refl
    m = np.asarray(mask).copy()
    m[sy:] = 255
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), Image.fromarray(m)


def belt(bt, pal, v, land, mask):
    """A faceted cloud belt at its real height: lumpy straight-edged top (lit), flat shaded underside."""
    rng = np.random.default_rng(bt.get("seed", 3))
    x_a, x_b = v.x0 - 30, v.x0 + v.W / v.s + 30
    xs = np.linspace(x_a, x_b, bt["n"])
    tops = bt["y"] - np.abs(np.sin(np.arange(len(xs)) * 1.7 + rng.uniform(0, 6))) * bt["amp"] \
        - rng.uniform(0, 0.5, len(xs)) * bt["amp"]
    bot = bt["y"] + bt["h"]
    mids = bt["y"] + bt["h"] * 0.45 + rng.uniform(-1, 1, len(xs)) * bt["h"] * 0.12
    lit, sh = hexc(pal["belt"][0]), hexc(pal["belt"][1])
    d, dm = ImageDraw.Draw(land), ImageDraw.Draw(mask)
    for i in range(len(xs) - 1):
        quads = [
            ([(xs[i], tops[i]), (xs[i + 1], tops[i + 1]), (xs[i + 1], mids[i + 1])], 0.0 if tops[i] < tops[i + 1] else 0.12),
            ([(xs[i], tops[i]), (xs[i + 1], mids[i + 1]), (xs[i], mids[i])], 0.25),
            ([(xs[i], mids[i]), (xs[i + 1], mids[i + 1]), (xs[i + 1], bot)], 0.55),
            ([(xs[i], mids[i]), (xs[i + 1], bot), (xs[i], bot)], 0.75),
        ]
        for pts, t in quads:
            c = tuple(int(q) for q in mix(lit, sh, t))
            poly = [v.P(x, y) for x, y in pts]
            d.polygon(poly, fill=c, outline=c)
            dm.polygon(poly, fill=255)


def bank(bk, pal, v, land, mask, tod):
    """Near shore: one low faceted strip along the frame bottom."""
    rng = np.random.default_rng(bk.get("seed", 2))
    bot = FH + 60
    d = ImageDraw.Draw(land)
    dm = ImageDraw.Draw(mask)
    cl, cs = hexc(pal["bank"][0]), hexc(pal["bank"][1])
    if bk.get("varied"):
        # uneven segment widths, a slow swell plus small breaks along the top, and quiet per-facet shading
        # (no repeated dark tooth per segment, which read as a border pattern)
        xa, xb = v.x0 - 20, v.x0 + v.W / v.s + 20
        w = rng.uniform(0.5, 1.6, int(bk["n"] * 1.4))
        xs = xa + np.concatenate([[0], np.cumsum(w)]) / w.sum() * (xb - xa)
        u = (xs - xa) / (xb - xa)
        ys = (bk["y"] + np.linspace(bk.get("tilt", 0), 0, len(xs))
              - bk.get("swell", 0) * np.sin(u * math.pi * 1.3 + bk.get("phase", 0.8)) ** 2
              + rng.uniform(-1, 1, len(xs)) * bk["amp"] * 0.6)
        for i in range(len(xs) - 1):
            xm = xs[i] + (xs[i + 1] - xs[i]) * rng.uniform(0.35, 0.65)
            ym = max(ys[i], ys[i + 1]) + bk["amp"] * rng.uniform(1.6, 3.2)
            k = 0.5 + 0.5 * math.tanh((ys[i] - ys[i + 1]) / 2.0)
            tris = ((xs[i], ys[i]), (xs[i + 1], ys[i + 1]), (xm, ym)), \
                   ((xs[i], ys[i]), (xm, ym), (xs[i], bot)), \
                   ((xs[i + 1], ys[i + 1]), (xm, ym), (xs[i + 1], bot)), \
                   ((xs[i], bot), (xm, ym), (xs[i + 1], bot))
            shs = (0.15 + 0.35 * k, 0.5 + rng.uniform(-0.04, 0.04), 0.56 + rng.uniform(-0.04, 0.04),
                   0.56 + rng.uniform(-0.03, 0.03))
            for tri, sh in zip(tris, shs):
                c = tuple(int(q) for q in mix(cl, cs, sh))
                poly = [v.P(x, y) for x, y in tri]
                d.polygon(poly, fill=c, outline=c)
                dm.polygon(poly, fill=255)
        return
    xs = np.linspace(v.x0 - 20, v.x0 + v.W / v.s + 20, bk["n"])
    ys = bk["y"] + rng.uniform(-1, 1, len(xs)) * bk["amp"] + np.linspace(bk.get("tilt", 0), 0, len(xs))
    for i in range(len(xs) - 1):
        xm = (xs[i] + xs[i + 1]) / 2
        ym = max(ys[i], ys[i + 1]) + bk["amp"] * 1.5
        t1 = [v.P(xs[i], ys[i]), v.P(xs[i + 1], ys[i + 1]), v.P(xm, ym)]
        t2 = [v.P(xs[i], ys[i]), v.P(xm, ym), v.P(xs[i], bot)]
        t3 = [v.P(xs[i + 1], ys[i + 1]), v.P(xm, ym), v.P(xs[i + 1], bot)]
        t4 = [v.P(xs[i], bot), v.P(xm, ym), v.P(xs[i + 1], bot)]
        k = 0.5 + 0.5 * math.tanh((ys[i] - ys[i + 1]) / 3.0)
        for tri, sh in ((t1, 0.1 + 0.5 * k), (t2, 0.75), (t3, 0.55), (t4, 0.9)):
            c = tuple(int(q) for q in mix(cl, cs, sh))
            d.polygon(tri, fill=c, outline=c)
            dm.polygon(tri, fill=255)


def windows(spec, pal, v, land):
    rng = np.random.default_rng(spec.get("seed", 9))
    d = ImageDraw.Draw(land)
    arr = np.asarray(land)
    for _ in range(spec["n"]):
        x = rng.uniform(spec["x0"], spec["x1"])
        y = spec["y"] + rng.uniform(-1, 1) * spec["dy"]
        px, py = v.P(x, y)
        r = spec["r"] * v.ss * v.s / (820.0 / FH)  # same size relative to the frame at app and wallpaper size
        c = pal["window"] if rng.random() > 0.3 else pal.get("window2", pal["window"])
        wc = hexc(c)
        if spec.get("refl"):
            # one continuous fading warm streak straight down in the water (no ladder of bars)
            sy = int(round(v.P(0, spec["refl"])[1]))
            y_m = sy + (sy - py)
            ln = spec.get("refl_len", 10.0) * v.ss * v.s / (820.0 / FH) * rng.uniform(0.6, 1.2)
            for j in range(int(ln)):
                yy = int(y_m - r + j)
                if 0 <= yy < arr.shape[0] and 0 <= int(px) < arr.shape[1]:
                    bg = arr[yy, int(px)].astype(np.float64)
                    col = mix(bg, wc, 0.75 * (1 - j / ln))
                    d.line([(px - r * 0.6, yy), (px + r * 0.6, yy)], fill=tuple(int(q) for q in col))
        d.rectangle([px - r, py - r * 0.8, px + r, py + r * 0.8], fill=tuple(int(q) for q in wc))


def stars(img, a, n, H, pal):
    rng = np.random.default_rng(21)
    out = img.copy()
    Wd = img.shape[1]
    for _ in range(n):
        x, y = int(rng.uniform(4, Wd - 4)), int(rng.uniform(4, H * pal.get("star_h", 0.42)))
        if a[y, x] > 0:
            continue
        b = rng.uniform(0.25, 0.8) * pal.get("star_gain", 1.0) * (1 - y / (H * pal.get("star_fade", 0.5)))
        if b <= 0:
            continue
        b = min(b, 1.0)
        out[y, x] = mix(out[y, x], hexc(pal["star"]), b)
        if rng.random() < pal.get("star_big", 0.12):
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                out[y + dy, x + dx] = mix(out[y + dy, x + dx], hexc(pal["star"]), b * 0.5)
    return out


def run(pid, which):
    cf = PEAKS[pid]
    os.makedirs(os.path.join(SCRATCH, "out"), exist_ok=True)
    import time
    res = []
    for tod in which:
        t0 = time.time()
        if tod == "wall":
            p = render(pid, cf["wall_tod"], 2560, 1600, cf["wall_frac"], cf["wall_zoom"], cf["wall_y0"],
                       os.path.join(SCRATCH, "out", f"{pid}-wall.png"))
        else:
            p = render(pid, tod, 1280, 820, cf["app_frac"], cf["app_zoom"], cf["app_y0"],
                       os.path.join(SCRATCH, "out", f"{pid}-{tod}.png"))
        res.append((p, round(time.time() - t0, 1)))
        print(p, res[-1][1], "s")
    return res


if __name__ == "__main__":
    pid = sys.argv[1]
    which = sys.argv[2:] or ["noon", "night", "wall"]
    run(pid, which)
