"""Peak configs + generic scene for the silhouette method.

Run:  nice uv run --with numpy --with pillow python render.py fuji matterhorn
"""
import os
import sys
import time
import numpy as np
import silhouette as S
from silhouette import hexc as C, mix

OUT = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-silhouette"

# ---------------------------------------------------------------- palettes (colour scripts)
# noon: crisp light blues + cool greens (Firewatch daytime key art); night: indigo -> teal,
# moonlit facets; dusk: Firewatch's warm orange horizon against violet layers.
PAL = {
    "noon": dict(sky=["#3f7fc6", "#7fb3dd", "#d5ebf2"], far=["#a9c6d8", "#8fb0c8"],
                 lit="#6d86b4", shade="#46598c", skirt="#3b5a72", skirt_sh="#2f4863",
                 snow="#f5f1e8", snow_sh="#bccbe4", near="#2c4f57", bank="#1d3438",
                 water=["#6f9fc4", "#3f6f95"], ripple="#c9e0ee", detail="#16282c",
                 bird="#27404a", cloud="#ffffff", cloud_sh="#d7e4f0", star=None),
    "night": dict(sky=["#111d45", "#1c3660", "#2c6878"], far=["#2b4f6e", "#213f5e"],
                  lit="#2d4675", shade="#1b2a52", skirt="#15284a", skirt_sh="#101f3d",
                  snow="#c3d2e0", snow_sh="#647ca6", near="#0f1d33", bank="#070d1a",
                  water=["#123049", "#08142a"], ripple="#5d86a8", detail="#050a14",
                  bird=None, cloud="#3a557e", cloud_sh="#2b4268", star="#f3f1e4",
                  moon="#f4efd6", window="#ffc46b"),
    "dusk": dict(sky=["#2b3769", "#9a6c9a", "#f3b27f"], far=["#b48aa2", "#946f95"],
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


def scene(pid, d, tod, cfg):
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
            halo = np.clip(1 - (r - mr) / (mr * 7), 0, 1) ** 2 * 0.22
            cv.fill(halo.astype(np.float32), C("#8fb3d6"))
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
            items = [(x, y_w - wr.uniform(0, 5), 0.9, 0.7) for x in np.sort(wr.uniform(x_a, x_b, 34))]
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
                for k in range(16):
                    y = wy + 5 + k * 6.5 + mr_.uniform(-1.5, 1.5)
                    if y > S.FH - 30:
                        break
                    L = mr * mr_.uniform(0.3, 1.0) * (1 + 0.08 * k)
                    c = mx + mr_.uniform(-0.3, 0.3) * mr
                    pol.append(np.array([[c - L, y], [c + L, y], [c + L - 0.6, y + 1.1], [c - L + 0.6, y + 1.1]]))
                cv.fill(cv.mask(pol), p["moon"] * 0.85)
            if tod in ("night", "dusk") and cfg.get("windows"):
                x_a, x_b, y_w = cfg["windows"]
                wr = np.random.default_rng(6)
                pol = [np.array([[x - 0.5, wy + 2], [x + 0.5, wy + 2], [x + 0.5, wy + 2 + wr.uniform(6, 16)],
                                 [x - 0.5, wy + 2 + 10]]) for x in wr.uniform(x_a, x_b, 14)]
                cv.fill(cv.mask(pol) * 0.6, p["window"])
        cfg["foreground"](cv, p, tod)
        if p.get("bird") is not None and cfg.get("birds"):
            S.birds(cv, cfg["birds"], p["bird"], 1.0)

    return draw


def run(pid, cfg):
    d = S.load(pid)
    os.makedirs(os.path.join(OUT, "wallpaper"), exist_ok=True)
    times = []
    zoom, ysh = cfg.get("zoom", 1.0), cfg.get("y_shift", 0.0)
    jobs = [("noon", f"{pid}-h12.00-app.png", 1280, 820, 3, cfg.get("app_frac", 0.6), zoom),
            ("night", f"{pid}-h21.00-app.png", 1280, 820, 3, cfg.get("app_frac", 0.6), zoom),
            (cfg["wall_tod"], f"wallpaper/{pid}.png", 2560, 1600, 2, cfg.get("wall_frac", 0.5), zoom)]
    for tod, name, W, H, ss, frac, zoom in jobs:
        t = time.time()
        x0, y0, s = S.crop_for(d, W, H, frac, zoom, ysh)
        cv = S.Canvas(W, H, x0, y0, s, ss)
        scene(pid, d, tod, cfg)(cv)
        cv.finish().save(os.path.join(OUT, name))
        del cv
        times.append(time.time() - t)
        print(name, f"{times[-1]:.1f}s")
    return times
