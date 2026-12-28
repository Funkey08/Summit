"""Colour contour-line art: real terrain seen from the viewpoint, drawn as stacked contour lines
with hypsometric colour bands between them (a coloured relief map stood on edge), plus flat
map-style glyphs (shrines, houses, trees, animals) placed on real places in perspective.

Geometry: fcast.Scene (copied from Track F's terrain renderer) ray-casts the cached DEM per pixel.
Contours are drawn analytically per pixel (distance to the iso-line = fractional height / gradient),
so they are anti-aliased at any scale; lines closer than ~1.5 px are faded out (index lines survive
longer), which kills moire on steep far faces.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fcast as F  # noqa: E402
from geo import elevation_angle, inverse  # noqa: E402

OUT = os.environ.get("CONTOUR_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/g-contour")


def ramp(stops, h):
    """Piecewise-linear colour ramp: stops [(elev, (r,g,b)), ...] -> (N,3) float."""
    e = np.array([s[0] for s in stops], float)
    c = np.array([s[1] for s in stops], float)
    return np.stack([np.interp(h, e, c[:, k]) for k in range(3)], -1)


def mix(a, b, t):
    t = np.asarray(t, float)
    if t.ndim and t.ndim < np.ndim(a):
        t = t[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def line_cov(f, ss, lw, min_sp=1.5, fade=1.5, mask=None):
    """Coverage (0..1) of iso-lines of field f (lines at integer f) with width lw output px."""
    gy, gx = np.gradient(f)
    g = np.hypot(gx, gy) + 1e-9                      # per ss-pixel
    fr = np.abs(f - np.round(f))
    pd = fr / g                                       # ss px to nearest line
    hw = lw * ss / 2.0
    cov = np.clip(hw + 0.5 - pd, 0, 1)
    sp = 1.0 / g / ss                                 # line spacing, output px
    cov *= np.clip((sp - min_sp) / fade, 0, 1)
    if mask is not None:
        cov *= mask
    return np.nan_to_num(cov)


def sky(H, W, cols, top_frac=0.0, bot_frac=0.75, n_steps=None, smooth=True, ss=3, seed=11):
    """Calm sky. smooth (default, cycle 3): one monotone-cubic gradient through the given colours from top to
    bot_frac (held below), with +-1 LSB dither after the downsample so it never bands. smooth=False keeps the
    old stepped print sky (flat bands; n_steps interpolates the colours into finer steps)."""
    cols = np.array(cols, float)
    if smooth:
        from scipy.interpolate import PchipInterpolator
        tk = np.linspace(0.0, 1.0, len(cols))
        y = np.clip((np.arange(H) / H - top_frac) / (bot_frac - top_frac), 0, 1)
        c = np.stack([PchipInterpolator(tk, cols[:, k])(y) for k in range(3)], -1)
        img = c[:, None, :].repeat(W, 1)
        rng = np.random.default_rng(seed)
        img += rng.uniform(-1.2, 1.2, (H, W, 1)) * ss    # averages to ~0.6 LSB after the ss x ss downsample
        return img
    if n_steps:
        t = np.linspace(0, len(cols) - 1, n_steps)
        cols = np.stack([np.interp(t, np.arange(len(cols)), cols[:, k]) for k in range(3)], -1)
    n = len(cols)
    y = (np.arange(H) / H - top_frac) / (bot_frac - top_frac)
    k = np.clip((y * n).astype(int), 0, n - 1)
    img = cols[k][:, None, :].repeat(W, 1)
    return img


def lift_eye(sc, m):
    sc.h0 += m
    sc.summit_ang = float(elevation_angle(sc.summit_h, sc.d_s, sc.h0))


def ceiling(sc, pts, frac):
    """c4 (poster licence): cut near terrain (nearer than frac x summit distance) above a smooth line [(fx, fy)...]
    to sky, so a near slope stays out of the title corner. The cut edge gets the usual crisp ridge line."""
    H, W = sc.dist.shape
    fx = np.array([p[0] for p in pts]) * W
    fy = np.array([p[1] for p in pts]) * H
    xs = np.arange(W)
    cy = np.interp(xs, fx, fy, left=fy[0], right=-1)
    cy = cy + 0.004 * H * np.sin(xs / W * 23.0)       # a slight hand-drawn wobble, never ruler-straight
    rows = np.arange(H)[:, None]
    cut = (rows < cy[None, :]) & (np.nan_to_num(sc.dist, nan=1e12) < sc.d_s * frac)
    for name in ("dist", "h", "slope", "aspect", "lat", "lon"):
        a = getattr(sc, name)
        a[cut] = np.nan
    print(f"    ceiling cut {cut.mean():.3f} of frame")


def project(sc, lat, lon, h=None):
    az, d = inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    az, d = float(az), float(d)
    da = (az - sc.az_c + 540) % 360 - 180
    x = da * sc.ppx + sc.W / 2
    if h is None:
        h = float(sc.D(np.array([lat]), np.array([lon]))[0])
    ang = float(elevation_angle(h, d, sc.h0))
    y = sc.hy - ang * sc.ppy
    return x, y, d


def render(sc, st, ss, out_size, path, glyphs=(), post=None):
    """st: style dict (palette, lines, sky ...). Returns the PIL image (also saved to path)."""
    H, W = sc.dist.shape
    lite = st.get("lines", os.environ.get("CONTOUR_LINES", "lite")) == "lite"
    st_in = st                                       # peak post() hooks test identity (st is NIGHT)
    if lite:
        # cycle 4 (shared): fewer, lighter lines. No lines in water or the hand-made ground banks; the colour fills
        # carry the image and the contours are only a texture on the mountain itself.
        st = dict(st)
    terr = ~np.isnan(sc.dist)
    h = np.nan_to_num(sc.h, nan=0.0).astype(np.float64)
    dist = np.nan_to_num(sc.dist, nan=sc.dmax).astype(np.float64)
    step = st["step"]
    band = np.floor(h / step)
    hb = (band + 0.5) * step
    col = ramp(st["hyps"], hb)                       # stepped hypsometric tint
    # c5: on snow the band steps read as stripes: snow (judged on the day ramp, so night snow counts too) takes the
    # smooth ramp colour instead of the stepped band
    hyc = ramp(st.get("snow_hyps", st["hyps"]), hb)
    snow_w0 = np.clip((hyc.min(axis=-1) - 185.0) / 25.0, 0, 1) * (terr if st.get("snow_nolines", True) else 0)
    del hyc
    if snow_w0.any():
        col = mix(col, ramp(st["hyps"], h), snow_w0)
    # a little light/shade tint so forms read (shade leans to the shade hue, light to the light hue)
    lam = F.light(sc, st["sun_az"], st["sun_alt"])
    lam = np.clip(lam, -0.2, 1.0)
    l0 = st.get("lam_mid", 0.65)
    t = np.clip((l0 - lam) / l0, 0, 1) * st.get("shade_amt", 0.35)
    col = mix(col, st["shade"], t)
    t2 = np.clip((lam - l0) / (1 - l0), 0, 1) * st.get("light_amt", 0.25)
    col = mix(col, st["light"], t2)
    # water
    wat = np.zeros_like(terr)
    if sc.lake is not None:
        sl = np.nan_to_num(sc.slope, nan=90)
        w0 = terr & (np.abs(h - sc.lake) < st.get("lake_tol", 4.0))
        print(f"    water raw {w0.mean():.3f}, slope-ok {(w0 & (sl < st.get('lake_slope', 5.0))).mean():.3f}, "
              f"bottom-row h {np.percentile(h[-5:][terr[-5:]], [5, 50, 95]) if terr[-5:].any() else None}")
        wat = terr & (np.abs(h - sc.lake) < st.get("lake_tol", 4.0)) & (sl < st.get("lake_slope", 5.0)) & (dist < st.get("lake_max_m", 6000))
        from scipy import ndimage as ndi
        wat = ndi.binary_opening(wat, iterations=2) & terr
        lab, n = ndi.label(wat)
        if n:                                          # keep the big water bodies only
            sz = np.bincount(lab.ravel())
            sz[0] = 0
            wat = (sz > 0.002 * H * W)[lab]
        print(f"    water {wat.mean():.3f} of frame")
        col[wat] = st["water"]
    sr = st.get("snowrule")
    if sr:
        # glaciers and snowfields: gentle ground above a height goes white whatever its band (steep rock stays)
        sl2 = np.nan_to_num(sc.slope, nan=90)
        sn = terr & (h > sr[0]) & (sl2 < sr[1])
        if st.get("snow_smooth"):
            # box vote + drop small islands and holes: snowfields read as calm planes, not camouflage blobs
            from scipy import ndimage as ndi
            k = max(3, int(st["snow_smooth"] * W))
            sn = (ndi.uniform_filter(sn.astype(np.float32), k) > 0.5) & terr
            for inv in (False, True):
                m_ = ~sn & terr if inv else sn
                lab_, n_ = ndi.label(m_)
                if n_:
                    sz_ = np.bincount(lab_.ravel())
                    sz_[0] = 0
                    small = (sz_ < st.get("snow_min", 0.002) * H * W)[lab_] & m_
                    sn = (sn & ~small) if not inv else (sn | small)
        col[sn] = mix(col[sn], np.array(sr[2], float), sr[3] if len(sr) > 3 else 0.85)
    cap = st.get("snowcap")
    if cap:
        # a calm white cap: snow above a line that rises and falls in a few broad cosine tongues across the frame
        # (screen x), so it reads at thumbnail size with no spikes; a soft 2-step edge avoids a cut-out look
        xs = np.arange(W) / W
        line = np.full(W, float(cap["h"]))
        dip = np.zeros(W)
        for per, ph, amp in cap.get("waves", []):
            if cap.get("mode") == "sines":       # sum of plain sines: uneven, broad, never pointed
                dip += amp * np.sin(2 * np.pi * (xs - ph) / per)
            else:
                dip = np.maximum(dip, amp * (0.5 + 0.5 * np.cos(2 * np.pi * (xs - ph) / per)) ** 2)
        if cap.get("mode") == "sines":
            dip = np.maximum(dip, 0.0)               # tongues only reach DOWN; between them the edge follows a contour
        line = line - dip
        over = h - line[None, :]
        m1 = terr & (over > 0) & (dist > sc.d_s * cap.get("dmin", 0.5))
        m2 = terr & (over > -cap.get("edge", 60)) & ~m1 & (dist > sc.d_s * cap.get("dmin", 0.5))
        c = np.array(cap["col"], float)
        col[m1] = mix(col[m1], c, cap.get("amt", 0.92))
        col[m2] = mix(col[m2], c, cap.get("amt", 0.92) * 0.55)
        snow_mask = m1 | m2
    else:
        snow_mask = None
    rr = st.get("rockrule")
    if rr:
        # steep walls above a height stay bare rock (darker, cooler) inside the snow bands
        from scipy import ndimage as ndi
        sl2 = ndi.uniform_filter(np.nan_to_num(sc.slope, nan=0).astype(np.float32), max(3, int(rr[4] * W)))
        rk = terr & (h > rr[0]) & (sl2 > rr[1])
        if len(rr) > 5 and rr[5]:
            # close notches/holes in the rock face (a snow knob left at the pyramid's edge read as a stray disc)
            rk = ndi.binary_closing(rk, iterations=int(rr[5] * W / 2560.0)) & terr & (h > rr[0])
        col[rk] = mix(col[rk], np.array(rr[2], float), rr[3])
    cn = st.get("calm_near")
    if cn:
        # calm a bright mass nearer than the summit (Everest's Nuptse/West Shoulder): pull it toward one mid tone so the
        # hero pyramid keeps the strongest value contrast (lower contrast, smaller visual share)
        m = terr & (dist < sc.d_s * cn["frac"]) & (h > cn["h_min"])
        col[m] = mix(col[m], np.array(cn["col"], float), cn["amt"])
    hero = st.get("hero")
    if hero:
        # c4 (Half Dome): the landmark as two calm planes (one lit, one shaded, by a smoothed sun term) inside a radius
        # of its summit; the rest of the rock is pulled toward one quiet tone so the hero has the strongest contrast
        from scipy import ndimage as ndi
        lat0, lon0 = hero["latlon"]
        la, lo = np.nan_to_num(sc.lat, nan=0.0), np.nan_to_num(sc.lon, nan=0.0)
        rr_ = np.hypot((lo - lon0) * math.cos(math.radians(lat0)) * 111320.0, (la - lat0) * 110540.0)
        dome = terr & (rr_ < hero["r"]) & (h > hero["h_min"])
        lam_h = F.light(sc, hero["sun_az"], hero["sun_alt"])
        k_ = max(3, int(hero.get("smooth", 0.012) * W))
        lam_h = ndi.uniform_filter(np.nan_to_num(lam_h).astype(np.float32), k_)
        sp = hero.get("split", "median")
        thr = float(np.median(lam_h[dome])) if (sp == "median" and dome.any()) else float(sp if sp != "median" else 0.5)
        print(f"    hero px {dome.sum()}, split {thr:.2f}")
        lit = dome & (lam_h >= thr)
        shd = dome & ~lit
        fp = hero.get("face_poly")
        if fp:
            # hand-traced face (offsets from the summit pixel in 1280-wide units): shade inside, lit dome outside;
            # both fade in with height (no horizontal cut where the hero region ends)
            from PIL import Image as _I, ImageDraw as _D
            u_ = W / 1280.0
            sx_, sy_ = sc.summit_x * W, sc.summit_y * H
            pm = _I.new("L", (W, H), 0)
            _D.Draw(pm).polygon([(sx_ + a * u_, sy_ + b * u_) for a, b in fp], fill=255)
            inside = np.asarray(pm) > 0
            wl = np.clip((h - hero.get("lit_h", 2050)) / hero.get("lit_fade", 250.0), 0, 1)
            ws = np.clip((h - hero["h_min"]) / 200.0, 0, 1)
            q = hero.get("quiet")
            if q:
                qm = terr & (h > q["h_min"]) & (dist < sc.d_s * q.get("dfar", 3.0))
                col[qm] = mix(col[qm], np.array(q["col"], float), q["amt"])
            a = hero.get("amt", 0.8)
            sm = dome & inside
            lm = dome & ~inside
            col[sm] = mix(col[sm], np.array(hero["shade"], float), a * ws[sm])
            col[lm] = mix(col[lm], np.array(hero["lit"], float), a * wl[lm])
            hero = None
        q = hero.get("quiet") if hero else None
        if q:
            qm = terr & ~dome & (h > q["h_min"]) & (dist < sc.d_s * q.get("dfar", 3.0))
            col[qm] = mix(col[qm], np.array(q["col"], float), q["amt"])
        if hero:
            col[lit] = mix(col[lit], np.array(hero["lit"], float), hero.get("amt", 0.8))
            col[shd] = mix(col[shd], np.array(hero["shade"], float), hero.get("amt", 0.8))
    # c5: snow weight (0..1) so contour lines never stripe a snow cap: explicit cap/snowfield masks plus the hypsometric
    # bands that are already white (all three channels high)
    snow_w = snow_w0.astype(float)
    if snow_mask is not None:
        snow_w = np.maximum(snow_w, m1.astype(float))
        snow_w = np.maximum(snow_w, m2 * 0.6)
    if sr:
        snow_w = np.maximum(snow_w, sn.astype(float))
    if rr:
        snow_w = np.where(rk, 0.0, snow_w)
    snow_w *= terr
    snow_keep = (1.0 - 0.94 * snow_w) if st.get("snow_nolines", True) else 1.0
    # distance haze in a few steps
    hz = np.digitize(dist, np.array(st["haze_km"]) * 1000.0)
    ha = np.array(st["haze_amt"])[hz]
    col = mix(col, st["haze"], ha)
    # contour lines: ordinary, index (every 5th), drawn in a darker (day) / glowing (night) tone of the band
    f = np.where(terr & ~wat, h / step, np.nan)
    fm = np.nan_to_num(f, nan=-1e3)
    ok = (terr & ~wat).astype(float)
    # erode the mask by one pixel so the gradient never straddles an occlusion edge
    okc = ok.copy()
    okc[1:, :] *= ok[:-1, :]
    okc[:-1, :] *= ok[1:, :]
    lu = (out_size[0] / 1280.0) ** 0.6           # slightly heavier lines on the 2560 wallpaper
    c1 = line_cov(fm, ss, st.get("lw", 0.8) * lu, mask=okc)
    c5 = line_cov(fm / 5.0, ss, st.get("lw_index", 1.5) * lu, min_sp=st.get("min_sp_index", 2.5), mask=okc)
    lc = np.clip(col * st["line_mul"] + np.array(st.get("line_add", (0, 0, 0))), 0, 255)
    ic = np.clip(col * st["index_mul"] + np.array(st.get("index_add", (0, 0, 0))), 0, 255)
    a1 = c1 * st.get("line_alpha", 0.85)
    if lite:
        # the mountain only: index lines fade in above ~45% of the visible relief, intermediates only on the hero's
        # upper slopes (top ~30%); both one tone off their fill instead of dark ink
        hv = h[terr]
        hlo = float(np.percentile(hv, 10)) if hv.size else 0.0
        rel = max(1.0, sc.summit_h - hlo)
        q = (h - hlo) / rel
        near_ok = (dist > sc.d_s * st.get("line_dmin", 0.45)).astype(float)
        m_idx = np.clip((q - st.get("idx_q", 0.42)) / 0.1, 0, 1) * near_ok
        m_int = np.clip((q - st.get("int_q", 0.68)) / 0.08, 0, 1) * near_ok
        night = st.get("line_mul", 0.7) > 1.0
        lc = np.clip(col * (1.10 if night else 0.90) + (np.array((6, 8, 14)) if night else 0), 0, 255)
        ic = np.clip(col * (1.18 if night else 0.84) + (np.array((10, 12, 20)) if night else 0), 0, 255)
        a1 = c1 * m_int * st.get("lite_int_alpha", 0.45)
        c5 = c5 * m_idx
        st = dict(st, sub=False, index_alpha=st.get("lite_idx_alpha", 0.6))
    if st.get("sub", True):
        # form lines at a quarter step, only where they are far apart (near ground), so close slopes still read
        c4 = line_cov(fm * 4.0, ss, st.get("lw", 0.8) * lu * 0.8, min_sp=st.get("sub_min_sp", 7.0), fade=4.0, mask=okc)
        a1 = np.maximum(a1, c4 * st.get("line_alpha", 0.85) * 0.6)
    a1 = a1 * snow_keep
    c5 = c5 * snow_keep
    col = mix(col, lc, a1)
    col = mix(col, ic, c5 * st.get("index_alpha", 0.95))
    # occlusion edges (a near ridge in front of far ground) and the skyline: one crisp ridge line
    up = np.vstack([np.full((1, W), np.nan), sc.dist[:-1]])
    occ = terr & (np.isnan(up) | (np.nan_to_num(up, nan=1e9) > dist * st.get("occ_ratio", 1.35) + st.get("occ_add", 300)))
    if st.get("ridge_hmin") is not None:            # c4: no ridge strokes on the low shore flats (stray wandering lines)
        occ &= h > st["ridge_hmin"]
    k = max(1, int(round(st.get("ridge_w", 1.2) * ss)))
    occ2 = occ.copy()
    for i in range(1, k):
        occ2[i:] |= occ[:-i]
    rc = np.clip(col * st.get("ridge_mul", 0.6) + np.array(st.get("ridge_add", (0, 0, 0))), 0, 255)
    col = np.where(occ2[..., None], rc, col)
    # water lines: even steps of log-distance read as calm ripple rows
    if wat.any() and not lite:
        fw = np.log(dist) * st.get("water_k", 16.0)
        cw = line_cov(fw, ss, st.get("water_lw", 0.7), min_sp=3.0, fade=2.0, mask=wat.astype(float))
        col = mix(col, st["water_line"], cw * st.get("water_alpha", 0.6))
    # sky
    sk = sky(H, W, st["sky"], 0.0, st.get("sky_bot", 0.62), st.get("sky_steps"), st.get("sky_smooth", True), ss)
    col = np.where(terr[..., None], col, sk)
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    del col, sk, lam, t, t2, f, fm, c1, c5
    dr = ImageDraw.Draw(img)
    if st.get("stars"):
        rng = np.random.default_rng(st.get("seed", 7))
        sky_m = ~terr
        for _ in range(st["stars"]):
            x, y = int(rng.uniform(0, W)), int(rng.uniform(0, H * 0.55))
            if not sky_m[y, x] or (x < 0.45 * W and y < 0.3 * H and rng.random() < 0.6):
                continue
            r = ss * rng.choice([0.5, 0.7, 0.9, 1.3], p=[0.45, 0.3, 0.17, 0.08])
            dr.ellipse([x - r, y - r, x + r, y + r], fill=st.get("star", (250, 244, 220)))
    if st.get("moon"):
        mx, my, mr = st["moon"]
        mx, my, mr = mx * W, my * H, mr * ss * out_size[0] / 1280.0
        for i, c in enumerate(st.get("moon_rings", [])):
            rr = mr * (2.6 - 0.5 * i)
            dr.ellipse([mx - rr, my - rr, mx + rr, my + rr], fill=c)
        dr.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=st.get("moon_col", (250, 244, 220)))
    if post:
        saved = st_in.get("bank_line", "__none__")
        if lite:
            st_in["bank_line"] = None                # PIL draws nothing for fill=None: banks keep fills, lose lines
        try:
            img = post(img, sc, st_in, ss, terr, wat)
        finally:
            if saved == "__none__":
                st_in.pop("bank_line", None)
            else:
                st_in["bank_line"] = saved
    from glyphs import draw_glyphs
    ug = ss * out_size[0] / 1280.0              # glyph scale: same share of the frame at any output size
    img = draw_glyphs(img, sc, st_in, ug, glyphs, terr, wat)
    img = img.resize(out_size, Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    print("wrote", path)
    return img
