"""Mt. Fuji from Lake Kawaguchi (Oishi Park, north shore): the terrain FLAGSHIP, rebuilt on tlib to STYLE.md (c3).

Land and viewpoint from last evening's fuji.py (now fuji_eve.py: DEM cast, late-spring snow, squeezed foothills,
fitted lake mirror). New on the library (STYLE.md sec. 12 order):
- framing unchanged (summit at ~0.60 of the width from the app route: the trail json stays valid);
- one smooth sky gradient, the lake's ripple strokes off (they read as a ladder), tlib waterline + glints;
- a cloud belt lying on the lower flank (under the 5th station), drifting (STYLE 11 scalloped lobes);
- the flat green skirt broken into broadleaf stands with gullies and clearings (no evergreens by the lake);
- the far shore (Kodachi / Funatsu): rice/tea patchwork, the onsen town as ONE calm band of joined facades
  (kit.town_band, east = left) and a village of Japanese irimoya houses grown on tiers among maples (settle.grow);
- near left headland: Chureito-style five-storey pagoda (kit.pagoda, the one landmark) and a torii among cherry;
- near right: a lakeside row of Japanese houses grown on the bank with maple + cherry behind, walkers on the
  promenade; rowing boats and a white swan pedal boat on the lake; black kites over the lake;
- designed night (house indigo moonlit, place tint from palettes.night_look, moon right of the cone, 70 % lit
  windows + glows + streaks, a file of headlamps on the Yoshida trail: the summit push starts at night);
- dawn h06.00 (the summit push ends at sunrise): alpenglow cone, valley in the earth's shadow.
Motion marked with tlib.motion (cloud belt drift, kites cross, boats bob, walkers cross, water shimmer, smoke,
headlamps blink, windows twinkle, stars twinkle).

Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \
     --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py [app] [wall] [dawn]
"""
import json
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuji_eve as FE  # noqa: E402  (land rules and last evening's styles; module code only defines styles)
import terrain as T  # noqa: E402
from tlib import detail_b, forests, grain, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402

PEAK = "fuji"
CULTURE = "japanese"
SUN = "left"                     # noon sun az 120 (ESE) with the view looking 186 (S): light from the frame's left
FRAME = dict(fov=28.0, exag=1.3, summit_x=0.62, summit_y=0.20)
LAND = dict(FE.LAND)

SKY_DAY = [(250, 238, 212), (190, 220, 236), (110, 166, 222), (62, 118, 196)]
DAY = dict(FE.DAY, sky_grad=SKY_DAY, sky_stops=[0, 0.10, 0.42, 1], ripple_every=10 ** 7, tod="noon")
LOOK = P.night_look(PEAK, tint="teal")
NIGHT = dict(P.tint_style(FE.NIGHT, LOOK), moon_xy=(0.86, 0.13), ripple_every=10 ** 7, tod="night")
DAWN = dict(FE.DAWN, sky_grad=[(255, 214, 160), (244, 184, 164), (176, 150, 188), (96, 108, 166)],
            sky_stops=[0, 0.12, 0.45, 1], ripple_every=10 ** 7, tod="dawn")
SHADE_DAWN = (74, 66, 112)


def _ramps(tod):
    R = dict(P.RAMPS["noon" if tod == "noon" else tod])
    if tod == "dawn":                                  # valley still in the earth's shadow at sunrise
        R = {k: [P.mix(c, SHADE_DAWN, 0.38) for c in v] for k, v in R.items()}
    return R


def _inks(culture, tod):
    ink = P.culture_inks(culture, tod)
    if tod == "dawn":
        ink = {k: ([P.mix(c, SHADE_DAWN, 0.28) for c in v] if isinstance(v, list) else P.mix(v, SHADE_DAWN, 0.28))
               for k, v in ink.items()}
    return ink


def far_shore(img, lab, R, tod, s, seed=5):
    """Kodachi / Funatsu shore band (between the lake and the forest skirt): field patchwork in perspective rows,
    calm and one value step off the band's green; returns the shore line (canvas y per x)."""
    W, H = img.size
    wat = lab == T.WATER_L
    shore = water.shore_rows(wat).astype(float)
    ok = shore > 0
    xs = np.arange(W)
    if ok.sum() < 10:
        return None
    from scipy.ndimage import uniform_filter1d
    line = uniform_filter1d(np.interp(xs, xs[ok], shore[ok]), int(40 * s))
    labi = lab.astype(np.int32)
    mat = np.where((labi >= 1) & (labi < T.SKY0) & ~wat, (labi - 1) // (3 * T.NH), -1)
    land = (mat == T.FOREST) | (mat == T.GRASS)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    g = R["paddy"]
    fields = [tuple(c) for c in (R["_dem_grass"][1], R["_dem_grass"][2], R["_dem_forest"][2])]   # the land's own inks
    y = float(np.median(line)) - 26 * s
    while y < np.median(line) - 4 * s:
        hrow = (3 + 3 * (y - (np.median(line) - 26 * s)) / (22 * s)) * s
        x = rng.uniform(0, 30 * s)
        while x < W:
            w = rng.uniform(30, 80) * s
            xa, xb = int(x), int(min(W - 1, x + w))
            ya, yb = int(y), int(min(H - 1, y + hrow))
            if rng.random() < 0.35 and yb < line[xa] - 2 * s and land[ya:yb + 1, xa:xb + 1].all():
                dr.rectangle([x, y, x + w - 2 * s, y + hrow - 1 * s], fill=fields[int(rng.integers(len(fields)))])
            x += w
        y += hrow
    return line


def skirt_stands(img, lab, R, tod, s, line):
    """The flat forest skirt band (last evening's 'flat green slab'): broadleaf stands with lit tops and gullies
    along the lower skirt, clamped to the band above the fields (middle band: stands only)."""
    W, H = img.size
    if line is None:
        return
    base = lambda x: float(line[int(np.clip(x, 0, W - 1))]) - 26 * s          # noqa: E731
    # tongues of forest reaching up the skirt (spurs) with bays between, never a level hedge
    top = lambda x: base(x) - (34 + 22 * np.sin(x / W * 7.0 + 0.6) + 12 * np.sin(x / W * 19.0 + 2.0)  # noqa: E731
                               + 6 * np.sin(x / W * 41.0)) * s
    haze = (170, 196, 206) if tod == "noon" else ((150, 140, 176) if tod == "dawn" else (40, 50, 90))
    ramp = [tuple(c) for c in R["_dem_forest"]]          # the skirt's own DEM forest inks (no new inks)
    # foothill spurs (t-details-b): the lower skirt read as flat horizontal bands; lay 5 overlapping wooded spurs
    # (low domed ridges, lit on the sun side, shade toward the right) that run down into the stand, one value
    # step apart, so the middle ground steps back in depth instead of ruling across the frame
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(31)
    lit_c, mid_c, sh_c = (P.mix(ramp[1], ramp[2], 0.45), ramp[1], P.mix(ramp[0], ramp[1], 0.4)) if tod != "night" else (ramp[2], ramp[1], ramp[0])
    # the cone's lower flanks (flat green above the spurs): a darker forest zone running parallel to the flank's
    # own skyline (Aokigahara-type forest below the open upper slope), low contrast, outer flanks only, its inner
    # end tapering down into the stand (no wall); by day only (night keeps its few inks)
    if tod != "night":
        land_l = lab < T.SKY0
        skl = np.argmax(land_l, axis=0).astype(float)
        from scipy.ndimage import uniform_filter1d as _u1
        skl = _u1(skl, int(30 * s))
        zone = P.mix(ramp[1], ramp[0], 0.25)
        for (xa_, xb_, inner) in [(0, int(0.34 * W), 1), (int(0.82 * W), W, -1)]:
            xs_z = np.arange(xa_, xb_, max(1, int(4 * s)))
            if len(xs_z) < 3:
                continue
            L_ = (xb_ - xa_)
            up = []
            for x in xs_z:
                t_ = (x - xa_) / L_ if inner > 0 else (xb_ - x) / L_          # 0 at the frame edge, 1 inner end
                w_ = np.clip((t_ - 0.55) / 0.45, 0, 1)
                w_ = w_ * w_ * (3 - 2 * w_)
                y_top = skl[x] + (30 + 6 * np.sin(x / W * 29)) * s
                up.append((float(x), y_top + (base(x) - 30 * s - y_top) * w_))
            dn = [(float(x), base(x) - 28 * s) for x in xs_z[::-1]]
            dr.polygon(up + dn, fill=zone)
    for (ca, cb, rise) in [(-0.06, 0.24, 80), (0.16, 0.44, 64), (0.64, 0.88, 58), (0.82, 1.06, 76), (0.32, 0.58, 52)]:
        xa, xb = ca * W, cb * W
        xs = np.linspace(xa, xb, 48)
        u = (xs - xa) / (xb - xa)
        # domed, asymmetric (long gentle sun-side rise, shorter drop), a shoulder bump: never a tent
        uu = np.where(u < 0.58, u / 0.58 * 0.5, 0.5 + (u - 0.58) / 0.42 * 0.5)
        prof = np.sin(np.pi * uu) ** 0.55 * (1 + 0.08 * np.sin(u * 11 + rng.uniform(0, 6)))
        ys = np.array([base(x) - 10 * s - rise * s * p for x, p in zip(xs, prof)])
        foot = [(x, base(x) + 2 * s) for x in xs[::-1]]
        from PIL import Image as _I
        mk = _I.new("L", img.size, 0)
        ImageDraw.Draw(mk).polygon(list(zip(xs, ys)) + foot, fill=255)
        lay = img.copy()
        ld = ImageDraw.Draw(lay)
        ld.polygon(list(zip(xs, ys)) + foot, fill=sh_c)          # whole spur in shade ...
        sh = (xb - xa) * 0.16                                  # ... the mid body shifted toward the sun leaves a
        ld.polygon(list(zip(xs - sh, ys + 3 * s)) + [(x - sh, base(x) + 2 * s) for x in xs[::-1]], fill=mid_c)  # crescent
        sl = (xb - xa) * 0.30                                  # lit cap on the sun side of the crown
        cap = (ys < (ys.min() + rise * s * 0.45))
        if cap.sum() > 3:
            cx_, cy_ = xs[cap] - sl, ys[cap] + 6 * s
            ld.polygon(list(zip(cx_, cy_)) + [(cx_[-1] - sl * 0.4, cy_.max() + rise * s * 0.35), (cx_[0], cy_[0] + rise * s * 0.25)],
                       fill=lit_c)
        img.paste(lay, mask=mk)                                # clipped to the spur's own outline
    forests.stand(img, 0, W, top, base, "broadleaf", ramp, sun=SUN, tree_h=27 if tod != "night" else 28, seed=17,
                  clearings=0.32 if tod != "night" else 0.35, gullies=5)


def headland(W, H):
    """Near-left headland (Arakurayama licence): crest canvas y per canvas x."""
    xs = np.linspace(-0.02, 0.40, 48)
    t = (xs + 0.02) / 0.42
    y = 0.985 - 0.115 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) ** 0.6 + 0.006 * np.sin(t * 11)
    return lambda x: float(np.interp(x / W, xs, y)) * H, xs, y


def bank_right(W, H):
    xs = np.linspace(0.62, 1.04, 40)
    t = (xs - 0.62) / 0.42
    y = 0.975 - 0.05 * np.sin(np.pi * np.clip(t * 0.9 + 0.05, 0, 1)) ** 0.5 + 0.004 * np.sin(t * 13)
    return lambda x: float(np.interp(x / W, xs, y)) * H, xs, y


def route_pts(W, H, t0=0.45, t1=0.98, n=9):
    """Points of the app route (fuji-trail.json, app 1280x820) in canvas px, t0..t1, for headlamps."""
    p = os.path.join(T.OUT, f"{PEAK}-trail.json")
    if not os.path.exists(p):
        return []
    pts = np.array(json.load(open(p))["points"], float)
    sel = pts[(pts[:, 2] >= t0) & (pts[:, 2] <= t1)]
    if not len(sel):
        return []
    idx = np.linspace(0, len(sel) - 1, n).astype(int)
    return [(sel[i, 0] / 1280 * W, sel[i, 1] / 820 * H) for i in idx]


def _snap_night(img, snap0):
    """Night (t-details-b): every px the foreground detail changed is mapped to the nearest of the inks last
    night's Fuji night used (check.py quantization, >= 0.2 % of the land), so the night keeps its designed few inks;
    warm window lights are left alone. Reference: renders/terrain-1228/fuji-h21.00-app.png next to TERRAIN_OUT."""
    from PIL import Image as _I
    ref = os.path.join(os.path.dirname(os.path.abspath(T.OUT)), "terrain-1228", f"{PEAK}-h21.00-app.png")
    if not os.path.exists(ref):
        return img
    import check
    r = np.asarray(_I.open(ref).convert("RGB"))
    sk = check.skyline(r)
    land = np.arange(r.shape[0])[:, None] >= sk[None, :]
    key, keep, _ = check.inks_of(r, land)
    pal = np.array([r[(key == k) & land].mean(0) for k in keep], np.float32)
    a = np.asarray(img.convert("RGB")).copy()
    ch = np.any(a != snap0, axis=2)
    warm = (a[..., 0].astype(int) > 170) & (a[..., 0].astype(int) > a[..., 2].astype(int) + 40)
    ch &= ~warm
    px = a[ch].astype(np.float32)
    d = ((px[:, None, :] - pal[None, :, :]) ** 2).sum(2)
    a[ch] = pal[np.argmin(d, 1)].astype(np.uint8)
    from PIL import ImageFilter
    mf = np.asarray(_I.fromarray(a).filter(ImageFilter.ModeFilter(5)))   # drop 1-2 px slivers (check.py specks)
    a[ch] = mf[ch]
    return _I.fromarray(a)


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"
    R = _ramps(tod)
    R["_dem_forest"], R["_dem_grass"] = style["pal"]["forest"], style["pal"]["grass"]
    inks = _inks(CULTURE, tod)
    if tod == "noon":
        cherry = [(196, 110, 140), (240, 170, 190), (254, 214, 224)]
        maple = R["forest_maple"]
    elif tod == "dawn":
        cherry = [P.mix(c, SHADE_DAWN, 0.3) for c in [(196, 110, 140), (240, 170, 190), (254, 214, 224)]]
        maple = R["forest_maple"]
    else:
        cherry = [(58, 50, 96), (92, 84, 142), (132, 124, 184)]
        maple = [(40, 30, 66), (62, 42, 86), (86, 60, 110)]
    # photo inks (t-details-b): Somei-yoshino blossom is near-white pink with pink-mauve shade; dark bark limbs;
    # white plaster, grey kawara tiles, dark timber (Kawaguchi/Funatsu houses)
    if nt:
        cherry_b = list(cherry)                          # night: reuse the scene inks (check.py ink count)
        bark = (16, 14, 34)
        plaster = list(_inks(CULTURE, "night")["wall"])
        tiles = [(16, 14, 34), (28, 26, 50), (44, 42, 72)]
        timber = [(16, 14, 34), (16, 14, 34), (28, 26, 50)]
    else:
        cherry_b = [(206, 132, 160), (240, 190, 206), (255, 236, 240)]
        bark = (66, 50, 54)
        plaster = [(196, 192, 184), (226, 222, 212), (246, 242, 232)]
        tiles = [(64, 66, 78), (102, 104, 116), (146, 148, 158)]
        timber = [(50, 38, 34), (88, 66, 52), (126, 98, 74)]
        if tod == "dawn":
            f = lambda v: [P.mix(c, SHADE_DAWN, 0.3) for c in v]   # noqa: E731
            cherry_b, plaster, tiles, timber = f(cherry_b), f(plaster), f(tiles), f(timber)

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        wat = lab == T.WATER_L
        snap0 = np.asarray(img.convert("RGB")).copy() if nt else None
        if nt:                                         # calm night mirror: a 5x5 mode pass over the lake drops the
            from PIL import Image as _I, ImageFilter   # mirror's 1-2 px slivers (check.py specks; last night 2512)
            a_ = snap0.copy()
            a_[wat] = np.asarray(img.convert("RGB").filter(ImageFilter.ModeFilter(7)))[wat]
            img.paste(_I.fromarray(a_))
            snap0 = a_.copy()
        line = far_shore(img, lab, R, tod, s)
        skirt_stands(img, lab, R, tod, s, line)
        # --- cloud belt on the lower flank, under the 5th station (drift)
        sy_ = sc.hy - sc.summit_ang * sc.ppy
        if line is not None:
            yb = sy_ + (np.median(line) - sy_) * 0.60
            lay = mo.layer(img)
            ci = R["cloud"] if not nt else [(70, 74, 128), (98, 102, 156), (134, 138, 190)]
            near = np.zeros((H, W), bool)
            near[int(np.median(line) - 30 * s):] = True
            sky.cloud_belt(lay, 0.46 * W, 1.10 * W, yb, 30, ci, sun=SUN, seed=6, lobe=24, near=near)
            img = mo.mark("cloud-belt", lay, img, dict(kind="drift", period_s=150, path=dict(dx=0.04)), depth="hero")
        lit = []
        dr = ImageDraw.Draw(img)
        if line is not None:
            ground = lambda x: float(line[int(np.clip(x, 0, W - 1))]) - 3 * s    # noqa: E731
            haze = (170, 196, 206) if tod == "noon" else ((150, 140, 176) if tod == "dawn" else (40, 50, 90))
            far_inks = {k: ([P.mix(c, haze, 0.35) for c in v] if isinstance(v, list) and not nt else v)
                        for k, v in _inks("japanese", tod).items()}
            if not nt:
                far_inks["wall"] = [P.mix(c, haze, 0.45) for c in P.ramp("#c8bca8", 3, 0.10, 0.06)]
            # onsen town (east = left): one calm band of joined facades, hotels 4-8 storeys
            # onsen town (east = left): ryokan and hotels as stepped irimoya blocks of 2-4 storeys (photos: grey
            # tile roofs, pale walls), hazed one step toward the far shore (was one white band of joined facades)
            fin = dict(far_inks, wall=[P.mix(c, haze, 0.35 if not nt else 0.0) for c in plaster],
                       roof=[P.mix(c, haze, 0.30 if not nt else 0.0) for c in tiles],
                       wood=[P.mix(c, haze, 0.30 if not nt else 0.0) for c in timber], opening=(70, 70, 80) if not nt else (18, 16, 30))
            rng_t = np.random.default_rng(81)
            for k_, fx in enumerate(np.linspace(0.05, 0.19, 7)):
                hx = (fx + rng_t.uniform(-0.006, 0.006)) * W
                st = int(rng_t.integers(2, 5))
                lit += detail_b.minka(img, hx, ground(hx) + 1 * s, rng_t.uniform(20, 28) * s, fin, sun=SUN, night=nt,
                                      lit=0.6, rng=rng_t, flip=k_ % 2 == 1, storeys=st, tone=k_ % 3 == 2)
            # Kodachi village: irimoya houses grown on tiers among (spring-green) broadleaf trees
            green = [tuple(c) for c in R["_dem_forest"]]
            lit += settle.grow(img, ground, 0.30, 0.47, CULTURE, far_inks, house_w=10, sun=SUN, seed=9, tiers=2,
                               clusters=2, tree=("broadleaf", green), night=nt, lit=0.7)
            lit += settle.grow(img, ground, 0.86, 0.97, CULTURE, far_inks, house_w=9, sun=SUN, seed=10, tiers=2,
                               clusters=1, tree=("cherry", cherry), night=nt, lit=0.7)
        # --- kites over the lake (cross)
        if not nt:
            lay = mo.layer(img)
            for (bx, by, sp) in [(0.20, 0.40, 15), (0.245, 0.37, 12)]:
                life.bird(lay, bx * W, by * H, sp * s, (52, 44, 50, 255))
            img = mo.mark("kites", lay, img, dict(kind="cross", period_s=30, path=[[0.10, 0.42], [0.42, 0.34]]),
                          depth="sky")
        # --- water: broken waterline, glints by day / streaks by night (shimmer)
        lay = mo.layer(img)
        wl = R["water_lake"]
        water.waterline(lay, wat, wl[2], wl[0], seed=3, calm=0.5)
        if not nt:
            water.glints(lay, wat, 0.40 * W, (252, 252, 240), n=16, spread=0.06, seed=5, depth=(0.35, 1.0))
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=5), depth="water")
        # --- boats on the lake: two rowing boats, one white swan pedal boat (bob)
        rows = np.nonzero(wat.mean(axis=1) > 0.6)[0]
        if len(rows):
            y0w, y1w = rows.min(), rows.max()
            lay = mo.layer(img)
            hull = (120, 70, 54, 255) if not nt else (34, 30, 60, 255)
            ins = (196, 150, 100, 255) if not nt else (60, 52, 86, 255)
            for (bx, t, w) in [(0.47, 0.30, 26), (0.53, 0.42, 20)]:
                life.rowboat(lay, bx * W, y0w + (y1w - y0w) * t, w * s, hull, ins)
                if not nt:
                    life.person(lay, bx * W, y0w + (y1w - y0w) * t - w * s * 0.2, 9 * s, (40, 80, 150, 255),
                                skin=(214, 170, 140, 255), legs=(50, 46, 60, 255))
            # swan pedal boat: white body, curved neck, orange beak
            sx, syw = 0.28 * W, y0w + (y1w - y0w) * 0.55
            ld = ImageDraw.Draw(lay)
            wb = (246, 244, 238, 255) if not nt else (110, 112, 160, 255)
            ws = (200, 204, 214, 255) if not nt else (74, 76, 120, 255)
            ld.polygon([(sx - 14 * s, syw), (sx + 12 * s, syw), (sx + 16 * s, syw - 7 * s), (sx - 10 * s, syw - 9 * s)], fill=wb)
            ld.rectangle([sx - 6 * s, syw - 13 * s, sx + 6 * s, syw - 8 * s], fill=ws)
            ld.rectangle([sx + 11 * s, syw - 20 * s, sx + 14 * s, syw - 6 * s], fill=wb)
            ld.rectangle([sx + 12 * s, syw - 22 * s, sx + 18 * s, syw - 18 * s], fill=wb)
            ld.rectangle([sx + 18 * s, syw - 21 * s, sx + 21 * s, syw - 19 * s],
                         fill=(236, 132, 40, 255) if not nt else (120, 80, 70, 255))
            ld.rectangle([sx - 13 * s, syw, sx + 13 * s, syw + 2 * s], fill=tuple(int(c * 0.6) for c in wl[0]) + (255,))
            img = mo.mark("boats", lay, img, dict(kind="bob", period_s=4, amp_px=1), depth="water")
        # --- near left headland (the wooded Ubuyagasaki-type knoll): canopy of many crowns, the Chureito pagoda,
        # Somei-yoshino cherries as blossom clouds, a torii
        top, kx, ky = headland(W, H)
        dr = ImageDraw.Draw(img)
        body = R["forest_broadleaf"][0] if tod != "noon" else P.mix(R["meadow_alpine"][0], R["forest_broadleaf"][0], 0.5)
        dr.polygon([(-0.02 * W, H + 4)] + [(a * W, b * H) for a, b in zip(kx, ky)] + [(0.40 * W, H + 4)], fill=body)
        green = [tuple(c) for c in (R["forest_broadleaf"] if not nt else R["_dem_forest"])]
        if tod == "noon":
            green = [P.mix(green[0], (40, 60, 70), 0.2), green[1], P.mix(green[2], (200, 220, 120), 0.25)]
        mapl = [tuple(c) for c in maple]
        crown_extra = [([tuple(c) for c in cherry_b[:3]], 0.07)]          # a few blossoming crowns, no confetti
        detail_b.wood_crowns(img, -0.02 * W, 0.40 * W, lambda x: top(x) + 2 * s, lambda x: H * 0.935, green, sun=SUN,
                             seed=21, h0=22, h1=40, extra=crown_extra)
        rng = np.random.default_rng(3)
        dr = ImageDraw.Draw(img)
        pag_inks = dict(_inks("japanese", tod), roof=[(46, 42, 52), (70, 66, 80), (104, 100, 112)] if not nt
                        else [(16, 14, 34), (28, 26, 50), (44, 42, 72)],
                        accent=(206, 62, 40) if tod == "noon" else ((184, 70, 66) if tod == "dawn" else (104, 44, 70)))
        for x, h in [(0.035, 62), (0.215, 58), (0.30, 46)]:          # cherries behind the pagoda
            detail_b.cherry(dr, x * W, top(x * W) + 14 * s, h * s, cherry_b, bark, sun=SUN, rng=rng, s=s)
        px_ = 0.14 * W
        lit += detail_b.pagoda5(img, px_, top(px_) + 6 * s, 96 * s, pag_inks, sun=SUN, night=nt)
        kit.torii(img, 0.255 * W, top(0.255 * W) + 12 * s, 30 * s, pag_inks, sun=SUN)
        dr = ImageDraw.Draw(img)
        for x, h in [(0.075, 50), (0.19, 44), (0.345, 40)]:          # cherries in front, on the slope
            detail_b.cherry(dr, x * W, top(x * W) + 30 * s, h * s, cherry_b, bark, sun=SUN, rng=rng, s=s)
        # --- near right bank: a lakeside row of irimoya houses on the bank among cherries, maples and willows
        rt, rx, ry = bank_right(W, H)
        dr = ImageDraw.Draw(img)
        dr.polygon([(0.62 * W, H + 4)] + [(a * W, b * H) for a, b in zip(rx, ry)] + [(1.04 * W, H + 4)], fill=body)
        # bank ground: tone bands along the slope (lit lawn under the houses, a sandy lane, shaded lower bank)
        xs_b = np.linspace(0.62 * W, 1.04 * W, 60)
        lawn = P.mix(body, green[2], 0.35)
        lane_c = (198, 182, 150) if tod == "noon" else (P.mix(body, (200, 190, 170), 0.25) if not nt else P.mix(body, (90, 92, 130), 0.4))
        lowb = P.mix(body, (20, 30, 40), 0.25)
        for (d0, d1, col, wob) in ([(6, 22, lawn, 3.0)] if not nt else []):
            up = [(x, rt(x) + (d0 + wob * np.sin(x / W * 23)) * s) for x in xs_b]
            dn = [(x, rt(x) + (d1 + wob * np.sin(x / W * 17 + 1)) * s) for x in xs_b[::-1]]
            dr.polygon(up + dn, fill=col)
        mass = [(x, rt(x) - (46 + 7 * np.sin(x / W * 37)) * s) for x in xs_b] + [(x, rt(x) + 2 * s) for x in xs_b[::-1]]
        dr.polygon([p for p in mass if p[0] >= 0.69 * W], fill=green[1])   # the wood's dark body: crowns sit on it
        detail_b.wood_crowns(img, 0.70 * W, 1.02 * W, lambda x: rt(x) - 26 * s, lambda x: rt(x) - 4 * s, green, sun=SUN,
                             seed=23, h0=26, h1=28, density=0.7, extra=crown_extra)
        houses = []
        hin = dict(inks, wall=plaster, roof=tiles, wood=timber, opening=(44, 40, 44) if not nt else (18, 16, 30))
        rng_h = np.random.default_rng(12)
        for i, (fx, w_, dy, st) in enumerate([(0.80, 46, 0, 1), (0.865, 54, 4, 2), (0.935, 48, -2, 1), (0.995, 44, 3, 1),
                                               (0.755, 36, -8, 1)]):
            hx = fx * W
            hb = rt(hx) + (10 + dy) * s
            lit += detail_b.minka(img, hx, hb, w_ * s, hin, sun=SUN, night=nt, lit=0.72, rng=rng_h, flip=i % 2 == 1,
                                  storeys=st, tone=i % 3 == 1)
            houses.append((hx, hb, w_ * s))
        dr = ImageDraw.Draw(img)
        detail_b.willow(dr, 0.735 * W, rt(0.735 * W) + 16 * s, 62 * s, green, bark, sun=SUN, s=s)
        for x, h in [(0.665, 54), (0.705, 42), (0.905, 40)]:
            detail_b.cherry(dr, x * W, rt(x * W) + 18 * s, h * s, cherry_b, bark, sun=SUN, rng=rng, s=s)
        detail_b.cherry(dr, 0.975 * W, rt(0.975 * W) + 22 * s, 44 * s, cherry_b, bark, sun=SUN, rng=rng, s=s)
        if nt:                                         # designed few-ink night: snap the new detail to the set's inks
            img = _snap_night(img, snap0)
        lay = mo.layer(img)
        if not nt:
            for (x, coat, f_) in [(0.635, (200, 60, 40, 255), 1), (0.65, (240, 200, 60, 255), -1)]:
                life.person(lay, x * W, rt(x * W) + 6 * s, 13 * s, coat, skin=(214, 170, 140, 255),
                            legs=(50, 46, 60, 255), face=f_)
            img = mo.mark("walkers", lay, img, dict(kind="cross", period_s=60, path=[[0.63, 0.95], [0.70, 0.94]]),
                          depth="foreground")
        else:
            for (hx, hb, hw) in houses[::3]:
                night.lamp(img, hx - hw * 0.8, hb + 2 * s, 18 * s)
        # chimney / bath-house smoke from two houses (smoke)
        lay = mo.layer(img)
        for (hx, hb, hw) in houses[:4:2]:
            life.smoke(lay, hx + hw * 0.2, hb - hw * 0.9, 30 * s, (236, 236, 236) if not nt else (90, 92, 140), seed=int(hx))
        img = mo.mark("smoke", lay, img, dict(kind="smoke", period_s=8), depth="foreground")
        if nt:
            lay = mo.layer(img)
            water.streaks(lay, wat, [((a + c) / 2, d) for a, b, c, d in lit[::7]], night.WINDOW, length=0.35)
            img = mo.mark("window-streaks", lay, img, dict(kind="shimmer", period_s=4), depth="water")
            lay = mo.layer(img)
            night.glows(lay, lit, glow=(72, 62, 96, 170))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=7, rate=0.05), depth="foreground")
            lay = mo.layer(img)
            night.headlamps(lay, route_pts(W, H))
            img = mo.mark("headlamps", lay, img, dict(kind="blink", period_s=3), depth="hero")
            lay = mo.layer(img)
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=6, rate=0.15), depth="sky")
        # --- calm foot: the near bank strip
        img = T.shore_bank(img, style["bank"], 0.988, seed=7, tufts=False)
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall", "dawn"]
    if "app" in which:
        sc.cast(2560, 1640)
        shots = [("h12.00", DAY), ("h21.00", NIGHT)] + ([("h06.00", DAWN)] if "dawn" in which else [])
        if os.environ.get("FUJI_SHOTS"):               # iteration aid: FUJI_SHOTS=h12.00
            shots = [sh for sh in shots if sh[0] in os.environ["FUJI_SHOTS"].split(",")]
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
            print(f"{hour} {time.time() - t0:.0f}s", flush=True)
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
