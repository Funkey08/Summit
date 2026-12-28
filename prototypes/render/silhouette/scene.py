"""Peak configs + generic scene for the silhouette method.

Run:  nice uv run --with numpy --with pillow python render.py fuji matterhorn
"""
import os
import sys
import time
import numpy as np
import silhouette as S
from silhouette import hexc as C, mix

OUT = os.environ.get("SIL_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/f-silhouette")

# ---------------------------------------------------------------- palettes (colour scripts)
# noon: crisp light blues + cool greens (Firewatch daytime key art); night: indigo -> teal,
# moonlit facets; dusk: Firewatch's warm orange horizon against violet layers.
PAL = {
    # eve c1: a warmer Firewatch day: deep teal-blue zenith to a warm cream horizon, teal far ranges
    "noon": dict(sky=["#2a6fae", "#79b4cf", "#f4e2bf"], far=["#a3cbc6", "#80aebb"],
                 lit="#6d86b4", shade="#46598c", skirt="#3b5a72", skirt_sh="#2f4863",
                 snow="#f5f1e8", snow_sh="#bccbe4", near="#2c4f57", bank="#1d3438",
                 water=["#6f9fc4", "#3f6f95"], ripple="#c9e0ee", detail="#16282c",
                 bird="#27404a", cloud="#ffffff", cloud_sh="#d7e4f0", star=None),
    # cycle 6: a designed moonlit night (not the day darkened): ink-blue sky lifting to a pale moon-haze
    # at the horizon, moonlit snow nearly white with periwinkle shade, far ranges light and hazy, near
    # layers deep blue-violet (never black), warm lodge lights as the only warm note
    "night": dict(sky=["#0b1033", "#1f2c66", "#5a6aa6"], far=["#6f7db4", "#55639e"],
                  lit="#3d4a8a", shade="#28316a", skirt="#262f63", skirt_sh="#1d2554",
                  snow="#e4e8fa", snow_sh="#8d97d0", near="#1e2558", bank="#151a42",
                  water=["#2a3672", "#121839"], ripple="#8d9ad6", detail="#0e1232",
                  bird=None, cloud="#6d78b4", cloud_sh="#4f5a96", star="#fbf6e2",
                  moon="#fff4d2", window="#ffb54f"),
    # eve c1: warmer Firewatch dusk: rose mid-sky over an orange horizon, warm far ranges
    "dusk": dict(sky=["#33346c", "#b8708e", "#ffb26a"], far=["#c98e9c", "#a07096"],
                 lit="#7a5f8f", shade="#4c406f", skirt="#3f3a63", skirt_sh="#332f55",
                 snow="#ffd9c8", snow_sh="#a99ac4", near="#2f2c4f", bank="#1a1832",
                 water=["#b0849f", "#4a3c68"], ripple="#f6c8a4", detail="#110f22",
                 bird="#2a2546", cloud="#f8c9a6", cloud_sh="#c896a6", star=None, window="#ffc46b"),
}


def snow_line(xs, ridge, y_line, fingers, rng, amp=(10, 70), every=16.0, wmul=1.0):
    """Snow lower edge: a level line (an altitude) frayed into gully fingers; NaN where none."""
    if fingers:
        ph = rng.uniform(0, 6.3, 3)
        base = y_line + 7 * np.sin(xs / 61.0 + ph[0]) + 4 * np.sin(xs / 23.0 + ph[1])
    else:
        base = np.full_like(ridge, y_line)
    low = base.copy()
    x = xs[0]
    while fingers and x < xs[-1]:
        x += rng.uniform(0.4, 1.6) * every
        w = rng.uniform(2.5, 8.0) * wmul
        a = amp[0] + (amp[1] - amp[0]) * rng.random() ** 2.2
        t = np.clip(1 - np.abs(xs - x) / w, 0, 1)
        low = np.maximum(low, base + a * t ** 1.4)
        if rng.random() < 0.4:      # a second, shorter tine beside it
            x2 = x + rng.uniform(-1, 1) * w * 1.6
            t = np.clip(1 - np.abs(xs - x2) / (w * 0.6), 0, 1)
            low = np.maximum(low, base + 0.5 * a * t ** 1.4)
    low = np.where(low > ridge + 6.0, low, np.nan)
    return low


SCRATCH = "/Users/fmava/.hermes/cache/scratch/summit-night/F-silhouette"


def load_bands(pid):
    """Ray-cast depth bands from bands.py (JSON ridges + npz normal/snow maps)."""
    import json
    with open(os.path.join(SCRATCH, f"{pid}-bands.json")) as f:
        b = json.load(f)
    z = np.load(os.path.join(SCRATCH, f"{pid}-bands.npz"))
    return b, z["N"], z["SN"]


def box(a, ry, rx):
    """Separable box blur (edge-clamped) of a 2-D map, radius ry rows / rx cols."""
    for ax, r in ((0, ry), (1, rx)):
        if r <= 0:
            continue
        p = np.pad(a, [(r, r) if k == ax else (0, 0) for k in range(2)], mode="edge")
        c = np.cumsum(p, axis=ax, dtype=np.float32)
        c = np.concatenate([np.zeros_like(np.take(c, [0], axis=ax)), c], axis=ax)
        n = a.shape[ax]
        a = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), axis=ax) - np.take(c, np.arange(0, n), axis=ax)) / (2 * r + 1)
    return a


def sample(cv, f, ry, r0, r1, mirror_wy=None):
    """Bilinear-sample map f (rows = frame y * ry, cols = frame x + 1.5) on canvas rows r0:r1."""
    yy = cv.yy[r0:r1]
    if mirror_wy is not None:
        yy = 2 * mirror_wy - yy
    xx = (np.arange(cv.w, dtype=np.float32) + 0.5) / cv.s + cv.x0
    fr = np.clip(yy * ry - 0.5, 0, f.shape[0] - 1.001)
    fc = np.clip(xx + 1.5, 0, f.shape[1] - 1.001)
    i0, j0 = fr.astype(np.int64), fc.astype(np.int64)
    ty, tx = (fr - i0)[:, None], (fc - j0)[None, :]
    a, b = f[i0][:, j0], f[i0][:, j0 + 1]
    c, d = f[i0 + 1][:, j0], f[i0 + 1][:, j0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def drop_small(mask, min_cells):
    """Remove islands (and holes) smaller than min_cells map cells: no stray specks."""
    from scipy import ndimage
    m = mask > 0.5
    for val in (True, False):
        src = m if val else ~m
        lab, n = ndimage.label(src)
        if n == 0:
            continue
        size = np.bincount(lab.ravel())
        small = size < min_cells
        small[0] = False
        m = np.where(small[lab], not val, m)
    return m.astype(np.float32)


def sun_vec(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], np.float32)


def scene(pid, d, tod, cfg):
    if cfg.get("dem_bands"):
        return scene_dem(pid, d, tod, cfg)
    return scene_old(pid, d, tod, cfg)


def scene_dem(pid, d0, tod, cfg):
    """Many ray-cast depth layers, facets from DEM normals, snow from altitude + gullies/ribs."""
    def conv(v):
        if isinstance(v, str):
            return C(v)
        if isinstance(v, list):
            return [C(x) for x in v]
        return v
    p = {k: conv(v) for k, v in PAL[tod].items()}
    p = {**p, **{k: conv(v) for k, v in cfg.get("pal", {}).get(tod, {}).items()}}
    bd, NM, SN = load_bands(pid)
    d = dict(d0)
    layers = bd["layers"]
    pk = bd["peakLayer"]
    ry = bd["rows_per_px"]
    hz = d["projection"]["horizonY"]
    wy = d["water"]["y"] if d.get("water") else None
    wy = cfg.get("water_y", wy)          # eve c3 (Denali): a kettle pond nearer than the data's water line
    sky = [C(c) if isinstance(c, str) else c for c in PAL[tod]["sky"]]
    haze = mix(sky[2], sky[1], 0.25)
    fine = [S.ridge_fine(L["ridge"]) for L in layers]
    for i, (k, base) in cfg.get("squash", {}).items():
        # lower a near wall toward a base line (poster licence): it frames the peak instead of filling a third
        lx, ly = fine[i]
        clipped = ly <= 0.5                    # ridge ran off the frame top: extend its slope instead of a flat cut
        ly = np.where(ly < base, base - (base - ly) * k, ly)
        if clipped.any() and not clipped.all():
            j = int(np.argmax(~clipped))
            j2 = min(len(ly) - 1, j + 60)
            sl = (ly[j2] - ly[j]) / max(1.0, lx[j2] - lx[j])
            ly = np.where(clipped, ly[j] - sl * (lx[j] - lx), ly)
        fine[i] = (lx, ly)
    for (i, x_a, x_b, amp, jseed) in cfg.get("jag", ()):
        # poster licence on a true summit the 30 m DEM rounds off (Mawenzi): crisp rock spires on the real ridge
        lx, ly = fine[i]
        jr = np.random.default_rng(jseed)
        add = np.zeros_like(ly)
        x = x_a
        while x < x_b:
            w = jr.uniform(8.0, 24.0)
            h = amp * jr.uniform(0.3, 1.0) ** 1.6 * np.sin(np.pi * (x - x_a) / (x_b - x_a)) ** 0.5
            c = x + w * jr.uniform(0.25, 0.75)
            tri = np.where(lx < c, (lx - x) / max(1e-3, c - x), (x + w - lx) / max(1e-3, x + w - c))
            add = np.maximum(add, np.clip(tri, 0, 1) * h * ((lx >= x) & (lx <= x + w)))
            x += w * jr.uniform(0.4, 0.85)
        fine[i] = (lx, ly - add)
    for (i, xc, slope, lift) in cfg.get("cones", ()):
        # poster licence (c7): sharpen a summit the 30 m DEM rounds off (Lion's Head, Devil's Peak) into a
        # pointed tip on the real ridge: apex = highest ridge point near xc raised by `lift`, sides at `slope`
        lx, ly = fine[i]
        near = np.abs(lx - xc) < 45
        j = int(np.flatnonzero(near)[np.argmin(ly[near])])
        apex = ly[j] - lift
        cone = apex + np.abs(lx - lx[j]) * slope
        cone = np.maximum(cone, apex + 0.6 * np.clip(1 - np.abs(lx - lx[j]) / 2.5, 0, 1))  # tiny blunt tip
        env = np.clip(1 - np.abs(lx - lx[j]) / (lift / slope * 3.0), 0, 1) ** 0.6   # only near the tip
        fine[i] = (lx, ly - np.maximum(0.0, ly - cone) * env)
    for i, cap in cfg.get("ridge_cap", {}).items():
        # keep a near ridge from dropping below a cloud belt's foot (no sky-coloured gap stripe under the belt)
        lx, ly = fine[i]
        fine[i] = (lx, np.minimum(ly, cap))
    n = len(layers)
    sv = sun_vec(*cfg["sun"][tod])
    thr = cfg.get("shade_thr", {}).get(tod, 0.45)

    def colours(i):
        """(lit, shade, snow_lit, snow_shade, haze_k) for layer i: atmospheric perspective by depth."""
        if i in cfg.get("peak_like", ()):
            # a nearer snow range in front of the peak: darker rock so the peak behind separates by value
            return mix(p["shade"], p["lit"], 0.3), mix(p["shade"], p["detail"], 0.25), p["snow"], p["snow_sh"], 0.1
        if i == pk:
            return p["lit"], p["shade"], p["snow"], p["snow_sh"], 0.18
        if i < pk:
            t = i / max(1, pk - 1) if pk > 1 else 1.0         # 0 farthest .. 1 just behind the peak
            base = mix(mix(p["far"][0], haze, 0.55), p["far"][1], t)
            sh = mix(base, p["shade"], 0.18 + 0.22 * t)
            return base, sh, mix(p["snow"], base, 0.45 - 0.2 * t), mix(p["snow_sh"], sh, 0.5), 0.3
        t = (i - pk) / max(1, n - 1 - pk)                      # 0 just in front of the peak .. 1 nearest
        base = mix(mix(p["skirt"], p["near"], 0.5), p["bank"], t * cfg.get("near_depth", 1.0))
        base = mix(base, haze, cfg.get("near_haze", 0.0) * (1 - t) ** 1.5)   # aerial steps between near bands
        sh = mix(base, p["detail"], 0.35)
        return base, sh, mix(p["snow"], base, 0.3), mix(p["snow_sh"], sh, 0.4), 0.22 * (1 - t)

    maps = {}

    def band_maps(i):
        if i not in maps:
            nmi, sni = NM[i], SN[i]
            hide = [k for k, beh in cfg.get("reveal", {}).items() if i in beh]
            if hide:
                # ground revealed by a squashed nearer wall was hidden in the ray-cast; bands.py carries each
                # column's last seen ground down, which draws vertical stripes: show it as plain rock instead
                rk = np.min([np.asarray(layers[k]["ridge"], np.float32) for k in hide], axis=0)
                cx = np.arange(sni.shape[1]) - 1.5
                ry_c = np.interp(cx, np.linspace(0, S.FW, len(rk)), rk) + 6.0
                rows = (np.arange(sni.shape[0])[:, None] + 0.5) / ry
                below = (rows > ry_c[None, :]) & (sni > 0)
                sni = np.where(below, 1, sni).astype(sni.dtype)
                nmi = np.where(below[None], np.array([0, 0, 127], np.int8)[:, None, None], nmi)
            nm = nmi.astype(np.float32) / 127.0
            lam = nm[0] * sv[0] + nm[1] * sv[1] + nm[2] * sv[2]
            vis = (sni > 0).astype(np.float32)
            rad = cfg.get("blur", (3, 2))
            lam = box(np.where(vis > 0, lam, 1.0), rad[0], rad[1])
            shade = (lam < thr).astype(np.float32)
            if i > cfg.get("shade_max_layer", 99):
                shade[:] = 0.0                  # near hills: one calm flat tone (no shade smears)
            minc = cfg.get("min_cells", (80, 30))
            shade = drop_small(shade, minc[0])
            shade = box(shade, rad[0], rad[1])
            snow = box(drop_small((sni == 2).astype(np.float32), minc[1]), 2, 1)
            sb = cfg.get("snow_calm")              # (blur ry, rx, min cells): merge a busy snow web into calm shapes
            if sb:
                snow = (box(snow, sb[0], sb[1]) > 0.5).astype(np.float32)
                snow = box(drop_small(snow, sb[2]), 2, 1)
            sd = cfg.get("snow_depth", {}).get(i)
            if sd:
                # snow kept only within ~sd frame px under this layer's own ridge (a ridge mantle that follows
                # the slope); low snowfields further down read as cut-out clouds (Everest's Nuptse, c7)
                rk = np.asarray(layers[i]["ridge"], np.float32)
                cx = np.arange(snow.shape[1]) - 1.5
                ry_c = np.interp(cx, np.linspace(0, S.FW, len(rk)), rk)
                dd = sd * (1.0 + 0.3 * np.sin(cx / 37.0 + 1.3) + 0.15 * np.sin(cx / 11.0))
                rows = (np.arange(snow.shape[0])[:, None] + 0.5) / ry
                keep = (rows < (ry_c + dd)[None, :]).astype(np.float32)
                snow = (box(snow * keep, 3, 2) > 0.5).astype(np.float32)
                snow = box(drop_small(snow, minc[1] * 4), 2, 1)
            maps[i] = (shade, snow)
        return maps[i]

    def draw_layers(cv, mirror):
        for i, (lx, ly) in enumerate(fine):
            vm = cfg.get("valley_mist")         # (before layer, y top, y bottom, strength): Alto-style valley haze
            if vm and i == vm[0] and not mirror:
                g = np.clip((cv.yy - vm[1]) / (vm[2] - vm[1]), 0, 1) ** 1.4 * vm[3]
                mist_c = p.get("mist", mix(sky[2], sky[1], 0.15))
                cv.fill(np.broadcast_to(g[:, None], (cv.h, cv.w)).astype(np.float32), mist_c)
            top = float(ly.min())
            if mirror:
                # reflect every layer that rises above the water line (near shores too);
                # bands lying on the water itself (ridge at or below it) have nothing to mirror
                if wy is None or float(ly.min()) > wy - 1.0:
                    continue
                poly = S.layer_poly(lx, ly)
                poly[:, 1] = 2 * wy - poly[:, 1]
                r0 = int(max(0, (wy - cv.y0) * cv.s))
                r1 = int(min(cv.h, (2 * wy - top - cv.y0) * cv.s + 2))
            else:
                poly = S.layer_poly(lx, ly)
                r0 = int(max(0, (top - cv.y0) * cv.s - 2))
                r1 = cv.h
            if r1 <= r0:
                continue
            m = cv.mask([poly])
            if mirror:
                m[:r0] = 0
            lit, sh, snl, snsh, hk = colours(i)
            if mirror:
                k = 0.42
                lit, sh, snl, snsh = (mix(c, p["water"][0], k) for c in (lit, sh, snl, snsh))
            depth = cfg.get("fade_px", 140.0)
            yt, yb = (top, top + depth) if not mirror else (2 * wy - top, 2 * wy - top - depth)
            lit_b, sh_b = mix(lit, haze, hk), mix(sh, haze, hk)
            if i == pk and cfg.get("skirt_y"):
                # forest skirt: the flank darkens smoothly into the tree zone below skirt_y
                sy_ = cfg["skirt_y"]
                yt, yb = (sy_ - 70, sy_ + 25) if not mirror else (2 * wy - sy_ + 70, 2 * wy - sy_ - 25)
                lit_b, sh_b = p["skirt"], p["skirt_sh"]
                if mirror:
                    lit_b, sh_b = mix(lit_b, p["water"][0], 0.42), mix(sh_b, p["water"][0], 0.42)
            if cfg.get("key_peak") and i == pk and not mirror:
                # trail mask export: the peak's own faces in one key colour (everything nearer paints over it)
                lit = sh = snl = snsh = lit_b = sh_b = C("#ff00ff")
            cv.fill(m, lit, lit_b, yt, yb)
            cf = cfg.get("crest_firs")
            if cf and i > pk and not mirror:
                # c22 (Rainier): a crest of fir spires along each near ridge in the band's own tones (the
                # forested ridges read as flat green planes); spires shrink with distance (nearer bands taller)
                spc, hh = cf
                fr_ = np.random.default_rng(70 + i)
                hk_ = hh * (0.55 + 0.45 * (i - pk) / max(1, n - 1 - pk))
                spires, xq = [], float(lx[0])
                while xq < float(lx[-1]):
                    h = hk_ * fr_.uniform(0.5, 1.15)
                    g = float(np.interp(xq, lx, ly)) + 0.25 * h
                    w = h * fr_.uniform(0.17, 0.24)
                    spires.append(np.array([[xq - w, g], [xq - w * 0.35, g - h * 0.55], [xq - w * 0.6, g - h * 0.5],
                                            [xq, g - h], [xq + w * 0.6, g - h * 0.5], [xq + w * 0.35, g - h * 0.55],
                                            [xq + w, g]]))
                    xq += spc * fr_.uniform(0.45, 1.6) * (3.0 if fr_.random() < 0.08 else 1.0)
                cv.fill(cv.mask(spires), lit, lit_b, yt, yb)
            shade, snow = band_maps(i)
            mw = wy if mirror else None
            sub = m[r0:r1]
            s_sh = (sample(cv, shade, ry, r0, r1, mw) > 0.5).astype(np.float32) * sub
            s_sn = (sample(cv, snow, ry, r0, r1, mw) > 0.5).astype(np.float32) * sub
            full = np.zeros_like(m)
            full[r0:r1] = s_sh
            cv.fill(full, sh, sh_b, yt, yb)
            if (cfg.get("snow_layers", True) or i == pk) and i <= cfg.get("snow_max_layer", 99):
                full[r0:r1] = s_sn * (1 - s_sh)
                cv.fill(full, snl)
                full[r0:r1] = s_sn * s_sh
                cv.fill(full, snsh)
            del full, s_sh, s_sn
            if not mirror and cfg.get("shoulders"):
                # poster licence (c7): lower forest shoulders in front of the peak's broad flank, each a step
                # darker with a smooth fade into the valley haze, so a wide flat flank reads in layers
                for sh_e in cfg["shoulders"]:
                    pts, tone, hz_k = sh_e[:3]
                    if (sh_e[3] if len(sh_e) > 3 else pk) != i:
                        continue
                    ph = (len(pts) * 0.37) if isinstance(tone, dict) else tone * 7.0
                    pts = np.asarray(pts, np.float64)
                    sx = np.linspace(pts[0, 0], pts[-1, 0], 240)
                    sy = np.interp(sx, pts[:, 0], pts[:, 1])
                    sy = np.convolve(np.pad(sy, 12, mode="edge"), np.ones(25) / 25.0, mode="valid")
                    sy = sy + 1.6 * np.sin(sx / 9.0 + ph) + 0.8 * np.sin(sx / 3.7)
                    poly = np.concatenate([np.stack([sx, sy], 1),
                                           [[sx[-1], S.FH + 50], [sx[0], S.FH + 50]]])
                    sm = cv.mask([poly]) * m
                    c_top = C(tone[tod]) if isinstance(tone, dict) else mix(lit, sh, tone)
                    if cfg.get("key_peak"):
                        c_top = C("#000000")           # forest shoulders cover the route in the trail mask
                    cv.fill(sm, c_top, mix(c_top, haze, hz_k), float(sy.min()), float(sy.min()) + 90.0)
            if i == pk and not mirror and cfg.get("belt"):
                by, bh = cfg["belt"]
                br_ = np.random.default_rng(21)
                items, x = [], -80.0
                while x < S.FW + 80:
                    r = br_.uniform(10, 26)
                    items.append((x, by + br_.uniform(-4, 6), r * 1.6, r))
                    x += r * br_.uniform(1.2, 2.0)
                cm = cv.ellipses(items)
                rect = np.array([[-100, by], [S.FW + 100, by], [S.FW + 100, by + bh], [-100, by + bh]])
                if cfg.get("belt_masses"):
                    # separate cloud masses with tapered ends at the belt's altitude instead of one full-width band
                    items = []
                    cms = []
                    for mass in cfg["belt_masses"]:
                        (cx, w), mdy = mass[:2], (mass[2] if len(mass) > 2 else 0.0)
                        items = []
                        x = cx - w / 2
                        while x < cx + w / 2:
                            t = (x - (cx - w / 2)) / w
                            env = np.sin(np.pi * t) ** 0.7
                            r = (8 + 22 * env) * br_.uniform(0.8, 1.15)
                            items.append((x, by + bh + mdy - r * 0.9 * env - 6, r * 1.5, r * (0.6 + 0.5 * env)))
                            x += r * br_.uniform(0.9, 1.4)
                        cms.append((cv.ellipses(items), by + bh + mdy))
                    for (cm, foot) in cms:
                        cm = cm * (cv.yy < foot)[:, None]
                        cv.fill(cm, p["cloud"])
                        cv.fill(cm * (cv.yy > foot - bh * 0.22)[:, None], p["cloud_sh"])
                    continue
                cm = np.maximum(cm, cv.mask([rect])) * (cv.yy < by + bh)[:, None]
                cv.fill(cm, p["cloud"])
                if not cfg.get("belt_flat_foot"):          # flat foot: no ruled shadow stripe along the belt
                    cv.fill(cm * (cv.yy > by + bh * 0.55)[:, None], p["cloud_sh"])

    def draw(cv):
        cv.sky([(cv.y0 - 1, sky[0]), (cfg.get("sky_mid", 380), sky[1]), (hz, sky[2])])
        if tod == "night":
            S.stars(cv, np.random.default_rng(11), cfg.get("nstars", 110), hz - 40, p["star"], 260,
                    avoid=cfg.get("title_zone", (0.0, 760.0, 0.0, 300.0)))
            mx, my, mr = cfg["moon"]
            yy = cv.yy[:, None]
            xx = ((np.arange(cv.w, dtype=np.float32) + 0.5) / cv.s + cv.x0)[None, :]
            r = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
            halo = np.clip(1 - (r - mr) / (mr * 9), 0, 1) ** 2 * 0.32
            cv.fill(halo.astype(np.float32), C("#aeb8e8"))
            del r, halo
            cv.fill(cv.ellipses([(mx, my, mr, mr)]), p["moon"])
        if tod == "dusk":
            yy = cv.yy[:, None]
            g = np.clip(1 - np.abs(yy - hz) / 260.0, 0, 1) ** 2 * 0.35
            cv.fill(np.broadcast_to(g, (cv.h, cv.w)).astype(np.float32), C("#ffc58f"))
        draw_layers(cv, False)
        if cfg.get("city"):
            # c7: a calm pale city ribbon on the far shore (flat facades, two tones, one band; Victoria Peak
            # skyline level of detail), towers only in the CBD cluster; sized by the view (100 m ~ 22 frame px)
            x_a, x_b, y_c, tx_a, tx_b, n_t = cfg["city"]
            cr = np.random.default_rng(31)
            lowp, towl, tows = [], [], []
            x = x_a
            while x < x_b:
                w = cr.uniform(3.0, 9.0)
                edge = min(1.0, (x - x_a) / 60.0, (x_b - x) / 60.0)
                h = cr.uniform(1.5, 4.0) * (0.4 + 0.6 * edge)
                lowp.append(np.array([[x, y_c + 1], [x + w, y_c + 1], [x + w, y_c - h], [x, y_c - h]]))
                x += w * cr.uniform(0.55, 0.85)
            lowp.append(np.array([[x_a, y_c + 1.5], [x_b, y_c + 1.5], [x_b, y_c - 1.2], [x_a, y_c - 1.2]]))
            for k in range(n_t):
                tx = cr.uniform(tx_a, tx_b)
                mid = 1 - abs((tx - (tx_a + tx_b) / 2) / ((tx_b - tx_a) / 2))
                w, h = cr.uniform(3.0, 6.0), cr.uniform(6.0, 12.0) + 14.0 * mid * cr.uniform(0.5, 1.0)
                towl.append(np.array([[tx, y_c + 1], [tx + w * 0.6, y_c + 1], [tx + w * 0.6, y_c - h], [tx, y_c - h]]))
                tows.append(np.array([[tx + w * 0.6, y_c + 1], [tx + w, y_c + 1], [tx + w, y_c - h], [tx + w * 0.6, y_c - h]]))
            if tod == "night":
                c_l, c_s = mix(p["near"], p["lit"], 0.45), mix(p["near"], p["lit"], 0.25)
            else:
                c_l = mix(haze, C("#ffffff"), 0.4)
                c_s = mix(c_l, p["lit"], 0.45)
            cv.fill(cv.mask(lowp), mix(c_l, c_s, 0.35))
            cv.fill(cv.mask(towl), c_l)
            cv.fill(cv.mask(tows), c_s)
        if tod in ("night", "dusk") and cfg.get("windows"):
            wr = np.random.default_rng(5)
            x_a, x_b, y_w = cfg["windows"]
            items = [(x, y_w - wr.uniform(0, 5), cfg.get("win_r", 0.9), cfg.get("win_r", 0.9) * 0.78)
                     for x in np.sort(wr.uniform(x_a, x_b, cfg.get("win_n", 34)))]
            cv.fill(cv.ellipses(items), p["window"])
        if wy is not None:
            wm = (cv.yy > wy).astype(np.float32)[:, None] * np.ones((1, cv.w), np.float32)
            cv.fill(wm, p["water"][0], p["water"][1], wy, S.FH)
            del wm
            if not cfg.get("no_mirror"):
                draw_layers(cv, True)
            rr = np.random.default_rng(9)
            polys = []
            for k in range(cfg.get("ripples", 70)):
                t = rr.random() ** 0.7
                y = wy + 3 + t * (S.FH - wy)
                L = rr.uniform(15, 90) * (0.4 + t)
                x = rr.uniform(-50, S.FW + 50)
                h = 0.35 + 0.9 * t
                polys.append(np.array([[x, y], [x + L, y], [x + L - h, y + h], [x + h, y + h]]))
            cv.fill(cv.mask(polys), p["ripple"] * 1.0)
            if tod == "night":
                mx, my, mr = cfg["moon"]
                pol = []
                mr_ = np.random.default_rng(12)
                # c7: a glitter path, not a ladder: rows closer near the horizon (perspective), 1-2 broken
                # strokes per row scattered sideways, widening and thickening toward the viewer
                for k in range(30):
                    y = wy + 3 + (k ** 1.35) * 2.1 + mr_.uniform(-0.8, 0.8)
                    if y > S.FH - 30:
                        break
                    t = min(1.0, (y - wy) / 140.0)
                    for _ in range(1 + int(mr_.random() < 0.55)):
                        L = mr * mr_.uniform(0.15, 0.6) * (0.7 + 1.2 * t)
                        c = mx + mr_.uniform(-0.7, 0.7) * mr * (0.6 + 1.4 * t)
                        h = 0.7 + 0.7 * t
                        pol.append(np.array([[c - L, y], [c + L, y], [c + L - 0.6, y + h], [c - L + 0.6, y + h]]))
                cv.fill(cv.mask(pol), p["moon"] * 0.85)
            if tod in ("night", "dusk") and cfg.get("windows"):
                x_a, x_b, y_w = cfg["windows"]
                wr = np.random.default_rng(6)
                pol = [np.array([[x - 0.5, wy + 2], [x + 0.5, wy + 2], [x + 0.5, wy + 2 + wr.uniform(6, 16)],
                                 [x - 0.5, wy + 2 + 10]]) for x in wr.uniform(x_a, x_b, 14)]
                cv.fill(cv.mask(pol) * 0.6, p["window"])
        cfg["foreground"](cv, p, tod)
        if cfg.get("culture"):
            # eve c1: landmarks and life as silhouettes seated on near mounds and the far shore
            import culture
            culture.draw(cv, p, tod, cfg["culture"])
        if tod in ("night", "dusk") and cfg.get("lights_front"):
            # lodge / village lights in front of the near band (a few warm points: the night's only warm note)
            lr = np.random.default_rng(15)
            x_a, x_b, y_w, n_l, r_l = cfg["lights_front"]
            items = [(x, y_w + lr.uniform(-4, 6), r_l, r_l * 0.8) for x in np.sort(lr.uniform(x_a, x_b, n_l))]
            cv.fill(cv.ellipses(items), p["window"])
        if p.get("bird") is not None and cfg.get("birds"):
            S.birds(cv, cfg["birds"], p["bird"], 1.0)

    return draw


def scene_old(pid, d, tod, cfg):
    def conv(v):
        if isinstance(v, str):
            return C(v)
        if isinstance(v, list):
            return [C(x) for x in v]
        return v
    p = {k: conv(v) for k, v in PAL[tod].items()}
    p = {**p, **{k: conv(v) for k, v in cfg.get("pal", {}).get(tod, {}).items()}}
    layers = d["layers"]
    pk = d["peakLayer"]
    sx, sy = d["summit"]["x"], d["summit"]["y"]
    hz = d["projection"]["horizonY"]
    wy = d["water"]["y"] if d.get("water") else None
    wy = cfg.get("water_y", wy)          # eve c3 (Denali): a kettle pond nearer than the data's water line
    rng = np.random.default_rng(cfg.get("seed", 7))
    fine = [S.ridge_fine(L["ridge"]) for L in layers]
    sky = [C(c) if isinstance(c, str) else c for c in PAL[tod]["sky"]]

    # snow on the hero peak
    xs, pr = fine[pk]
    if d.get("snow") and not cfg.get("snow_rim"):
        low = np.array([np.nan if v is None else v for v in d["snow"]["lower"]], float)
        lowf = np.interp(xs, np.arange(401) * 4.0, np.nan_to_num(low, nan=-1))
        okf = np.interp(xs, np.arange(401) * 4.0, np.isfinite(low).astype(float)) > 0.5
        lowf = np.where(okf & (lowf > pr), lowf, np.nan)
    elif cfg.get("snow_y"):
        lowf = snow_line(xs, pr, cfg["snow_y"], True, np.random.default_rng(3), amp=(6, 46), every=30.0, wmul=1.8)
    if cfg.get("snow_rim"):
        # snow plastered under the ridge: depth per side of the summit, frayed into gully fingers
        dl, dr, x_a, x_b = cfg["snow_rim"]
        dep = snow_line(xs, np.full_like(xs, -10.0), 0.0, True, np.random.default_rng(4), amp=(4, 60), every=24.0, wmul=2.0)
        side = dl + (dr - dl) * np.clip((xs - sx) / 45.0, 0, 1)
        side = side * np.clip((xs - x_a) / 70.0, 0, 1) * np.clip((x_b - xs) / 90.0, 0, 1)
        lowf = pr + side + dep * (side / max(dl, dr))
        lowf = np.where(lowf > pr + 1.0, lowf, np.nan)
    extra_snow = cfg.get("extra_snow", {})

    def draw_layers(cv, mirror):
        def M(pts):
            if not mirror:
                return pts
            q = pts.copy()
            q[:, 1] = 2 * wy - q[:, 1]
            return q

        clip = (cv.yy > wy).astype(np.float32)[:, None] if mirror else 1.0
        tint = p["water"][0] if mirror else None

        def T(c, k=0.42):
            return c if tint is None else mix(c, tint, k)

        def Y(y):
            return 2 * wy - y if mirror else y

        nfar = len(p["far"])
        for i, (lx, ly) in enumerate(fine):
            if mirror and i > pk and wy is not None and float(ly.max()) > wy + 2:
                continue
            m = cv.mask([M(S.layer_poly(lx, ly))]) * clip
            top = float(ly.min())
            if i == pk:
                cv.fill(m, T(p["lit"]), T(mix(p["lit"], p["skirt"], 0.25)), Y(top), Y(hz))
                fx = sx + cfg.get("facet_dx", 0.0)
                fy = float(np.interp(fx, lx, ly))
                fac = cv.mask([M(S.facet_poly(fx, fy, cfg["facet_k"]))]) * m
                cv.fill(fac, T(p["shade"]), T(mix(p["shade"], p["skirt_sh"], 0.3)), Y(top), Y(hz))
                if cfg.get("skirt_y"):
                    yl = np.maximum(ly, cfg["skirt_y"] + 6 * np.sin(lx / 37.0) + 4 * np.sin(lx / 13.0))
                    poly = np.concatenate([np.stack([lx, yl], 1), [[lx[-1] + 50, S.FH + 50], [lx[0] - 50, S.FH + 50]]])
                    sm = cv.mask([M(poly)]) * m
                    cv.fill(sm, T(p["skirt"]))
                    cv.fill(sm * fac, T(p["skirt_sh"]))
                sp = S.band_polys(xs, pr, lowf)
                if sp:
                    sm = cv.mask([M(q) for q in sp]) * clip
                    cv.fill(sm, T(p["snow"], 0.3))
                    cv.fill(sm * fac, T(p["snow_sh"], 0.3))
            elif i < pk:
                c = p["far"][min(i, nfar - 1)]
                cv.fill(m, T(c), T(mix(c, sky[2], 0.3)), Y(top), Y(hz + 30))
                if i in extra_snow:
                    sl = snow_line(lx, ly, extra_snow[i], False, None)
                    sl = np.where(np.isfinite(sl), ly + 0.55 * (sl - ly), np.nan)
                    sp = S.band_polys(lx, ly, sl)
                    if sp:
                        cv.fill(cv.mask([M(q) for q in sp]) * clip, T(mix(p["snow"], c, 0.35), 0.3))
            else:
                c = p["near"]
                cv.fill(m, T(c), T(mix(c, p["bank"], 0.6)), Y(top), Y(top + 160))
            if i == pk and not mirror and cfg.get("belt"):
                # the flat stratocumulus belt lying on the forest zone, lumpy tops, flat base
                by, bh = cfg["belt"]
                br_ = np.random.default_rng(21)
                items, x = [], -80.0
                while x < S.FW + 80:
                    r = br_.uniform(10, 26)
                    items.append((x, by + br_.uniform(-4, 6), r * 1.6, r))
                    x += r * br_.uniform(1.2, 2.0)
                cm = cv.ellipses(items)
                rect = np.array([[-100, by], [S.FW + 100, by], [S.FW + 100, by + bh], [-100, by + bh]])
                cm = np.maximum(cm, cv.mask([rect])) * (cv.yy < by + bh)[:, None]
                cv.fill(cm, p["cloud"])
                if not cfg.get("belt_flat_foot"):          # flat foot: no ruled shadow stripe along the belt
                    cv.fill(cm * (cv.yy > by + bh * 0.55)[:, None], p["cloud_sh"])

    def draw(cv):
        cv.sky([(cv.y0 - 1, sky[0]), (cfg.get("sky_mid", 380), sky[1]), (hz, sky[2])])
        if tod == "night":
            S.stars(cv, np.random.default_rng(11), cfg.get("nstars", 110), hz - 40, p["star"], 260,
                    avoid=cfg.get("title_zone", (0.0, 760.0, 0.0, 300.0)))
            mx, my, mr = cfg["moon"]
            # moon halo: a smooth radial gradient (sky only), then a crisp disc
            yy = cv.yy[:, None]
            xx = ((np.arange(cv.w, dtype=np.float32) + 0.5) / cv.s + cv.x0)[None, :]
            r = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
            halo = np.clip(1 - (r - mr) / (mr * 9), 0, 1) ** 2 * 0.32
            cv.fill(halo.astype(np.float32), C("#aeb8e8"))
            cv.fill(cv.ellipses([(mx, my, mr, mr)]), p["moon"])
        if tod == "dusk":
            yy = cv.yy[:, None]
            g = np.clip(1 - np.abs(yy - hz) / 260.0, 0, 1) ** 2 * 0.35
            cv.fill(np.broadcast_to(g, (cv.h, cv.w)).astype(np.float32), C("#ffc58f"))
        draw_layers(cv, False)
        for (cx, cy, w) in cfg.get("clouds", []):
            S.flat_cloud(cv, cx, cy, w, p["cloud"], p["cloud_sh"], np.random.default_rng(int(cx)))
        if tod in ("night", "dusk") and cfg.get("windows"):
            wr = np.random.default_rng(5)
            x_a, x_b, y_w = cfg["windows"]
            items = [(x, y_w - wr.uniform(0, 5), cfg.get("win_r", 0.9), cfg.get("win_r", 0.9) * 0.78)
                     for x in np.sort(wr.uniform(x_a, x_b, cfg.get("win_n", 34)))]
            cv.fill(cv.ellipses(items), p["window"])
        if wy is not None:
            wm = (cv.yy > wy).astype(np.float32)[:, None] * np.ones((1, cv.w), np.float32)
            cv.fill(wm, p["water"][0], p["water"][1], wy, S.FH)
            draw_layers(cv, True)
            # crisp ripple dashes, denser near the viewer
            rr = np.random.default_rng(9)
            polys = []
            for k in range(cfg.get("ripples", 70)):
                t = rr.random() ** 0.7
                y = wy + 3 + t * (S.FH - wy)
                L = rr.uniform(15, 90) * (0.4 + t)
                x = rr.uniform(-50, S.FW + 50)
                h = 0.35 + 0.9 * t
                polys.append(np.array([[x, y], [x + L, y], [x + L - h, y + h], [x + h, y + h]]))
            cv.fill(cv.mask(polys), p["ripple"] * 1.0)
            if tod == "night":
                mx, my, mr = cfg["moon"]
                ym = 2 * wy - my
                pol = []
                mr_ = np.random.default_rng(12)
                # c7: a glitter path, not a ladder: rows closer near the horizon (perspective), 1-2 broken
                # strokes per row scattered sideways, widening and thickening toward the viewer
                for k in range(30):
                    y = wy + 3 + (k ** 1.35) * 2.1 + mr_.uniform(-0.8, 0.8)
                    if y > S.FH - 30:
                        break
                    t = min(1.0, (y - wy) / 140.0)
                    for _ in range(1 + int(mr_.random() < 0.55)):
                        L = mr * mr_.uniform(0.15, 0.6) * (0.7 + 1.2 * t)
                        c = mx + mr_.uniform(-0.7, 0.7) * mr * (0.6 + 1.4 * t)
                        h = 0.7 + 0.7 * t
                        pol.append(np.array([[c - L, y], [c + L, y], [c + L - 0.6, y + h], [c - L + 0.6, y + h]]))
                cv.fill(cv.mask(pol), p["moon"] * 0.85)
            if tod in ("night", "dusk") and cfg.get("windows"):
                x_a, x_b, y_w = cfg["windows"]
                wr = np.random.default_rng(6)
                pol = [np.array([[x - 0.5, wy + 2], [x + 0.5, wy + 2], [x + 0.5, wy + 2 + wr.uniform(6, 16)],
                                 [x - 0.5, wy + 2 + 10]]) for x in wr.uniform(x_a, x_b, 14)]
                cv.fill(cv.mask(pol) * 0.6, p["window"])
        cfg["foreground"](cv, p, tod)
        if cfg.get("culture"):
            # eve c1: landmarks and life as silhouettes seated on near mounds and the far shore
            import culture
            culture.draw(cv, p, tod, cfg["culture"])
        if tod in ("night", "dusk") and cfg.get("lights_front"):
            # lodge / village lights in front of the near band (a few warm points: the night's only warm note)
            lr = np.random.default_rng(15)
            x_a, x_b, y_w, n_l, r_l = cfg["lights_front"]
            items = [(x, y_w + lr.uniform(-4, 6), r_l, r_l * 0.8) for x in np.sort(lr.uniform(x_a, x_b, n_l))]
            cv.fill(cv.ellipses(items), p["window"])
        if p.get("bird") is not None and cfg.get("birds"):
            S.birds(cv, cfg["birds"], p["bird"], 1.0)

    return draw


def run(pid, cfg):
    d = S.load(pid)
    if cfg.get("dem_bands"):
        # bands.py may turn or re-scale the view (proj override): frame on its summit and projection
        bd = load_bands(pid)[0]
        if bd.get("proj_override"):
            d = {**d, "summit": bd["summit"], "projection": {**d["projection"], **bd["projection"]}}
    os.makedirs(os.path.join(OUT, "wallpaper"), exist_ok=True)
    times = []
    zoom, ysh = cfg.get("zoom", 1.0), cfg.get("y_shift", 0.0)
    jobs = [("noon", f"{pid}-h12.00-app.png", 1280, 820, 3, cfg.get("app_frac", 0.6), zoom),
            ("night", f"{pid}-h21.00-app.png", 1280, 820, 3, cfg.get("app_frac", 0.6), zoom),
            (cfg["wall_tod"], f"wallpaper/{pid}.png", 2560, 1600, 2, cfg.get("wall_frac", 0.5),
             cfg.get("wall_zoom", zoom))]
    only = os.environ.get("SIL_ONLY")          # e.g. SIL_ONLY=wallpaper renders just that job
    if only:
        jobs = [j for j in jobs if only in j[1]]
    for tod, name, W, H, ss, frac, zoom in jobs:
        t = time.time()
        x0, y0, s = S.crop_for(d, W, H, frac, zoom, cfg.get("wall_y_shift", ysh) if "wallpaper" in name else ysh)
        cv = S.Canvas(W, H, x0, y0, s, ss)
        scene(pid, d, tod, cfg)(cv)
        cv.finish().save(os.path.join(OUT, name))
        del cv
        times.append(time.time() - t)
        print(name, f"{times[-1]:.1f}s")
    return times
